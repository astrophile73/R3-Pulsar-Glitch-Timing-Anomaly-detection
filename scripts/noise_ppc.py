"""Task 2.1: posterior-predictive check of each published noise model.

    python scripts/noise_ppc.py [--workers 8] [--nsim 500]

Rule (fixed before the first run, 2026-12-02): for each coherent isolated pulsar, draw nsim
noise realisations from its published model (white EFAC/EQUAD plus red, psrglitch.noise),
pass each through the same linearised weighted fit as the data (PINT design matrix of the
free parameters, weights from the raw TOA errors), and compare the post-fit weighted RMS with
the observed one (the published-model residuals passed through the same projection).
  q = fraction of simulations with RMS below the observed RMS.
  consistent: 0.01 <= q <= 0.99;  too_quiet: q < 0.01 (model predicts more noise than seen);
  too_noisy: q > 0.99 (data have noise the model lacks).
If every model were right, about 2% of pulsars would be flagged by chance.

Writes results/phase2/noise_ppc.csv and results/phase2/noise_ppc.txt.
"""

import argparse
import copy
import csv
import sys
import warnings
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261202


def check(psr: str, source: str, override: str | None, nsim: int, convention: str = "temponest") -> dict:
    warnings.filterwarnings("ignore")
    from pint.residuals import Residuals

    from psrglitch.io import load_pulsar, read_par_info
    from psrglitch.noise import NoiseModel

    par = ROOT / "data/raw/utmost" / source / psr / f"{psr}.par"
    tim = par.with_suffix(".tim")
    info = read_par_info(par)                       # noise values always from the release .par
    model, toas, _ = load_pulsar(ROOT / override if override else par, tim)
    m = copy.deepcopy(model)
    if "PLRedNoise" in m.components:
        m.remove_component("PLRedNoise")
    M, names, _ = m.designmatrix(toas)
    err = toas.get_errors().to_value("s")
    w = 1.0 / err**2
    sw = np.sqrt(w)
    A = M * sw[:, None]
    A /= np.linalg.norm(A, axis=0)                   # column scaling for a stable solve

    def project(r):                                  # r: (..., N) -> post-fit residuals
        rw = r * sw
        coef, *_ = np.linalg.lstsq(A, rw.T, rcond=None)
        return ((rw.T - A @ coef).T) / sw

    def wrms(r):
        return np.sqrt(np.sum(w * r**2, axis=-1) / np.sum(w))

    obs = wrms(project(Residuals(toas, m, track_mode="use_pulse_numbers").time_resids.to_value("s")))
    nm = NoiseModel.from_par_info(info)
    nm.equad_convention = convention
    rng = np.random.default_rng([SEED, zlib.crc32(psr.encode())])
    sims = wrms(project(nm.simulate(toas.get_tdb_seconds(dtype=np.float64), err, rng, n=nsim)))
    q = float(np.mean(sims < obs))
    verdict = "too_quiet" if q < 0.01 else ("too_noisy" if q > 0.99 else "consistent")
    equad = 10 ** info.equad_log10 if info.equad_log10 is not None else 0.0
    conv = ((nm.efac**2 - 1) * equad**2) / np.median(nm.white_sigma(err)) ** 2   # PINT vs TempoNest EQUAD
    return {"psr": psr, "source": "retimed" if override else source, "has_red": nm.has_red,
            "gamma": nm.gamma if nm.has_red else "", "gamma_gt_10": bool(nm.has_red and nm.gamma > 10),
            "obs_rms_us": obs * 1e6, "sim_median_us": float(np.median(sims)) * 1e6,
            "sim_p01_us": float(np.quantile(sims, 0.01)) * 1e6, "sim_p99_us": float(np.quantile(sims, 0.99)) * 1e6,
            "q": q, "verdict": verdict, "n_free": len(names), "equad_convention_effect": float(conv)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--nsim", type=int, default=500)
    ap.add_argument("--convention", default="temponest", choices=["temponest", "pint"])
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs/data.yaml").read_text())
    overrides = cfg.get("timing_overrides") or {}
    versions = cfg.get("version_overrides") or {}
    coh = {(r["psr"], r["source"]): r["verdict"] for r in csv.DictReader(open(ROOT / "results/phase2/coherence.csv"))}
    jobs = []
    for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv")):
        if r["source"] != "pulsars" or r["error"] or r["binary"]:
            continue
        src = versions.get(r["psr"], "pulsars")
        if r["psr"] in overrides:
            jobs.append((r["psr"], src, overrides[r["psr"]], args.nsim, args.convention))
        elif coh.get((r["psr"], src)) != "incoherent":
            jobs.append((r["psr"], src, None, args.nsim, args.convention))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(check, *zip(*jobs)))
    rows.sort(key=lambda x: x["q"])
    out = ROOT / "results/phase2"
    tag = "" if args.convention == "temponest" else f"_{args.convention}"
    with open(out / f"noise_ppc{tag}.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    def count(sel):
        sub = [r for r in rows if sel(r)]
        return len(sub), {v: sum(r["verdict"] == v for r in sub) for v in ("consistent", "too_quiet", "too_noisy")}

    lines = [f"pulsars checked: {len(rows)} (coherent isolated; J1740-3015 re-timed); nsim {args.nsim}; seed {SEED}; EQUAD convention {args.convention}",
             f"expected false flags if all models were right: {0.02 * len(rows):.1f}"]
    for label, sel in [("all", lambda r: True), ("red-noise model", lambda r: r["has_red"]),
                       ("  gamma <= 10", lambda r: r["has_red"] and not r["gamma_gt_10"]),
                       ("  gamma > 10", lambda r: r["gamma_gt_10"]), ("white only", lambda r: not r["has_red"])]:
        n, c = count(sel)
        lines.append(f"{label:16s} n={n:3d}  consistent {c['consistent']:3d}  too_quiet {c['too_quiet']:3d}  too_noisy {c['too_noisy']:3d}")
    lines.append("max |EQUAD convention effect| (PINT vs TempoNest, fraction of median sigma^2): "
                 f"{max(abs(r['equad_convention_effect']) for r in rows):.2e}")
    lines.append("flagged: " + ", ".join(f"{r['psr']} ({r['verdict']}, q={r['q']:.3f}{', red' if r['has_red'] else ''})"
                                         for r in rows if r["verdict"] != "consistent"))
    (out / f"noise_ppc{tag}.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
