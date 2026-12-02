"""Task 2.5: run the classical baseline on simulations of every DEVELOPMENT pulsar.

    python scripts/baseline_check.py [--n 400]

Test pulsars (data/processed/splits/test_pulsars.txt) are excluded: choosing the baseline's
design is model selection, and no realisation from a test pulsar may enter it.
Per pulsar:
  (a) noise model and GLS numerics: free-jump z on noise-only sims should be N(0, 1);
  (b) clear glitches (15 sigma, anywhere inside a random gap): detected at the injected gap
      (z > 8 and the glitch model beats a jump) and localised within +/- 1 gap;
  (c) jumps of 5-50 sigma: how often the glitch model wins (it should not);
  (d) the statistic is computed for every tested gap.
Writes results/phase2/baseline_check.csv and baseline_check.txt.
"""

import argparse
import csv
import time
import zlib
from pathlib import Path

import numpy as np

from psrglitch.baseline import StepTest
from psrglitch.simulate import SimSetup, fit_wrap_fit, glitch_signal

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261202


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=400)
    args = ap.parse_args()
    test = set((ROOT / "data/processed/splits/test_pulsars.txt").read_text().split())
    rows = []
    t_all = time.perf_counter()
    for p in sorted((ROOT / "data/interim/sim_cache").glob("*.npz")):
        if p.stem in test:
            continue
        s = SimSetup.load(p)
        rng = np.random.default_rng([SEED, zlib.crc32(p.stem.encode())])
        t0 = time.perf_counter()
        T = StepTest(s)
        build = time.perf_counter() - t0
        n = args.n
        zf = T.scores_free(fit_wrap_fit(s, s.noise.simulate(s.t_s, s.err_s, rng, n=n), wrap=False))
        k = rng.integers(0, len(T.gaps), n)               # inject only into identifiable gaps
        gap = T.gaps[k]
        ep = rng.uniform(s.bmjd[gap], s.bmjd[gap + 1])
        r = fit_wrap_fit(s, glitch_signal(s.bmjd, ep, 15.0 * T.sigma_beta_free[k])
                         + s.noise.simulate(s.t_s, s.err_s, rng, n=n), wrap=False)
        d = T.detect(r)
        det = (T.z_at_gap(d["scores"], gap) > 8) & d["glitch_wins"]
        kk = rng.integers(0, len(T.gaps), n)
        amp = 10 ** rng.uniform(np.log10(5), np.log10(50), n) * np.median(s.err_s) * rng.choice([-1.0, 1.0], n)
        jump = amp[:, None] * (s.bmjd[None, :] > T.gap_mid_mjd[kk][:, None])
        dj = T.detect(fit_wrap_fit(s, jump + s.noise.simulate(s.t_s, s.err_s, rng, n=n), wrap=False))
        tol_d = 30.0
        loc_days = np.abs(T.gap_mid_mjd[np.searchsorted(T.gaps, d["gap"])] - ep)
        rows.append({"psr": s.psr, "n_toa": s.n_toa, "n_gaps_tested": len(T.gaps),
                     "n_gaps_excluded": len(T.excluded_gaps), "clear_within_30d": float(np.mean(loc_days <= tol_d)),
                     "has_red": s.noise.has_red, "gamma": s.noise.gamma if s.noise.has_red else "",
                     "null_z_mean": float(zf.mean()), "null_z_std": float(zf.std()),
                     "clear_detected": float(det.mean()), "clear_within_1": float(np.mean(np.abs(d["gap"] - gap) <= 1)),
                     "clear_exact": float(np.mean(d["gap"] == gap)), "jump_glitch_wins": float(dj["glitch_wins"].mean()),
                     "build_s": build})
    with open(ROOT / "results/phase2/baseline_check.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    col = lambda k: np.array([r[k] for r in rows], float)
    std, mean = col("null_z_std"), col("null_z_mean")
    se = 1 / np.sqrt(2 * args.n)   # std of a std estimate; gaps are strongly correlated, so n is the effective size
    lines = [
        f"development pulsars: {len(rows)} (test pulsars excluded); {args.n} realisations per check; seed {SEED}",
        f"(a) null free-jump z: |mean| max {np.abs(mean).max():.3f}; std median {np.median(std):.3f}, "
        f"range {std.min():.3f}-{std.max():.3f}; chance scale 1/sqrt(2n) = {se:.3f}; pulsars beyond 3 x that: "
        f"{int(np.sum(np.abs(std - 1) > 3 * se))} (expected by chance about {0.0027 * len(rows):.1f})",
        f"(b) clear glitches (15 sigma): detected at injected gap median {np.median(col('clear_detected')):.3f}, "
        f"min {col('clear_detected').min():.3f}; within +/-1 gap median {np.median(col('clear_within_1')):.3f}, "
        f"min {col('clear_within_1').min():.3f}; exact gap median {np.median(col('clear_exact')):.3f}; "
        f"within 30 d of the true epoch median {np.median(col('clear_within_30d')):.3f}, min {col('clear_within_30d').min():.3f}",
        f"(c) JUMPs 5-50 sigma, glitch model wins: median {np.median(col('jump_glitch_wins')):.3f}, max {col('jump_glitch_wins').max():.3f}",
        f"(d) gaps tested: {int(col('n_gaps_tested').sum())} in total, excluded as unidentifiable: "
        f"{int(col('n_gaps_excluded').sum())} ({', '.join(r['psr'] for r in rows if r['n_gaps_excluded'])}); build time median {np.median(col('build_s')):.3f} s, "
        f"max {col('build_s').max():.2f} s; total {time.perf_counter() - t_all:.0f} s",
        "worst (b): " + ", ".join(f"{r['psr']} {r['clear_detected']:.2f}" for r in sorted(rows, key=lambda r: r["clear_detected"])[:5]),
        "worst (c): " + ", ".join(f"{r['psr']} {r['jump_glitch_wins']:.2f} (N={r['n_toa']})" for r in sorted(rows, key=lambda r: -r["jump_glitch_wins"])[:5]),
        "worst (a): " + ", ".join(f"{r['psr']} std {r['null_z_std']:.3f}" for r in sorted(rows, key=lambda r: -abs(r["null_z_std"] - 1))[:5]),
    ]
    (ROOT / "results/phase2/baseline_check.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
