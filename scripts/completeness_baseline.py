"""Task 2.6: per-pulsar thresholds, false-alarm checks and completeness of the classical baseline.

    python scripts/completeness_baseline.py [--workers 8] [--stat maxz|localized]

--stat maxz (default; version 1, the statistic fixed before the first run):
    T = max over gaps of the glitch z (if the glitch model wins globally).
--stat localized (version 2, added 2026-12-02 after the hard negatives showed that version 1
    raises the spin-up alarm for 47 % of non-wrapped anti-glitches):
    T = glitch z at the best-fitting gap (argmax chi2_glitch), so the sign comes from the gap
    that best explains the data. Everything else is unchanged. Outputs get a "_v2" suffix.

Rules (fixed 2026-12-02, before any number was computed):
- Pulsars: DEVELOPMENT pulsars only. Test pulsars wait for the single Phase 4 run.
- Event statistic: T = max over gaps of the glitch z, if the glitch model beats a jump
  globally; otherwise T = -inf (vetoed). Spin-up side; the anti-glitch side mirrors it.
- Threshold: the 99th percentile of T over 20 000 noise-only simulations from the published
  noise model (1 % false-alarm probability per pulsar over its span; decision D4). If fewer
  than 1 % of null realisations are glitch-like, the threshold is 0 and the achieved FAP is
  reported (it is then below 1 %).
- Calibration check: an independent set of 20 000 nulls (new seed); the empirical FAP must
  lie inside the binomial 95 % interval of the nominal 1 %.
- Hard negatives (task 2.4): 2 000 per kind; the fraction with T above threshold is reported.
- Completeness: Dunn et al. 2022 definition. Glitch z AT THE INJECTED GAP > threshold, and the
  glitch model wins globally. Epochs uniform between the 2nd and second-to-last TOA (missed if
  the epoch falls in an excluded, unidentifiable gap). 500 injections per size on a 1/8-dex
  grid of dnu/nu from 1e-12 to 1e-5; the same epochs and noise at every size, so the curves
  are smooth. 50 % and 90 % limits by log-linear interpolation at the first upward crossing;
  Monte Carlo error from 200 bootstrap resamples of the injections.
- Out-of-domain rule (open since task 2.3, fixed here): realisations beyond the simulator's
  validated domain (pre-wrap > 7.2 P) are scored by the baseline's own statistic, as computed;
  the fraction per size is reported; a limit is flagged "domain_limited" if more than 5 % of
  the injections at that size are out of domain.
Writes results/phase2/baseline_completeness.csv, baseline_pd_curves.csv and
baseline_completeness.txt.
"""

import argparse
import csv
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import binom

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261202
N_NULL, N_INJ, N_NEG, N_BOOT = 20_000, 500, 2_000, 200
LOG_GRID = np.arange(-12.0, -5.0 + 1e-9, 0.125)
FAP = 0.01


STAT = "maxz"


def event_stat(T, r, batch=5000):
    out = []
    for i in range(0, len(r), batch):
        d = T.detect(r[i:i + batch])
        val = d["scores"]["z"].max(axis=1) if STAT == "maxz" else d["z"]
        out.append(np.where(d["glitch_wins"], val, -np.inf))
    return np.concatenate(out)


def crossing(log_s, pd, level):
    """log10 size of the first upward crossing of `level` (log-linear interpolation), or nan."""
    above = np.nonzero(pd >= level)[0]
    if len(above) == 0:
        return np.nan
    j = above[0]
    if j == 0:
        return log_s[0]
    x0, x1, y0, y1 = log_s[j - 1], log_s[j], pd[j - 1], pd[j]
    return x0 + (level - y0) * (x1 - x0) / (y1 - y0)


def run(psr: str, stat: str = "maxz") -> tuple[dict, list[dict]]:
    global STAT
    STAT = stat
    from psrglitch.baseline import StepTest
    from psrglitch.negatives import KINDS, simulate_negative
    from psrglitch.simulate import VALIDATED_PREWRAP_P, SimSetup, draw_epochs, fit_wrap_fit, glitch_signal

    s = SimSetup.load(ROOT / "data/interim/sim_cache" / f"{psr}.npz")
    T = StepTest(s)
    rng = np.random.default_rng([SEED, zlib.crc32(psr.encode())])

    def nulls(n):
        return fit_wrap_fit(s, s.noise.simulate(s.t_s, s.err_s, rng, n=n))

    t0 = event_stat(T, nulls(N_NULL))
    thr = float(np.quantile(t0, 1 - FAP))
    if not np.isfinite(thr):
        thr = 0.0
    fap_cal = float(np.mean(t0 > thr))
    t1 = event_stat(T, nulls(N_NULL))                               # independent check
    k_fa = int(np.sum(t1 > thr))
    lo, hi = binom.ppf([0.025, 0.975], N_NULL, FAP)
    row = {"psr": psr, "n_toa": s.n_toa, "span_yr": (s.bmjd[-1] - s.bmjd[0]) / 365.25,
           "max_gap_d": float(np.diff(s.bmjd).max()), "median_sigma_us": float(np.median(s.err_s) * 1e6),
           "has_red": s.noise.has_red, "log10_A": s.noise.log10_A if s.noise.has_red else "",
           "gamma": s.noise.gamma if s.noise.has_red else "", "threshold_z": thr, "fap_calibration": fap_cal,
           "fap_independent": k_fa / N_NULL, "fap_ok": bool(lo <= k_fa <= hi) if thr > 0 or fap_cal >= FAP else k_fa <= hi,
           "fap_per_pulsar_year": k_fa / N_NULL / ((s.bmjd[-1] - s.bmjd[0]) / 365.25)}
    for kind in KINDS:
        neg = simulate_negative(s, kind, rng, N_NEG)["resid_s"]
        row[f"far_{kind}"] = float(np.mean(event_stat(T, neg) > thr))

    ep, gap = draw_epochs(s, N_INJ, rng)
    noise = s.noise.simulate(s.t_s, s.err_s, rng, n=N_INJ)
    unit = glitch_signal(s.bmjd, ep, np.ones(N_INJ))
    det = np.zeros((len(LOG_GRID), N_INJ), bool)
    ood = np.zeros(len(LOG_GRID))
    for i, lg in enumerate(LOG_GRID):
        r, pre = fit_wrap_fit(s, noise + 10**lg * unit, return_prewrap=True)
        d = T.detect(r)
        z = T.z_at_gap(d["scores"], gap)
        det[i] = (np.nan_to_num(z, nan=-np.inf) > thr) & d["glitch_wins"]
        ood[i] = np.mean(pre > VALIDATED_PREWRAP_P)
    pd = det.mean(axis=1)
    l50, l90 = crossing(LOG_GRID, pd, 0.5), crossing(LOG_GRID, pd, 0.9)
    boot = []
    for _ in range(N_BOOT):
        idx = rng.integers(0, N_INJ, N_INJ)
        boot.append(crossing(LOG_GRID, det[:, idx].mean(axis=1), 0.9))
    boot = np.array(boot)
    j90 = np.searchsorted(LOG_GRID, l90) if np.isfinite(l90) else None
    row.update({"log10_limit50": l50, "log10_limit90": l90, "limit90_sd_dex": float(np.nanstd(boot)),
                "pd_max": float(pd.max()), "monotone_violations": int(np.sum(np.diff(pd) < -0.02)),
                "ood_at_limit90": float(ood[min(j90, len(ood) - 1)]) if j90 is not None else "",
                "domain_limited": bool(j90 is not None and ood[min(j90, len(ood) - 1)] > 0.05),
                "excluded_gaps": len(T.excluded_gaps)})
    curves = [{"psr": psr, "log10_dfof": float(lg), "pd": float(p), "ood_frac": float(o)}
              for lg, p, o in zip(LOG_GRID, pd, ood)]
    return row, curves


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--stat", default="maxz", choices=["maxz", "localized"])
    args = ap.parse_args()
    tag = "" if args.stat == "maxz" else "_v2"
    test = set((ROOT / "data/processed/splits/test_pulsars.txt").read_text().split())
    psrs = sorted(p.stem for p in (ROOT / "data/interim/sim_cache").glob("*.npz") if p.stem not in test)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        res = list(pool.map(run, psrs, [args.stat] * len(psrs)))
    rows = [r for r, _ in res]
    curves = [c for _, cc in res for c in cc]
    out = ROOT / "results/phase2"
    for name, data in ((f"baseline_completeness{tag}.csv", rows), (f"baseline_pd_curves{tag}.csv", curves)):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)

    col = lambda k: np.array([r[k] for r in rows], float)
    l90 = col("log10_limit90")
    ok = np.isfinite(l90)
    lines = [
        f"development pulsars: {len(rows)}; nulls {N_NULL} (+{N_NULL} independent); injections {N_INJ}/size on "
        f"{len(LOG_GRID)} sizes; seed {SEED}",
        f"thresholds z: median {np.median(col('threshold_z')):.2f}, range {col('threshold_z').min():.2f}-{col('threshold_z').max():.2f}",
        f"independent FAP check (binomial 95% of nominal 1%): {int(sum(r['fap_ok'] for r in rows))}/{len(rows)} pass "
        f"(expected about {0.95 * len(rows):.0f} by chance alone); FAP median {np.median(col('fap_independent')):.4f}; "
        f"per pulsar-year median {np.median(col('fap_per_pulsar_year')):.4f}",
        f"90% limit found for {ok.sum()}/{len(rows)}; log10 dnu/nu median {np.median(l90[ok]):.2f} "
        f"(= {10**np.median(l90[ok]):.2e}), 5-95% {np.quantile(l90[ok], .05):.2f} to {np.quantile(l90[ok], .95):.2f}; "
        f"mean of limits {np.mean(10**l90[ok]):.2e} (Dunn et al. 2022, all 282: mean 1.9e-8)",
        f"50% limit median {np.nanmedian(col('log10_limit50')):.2f}; MC error of 90% limit median {np.nanmedian(col('limit90_sd_dex')):.3f} dex",
        f"Pd curves: monotone violations (drop > 0.02) in {int((col('monotone_violations') > 0).sum())} pulsars; "
        f"domain-limited 90% limits: {int(sum(r['domain_limited'] for r in rows))}",
        "hard negatives above threshold (median over pulsars): " + ", ".join(
            f"{k[4:]} {np.median(col(k)):.3f}" for k in rows[0] if k.startswith("far_")),
        "best limits: " + ", ".join(f"{r['psr']} {10**r['log10_limit90']:.1e}" for r in sorted(
            [r for r in rows if np.isfinite(r["log10_limit90"])], key=lambda r: r["log10_limit90"])[:5]),
        "worst limits: " + ", ".join(f"{r['psr']} {10**r['log10_limit90']:.1e}" for r in sorted(
            [r for r in rows if np.isfinite(r["log10_limit90"])], key=lambda r: -r["log10_limit90"])[:5]),
    ]
    lines.insert(0, f"event statistic: {args.stat}")
    (out / f"baseline_completeness{tag}.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
