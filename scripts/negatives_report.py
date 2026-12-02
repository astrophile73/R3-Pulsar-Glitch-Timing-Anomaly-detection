"""Task 2.4: characterise the hard negatives across all cached pulsars, and plot examples.

    python scripts/negatives_report.py [--n 200]

For each kind and pulsar: n realisations; the post-fit RMS of the nuisance term alone
relative to the pulsar's white noise (how visible it is), and the fraction outside the
simulator's validated domain (pre-wrap > 7.2 P).
Writes results/phase2/negatives_summary.txt and reports/figures/phase2_negatives_examples.png.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from psrglitch.negatives import KINDS, nuisance_signal, simulate_negative
from psrglitch.simulate import VALIDATED_PREWRAP_P, SimSetup, fit_wrap_fit, glitch_signal, simulate

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, TEXT2 = "#257de0", "#f47230", "#666666"
SEED = 20261202


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    args = ap.parse_args()
    setups = [SimSetup.load(p) for p in sorted((ROOT / "data/interim/sim_cache").glob("*.npz"))]
    rng = np.random.default_rng(SEED)
    lines = [f"pulsars {len(setups)}, {args.n} realisations per kind per pulsar, seed {SEED}",
             f"{'kind':12s} {'median vis.':>12s} {'10-90% vis.':>16s} {'frac vis.>1':>12s} {'out of domain':>14s}",
             "  vis. = post-fit RMS of the nuisance alone / median white sigma of the pulsar"]
    for kind in KINDS:
        vis, ood = [], []
        for s in setups:
            x, _ = nuisance_signal(s, kind, rng, args.n)
            post, pre = fit_wrap_fit(s, x, return_prewrap=True)
            sig = np.median(s.noise.white_sigma(s.err_s))
            vis.append(np.sqrt(np.mean(post**2, axis=1)) / sig)
            ood.append(pre > VALIDATED_PREWRAP_P)
        v, o = np.concatenate(vis), np.concatenate(ood)
        lines.append(f"{kind:12s} {np.median(v):12.3g} {np.quantile(v, .1):7.3g}-{np.quantile(v, .9):<8.3g} "
                     f"{np.mean(v > 1):12.1%} {np.mean(o):14.2%}")
    (ROOT / "results/phase2/negatives_summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    s = next(x for x in setups if x.psr == "J0134-2937")      # white noise only: nuisances easy to see
    sig = np.median(s.noise.white_sigma(s.err_s))
    fmt = {"steep_red": lambda p, i: f"γ = {p['gamma'][i]:.1f}",
           "switching": lambda p, i: f"Δν̇/ν̇ = {p['frac_ptp'][i]:.3f}, dwell {p['mean_dwell_d'][i]:.0f} d",
           "anti_glitch": lambda p, i: f"Δν/ν = {p['dfof'][i]:.1e}",
           "outlier": lambda p, i: f"{p['k_sigma'][i]:+.0f} σ at one TOA",
           "jump": lambda p, i: f"offset {p['offset_s'][i] * 1e6:+.0f} µs",
           "dm_step": lambda p, i: f"ΔDM = {p['ddm'][i]:+.2f} pc cm⁻³",
           "efac": lambda p, i: f"EFAC' = {p['efac_extra'][i]:.2f}"}
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.6), sharex=True)
    for ax, kind in zip(axes.flat, ("glitch",) + KINDS):
        r = np.random.default_rng(3)
        if kind == "glitch":
            out = simulate(s, 3e-11, r, n=300)
            x = glitch_signal(s.bmjd, out["epoch_mjd"], out["dfof"])
            p = {"dfof": out["dfof"]}
            label = lambda p, i: f"Δν/ν = {p['dfof'][i]:.0e}"
        else:
            x, p = nuisance_signal(s, kind, r, 300)
            label = fmt[kind]
        clean = fit_wrap_fit(s, x)
        vis = np.sqrt(np.mean(clean**2, axis=1)) / sig
        i = int(np.argmin(np.abs(np.log(vis / 3.0))))          # an example about 3x the white noise
        noisy = fit_wrap_fit(s, x[i] + s.noise.simulate(s.t_s, s.err_s, np.random.default_rng(4), 1)[0])
        ax.plot(s.mjd, noisy * 1e6, "o", ms=2.5, color=BLUE, label="noise + effect")
        style = dict(ls="none", marker=".", ms=3) if kind == "efac" else dict(lw=1.5)
        ax.plot(s.mjd, clean[i] * 1e6, color=ORANGE, label="effect alone", **style)
        ax.set_title(f"{kind.replace('_', ' ')}\n{label(p, i)}", fontsize=8.5)
        ax.axhline(0, color=TEXT2, lw=0.5)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False, fontsize=7.5, loc="lower left")
    for ax in axes[1]:
        ax.set_xlabel("MJD")
    for ax in axes[:, 0]:
        ax.set_ylabel("Post-fit residual (µs)")
    fig.suptitle("Hard negatives on J0134−2937 (white noise only), each about 3× the white noise after the same fit as glitches", fontsize=10)
    fig.tight_layout()
    fig.savefig(ROOT / "reports/figures/phase2_negatives_examples.png", dpi=160)


if __name__ == "__main__":
    main()
