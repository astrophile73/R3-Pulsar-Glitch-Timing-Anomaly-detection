"""Task 2.2: speed benchmark and example realisations of the fast simulator.

    python scripts/sim_benchmark.py

Writes results/phase2/sim_benchmark.txt and reports/figures/phase2_sim_examples.png.
"""

import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from psrglitch.simulate import SimSetup, simulate

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/interim/sim_cache"
BLUE, ORANGE, TEXT2 = "#257de0", "#f47230", "#666666"


def bench(setup, n, batch=10_000):
    rng = np.random.default_rng(0)
    t0 = time.perf_counter()
    for _ in range(n // batch):
        simulate(setup, 10 ** rng.uniform(-12, -5, batch), rng)
    return time.perf_counter() - t0


def main():
    setups = {p.stem: SimSetup.load(p) for p in sorted(CACHE.glob("*.npz"))}
    ntoa = {k: s.n_toa for k, s in setups.items()}
    med = sorted(ntoa, key=ntoa.get)[len(ntoa) // 2]
    big = max(ntoa, key=ntoa.get)
    lines = [f"cached pulsars: {len(setups)}; N_TOA median {ntoa[med]} ({med}), max {ntoa[big]} ({big})"]
    for psr in (med, big):
        dt = bench(setups[psr], 100_000)
        lines.append(f"{psr}: 1e5 realisations (log-uniform dnu/nu 1e-12..1e-5, red+white noise, wrap, refit) in {dt:.1f} s")
    t0 = time.perf_counter()
    rng = np.random.default_rng(1)
    for s in setups.values():
        simulate(s, 10 ** rng.uniform(-12, -5, 1000), rng)
    lines.append(f"all {len(setups)} pulsars x 1e3 realisations: {time.perf_counter() - t0:.1f} s")
    (ROOT / "results/phase2/sim_benchmark.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    s = setups["J1731-4744"]
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.5), sharex=True)
    for ax, dfof in zip(axes.flat, (0.0, 1e-9, 1e-8, 1e-7)):
        out = simulate(s, dfof, np.random.default_rng(11), n=1)
        ax.errorbar(s.mjd, out["resid_s"][0] * 1e3, yerr=s.err_s * 1e3, fmt="o", ms=3, color=BLUE,
                    ecolor="#9dc8f7", elinewidth=0.8)
        if dfof:
            ax.axvline(out["epoch_mjd"][0], color=ORANGE, lw=1.5, ls="--", label="glitch epoch")
            ax.legend(frameon=False, fontsize=8, loc="upper left")
        ax.set_title("noise only" if not dfof else f"Δν/ν = {dfof:.0e}", fontsize=9)
        ax.axhline(0, color=TEXT2, lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel("MJD")
    for ax in axes[:, 0]:
        ax.set_ylabel("Post-fit residual (ms)")
    fig.suptitle("Simulated J1731−4744 (published red + white noise; same noise seed in every panel)", fontsize=10)
    fig.tight_layout()
    fig.savefig(ROOT / "reports/figures/phase2_sim_examples.png", dpi=160)


if __name__ == "__main__":
    main()
