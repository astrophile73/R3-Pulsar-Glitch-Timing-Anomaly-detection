"""Task 2.2: build the per-pulsar simulator cache.

    python scripts/build_sim_cache.py [--workers 8]

For every coherent isolated pulsar (J1740-3015 via its re-timed .par): the TOA epochs and
errors, the spin period, an orthonormal basis of the whitened PINT design matrix of the free
parameters (red-noise component dropped, as in the real-data fit), and the noise model.

White-noise override (2.1 finding): J0536-7543, J0646+0905 and J0842-4851 have .par noise
values fitted before TOAs were removed from the .tim (they fail the posterior-predictive
check as too quiet). For them EFAC is re-estimated from the released TOAs as the square root
of the post-fit reduced chi-squared with raw errors, with EQUAD = 0. This matches the
observed noise level by construction, and the record says so.

Writes data/interim/sim_cache/<PSR>.npz and results/phase2/sim_cache_summary.csv.
"""

import argparse
import copy
import csv
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
STALE_WHITE = ("J0536-7543", "J0646+0905", "J0842-4851")


def build(psr: str, override: str | None) -> dict:
    warnings.filterwarnings("ignore")
    from pint.residuals import Residuals

    from psrglitch.io import load_pulsar, read_par_info
    from psrglitch.noise import NoiseModel
    from psrglitch.simulate import SimSetup, project

    par = ROOT / "data/raw/utmost/pulsars" / psr / f"{psr}.par"
    info = read_par_info(par)
    model, toas, _ = load_pulsar(ROOT / override if override else par, par.with_suffix(".tim"))
    m = copy.deepcopy(model)
    if "PLRedNoise" in m.components:
        m.remove_component("PLRedNoise")
    M, names, _ = m.designmatrix(toas)
    err = toas.get_errors().to_value("s")
    Q, _ = np.linalg.qr(M / err[:, None])
    noise = NoiseModel.from_par_info(info)
    setup = SimSetup(psr, toas.get_mjds().value.astype(float), toas.get_tdb_seconds(dtype=np.float64),
                     err, 1.0 / float(m.F0.value), Q, noise, tuple(names))
    note = ""
    if psr in STALE_WHITE:
        r = project(setup, Residuals(toas, m, track_mode="use_pulse_numbers").time_resids.to_value("s"))
        chi2r = float(np.sum((r / err) ** 2) / (len(r) - Q.shape[1]))
        note = f"white override: EFAC {noise.efac} -> {np.sqrt(chi2r):.4f}, EQUAD {noise.log10_equad} -> none"
        setup.noise = NoiseModel(efac=float(np.sqrt(chi2r)), log10_equad=None,
                                 log10_A=noise.log10_A, gamma=noise.gamma, n_harm=noise.n_harm)
    out = ROOT / "data/interim/sim_cache"
    out.mkdir(parents=True, exist_ok=True)
    setup.save(out / f"{psr}.npz")
    return {"psr": psr, "timing": "retimed" if override else "release", "n_toa": setup.n_toa,
            "n_params": Q.shape[1], "period_s": setup.period_s, "efac": setup.noise.efac,
            "log10_equad": setup.noise.log10_equad, "log10_A": setup.noise.log10_A,
            "gamma": setup.noise.gamma, "n_harm": setup.noise.n_harm, "note": note}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    overrides = yaml.safe_load((ROOT / "configs/data.yaml").read_text()).get("timing_overrides") or {}
    coh = {(r["psr"], r["source"]): r["verdict"] for r in csv.DictReader(open(ROOT / "results/phase2/coherence.csv"))}
    jobs = []
    for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv")):
        if r["source"] != "pulsars" or r["error"] or r["binary"]:
            continue
        if r["psr"] in overrides:
            jobs.append((r["psr"], overrides[r["psr"]]))
        elif coh.get((r["psr"], "pulsars")) != "incoherent":
            jobs.append((r["psr"], None))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(build, *zip(*jobs)))
    rows.sort(key=lambda x: x["psr"])
    with open(ROOT / "results/phase2/sim_cache_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"cached {len(rows)} pulsars ({sum(r['timing'] == 'retimed' for r in rows)} re-timed)")
    for r in rows:
        if r["note"]:
            print(f"  {r['psr']}: {r['note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
