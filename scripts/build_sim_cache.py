"""Task 2.2: build the per-pulsar simulator cache.

    python scripts/build_sim_cache.py [--workers 8]

For every coherent isolated pulsar (J1740-3015 via its re-timed .par): the TOA epochs and
errors, the spin period, an orthonormal basis of the whitened PINT design matrix of the free
parameters (red-noise component dropped, as in the real-data fit), and the noise model.

White-noise override (rule, 2026-12-02): every pulsar whose published model fails the
posterior-predictive check as "too quiet" (results/phase2/noise_ppc.csv; run noise_ppc.py
first) gets EFAC re-estimated from the released TOAs as the square root of the post-fit
reduced chi-squared with raw errors, EQUAD dropped, red noise kept. Currently J0536-7543,
J0646+0905, J0842-4851 (stale .par statistics) and the extended J1452-6036 (EFAC 2.78,
CHI2R 0.17 in its .par). This matches the observed noise level by construction.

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


def too_quiet() -> set[str]:
    path = ROOT / "results/phase2/noise_ppc.csv"
    return {r["psr"] for r in csv.DictReader(open(path)) if r["verdict"] == "too_quiet"}


def build(psr: str, override: str | None, source: str = "pulsars", reestimate_white: bool = False) -> dict:
    warnings.filterwarnings("ignore")
    from pint.residuals import Residuals

    from psrglitch.io import load_pulsar, read_par_info
    from psrglitch.noise import NoiseModel
    from psrglitch.simulate import SimSetup, project

    par = ROOT / "data/raw/utmost" / source / psr / f"{psr}.par"
    info = read_par_info(par)
    model, toas, _ = load_pulsar(ROOT / override if override else par, par.with_suffix(".tim"))
    m = copy.deepcopy(model)
    if "PLRedNoise" in m.components:
        m.remove_component("PLRedNoise")
    M, names, _ = m.designmatrix(toas)
    err = toas.get_errors().to_value("s")
    Q, _ = np.linalg.qr(M / err[:, None])
    noise = NoiseModel.from_par_info(info)
    bmjd = np.asarray(m.get_barycentric_toas(toas).value, dtype=float)   # glitch time base (as PINT)
    setup = SimSetup(psr, toas.get_mjds().value.astype(float), bmjd, toas.get_tdb_seconds(dtype=np.float64),
                     err, 1.0 / float(m.F0.value), Q, noise, tuple(names), float(m.F0.value), float(m.F1.value))
    note = ""
    if reestimate_white:
        r = project(setup, Residuals(toas, m, track_mode="use_pulse_numbers").time_resids.to_value("s"))
        chi2r = float(np.sum((r / err) ** 2) / (len(r) - Q.shape[1]))
        note = f"white override: EFAC {noise.efac} -> {np.sqrt(chi2r):.4f}, EQUAD {noise.log10_equad} -> none"
        setup.noise = NoiseModel(efac=float(np.sqrt(chi2r)), log10_equad=None,
                                 log10_A=noise.log10_A, gamma=noise.gamma, n_harm=noise.n_harm)
    out = ROOT / "data/interim/sim_cache"
    out.mkdir(parents=True, exist_ok=True)
    setup.save(out / f"{psr}.npz")
    return {"psr": psr, "source": source, "timing": "retimed" if override else "release", "n_toa": setup.n_toa,
            "n_params": Q.shape[1], "period_s": setup.period_s, "efac": setup.noise.efac,
            "log10_equad": setup.noise.log10_equad, "log10_A": setup.noise.log10_A,
            "gamma": setup.noise.gamma, "n_harm": setup.noise.n_harm, "note": note}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs/data.yaml").read_text())
    overrides = cfg.get("timing_overrides") or {}
    versions = cfg.get("version_overrides") or {}
    flagged = too_quiet()
    coh = {(r["psr"], r["source"]): r["verdict"] for r in csv.DictReader(open(ROOT / "results/phase2/coherence.csv"))}
    jobs = []
    for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv")):
        if r["source"] != "pulsars" or r["error"] or r["binary"]:
            continue
        src = versions.get(r["psr"], "pulsars")
        quiet = r["psr"] in flagged
        if r["psr"] in overrides:
            jobs.append((r["psr"], overrides[r["psr"]], src, quiet))
        elif coh.get((r["psr"], src)) != "incoherent":
            jobs.append((r["psr"], None, src, quiet))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(build, *zip(*jobs)))
    rows.sort(key=lambda x: x["psr"])
    with open(ROOT / "results/phase2/sim_cache_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"cached {len(rows)} pulsars ({sum(r['timing'] == 'retimed' for r in rows)} re-timed, "
          f"{sum(r['source'] != 'pulsars' for r in rows)} from extended_pulsars/)")
    for r in rows:
        if r["note"]:
            print(f"  {r['psr']}: {r['note']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
