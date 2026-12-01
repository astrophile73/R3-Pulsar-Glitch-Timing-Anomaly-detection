"""Task 1.6: describe the UTMOST sample (isolated pulsars that load).

    python scripts/plot_sample.py

Reads results/phase1/residual_summary.csv and data/raw/atnf/psrcat.db. Writes
reports/figures/phase1_sample.png, reports/figures/phase1_ppdot.png and
results/phase1/sample_stats.txt.
"""

import csv
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from psrglitch.catalogue import read_psrcat

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, GREY, TEXT2 = "#257de0", "#f47230", "#c8c8c8", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": TEXT2, "axes.labelcolor": "#191919",
                     "xtick.color": TEXT2, "ytick.color": TEXT2})


def load_sample():
    rows = [r for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv"))
            if r["source"] == "pulsars" and not r["error"] and not r["binary"]]
    num = lambda k: np.array([float(r[k]) if r[k] not in ("", "None") else np.nan for r in rows])
    return rows, num


def main():
    rows, num = load_sample()
    span_yr, ntoa = num("span_d") / 365.25, num("ntoa")
    med_gap, max_gap, med_err = num("median_gap_d"), num("max_gap_d"), num("median_err_us")
    red_amp, red_gam = num("red_amp"), num("red_gam")
    has_red = np.isfinite(red_amp)

    panels = [
        (span_yr, "Data span (yr)", False), (ntoa, "Number of TOAs", True),
        (med_gap, "Median gap between TOAs (d)", True), (max_gap, "Largest gap (d)", True),
        (med_err, "Median TOA uncertainty (µs)", True),
        (red_amp[has_red], "Red-noise log10 amplitude (TNRedAmp)", False),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(9, 5.2))
    for ax, (x, label, logx) in zip(axes.flat, panels):
        x = x[np.isfinite(x)]
        bins = np.logspace(np.log10(x.min()), np.log10(x.max()), 25) if logx else 25
        ax.hist(x, bins=bins, color=BLUE, edgecolor="white", linewidth=0.8)
        if logx:
            ax.set_xscale("log")
            ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())  # avoid label collisions
        ax.axvline(np.median(x), color="#191919", lw=1, ls="--")
        ax.set_xlabel(label)
        ax.set_title(f"median {np.median(x):.3g}  (n = {len(x)})", fontsize=8, color=TEXT2)
    axes[0, 0].set_ylabel("Pulsars")
    axes[1, 0].set_ylabel("Pulsars")
    fig.suptitle(f"UTMOST DR1: {len(rows)} isolated pulsars loaded", fontsize=10)
    fig.tight_layout()
    out = ROOT / "reports/figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "phase1_sample.png", dpi=160)

    cat = read_psrcat(ROOT / "data/raw/atnf/psrcat.db")
    allp = [(v["nu"], v["nudot"]) for v in cat.values() if v["nu"] and v["nudot"] and v["nudot"] < 0]
    P_all = np.array([1 / n for n, _ in allp])
    Pd_all = np.array([-d / n**2 for n, d in allp])
    sample = [(cat.get(r["psr"]), int(r["n_glitch_par"])) for r in rows]
    P = np.array([1 / c["nu"] for c, _ in sample if c and c["nu"] and c["nudot"] and c["nudot"] < 0])
    Pd = np.array([-c["nudot"] / c["nu"] ** 2 for c, _ in sample if c and c["nu"] and c["nudot"] and c["nudot"] < 0])
    gl = np.array([g > 0 for c, g in sample if c and c["nu"] and c["nudot"] and c["nudot"] < 0])

    fig, ax = plt.subplots(figsize=(5.5, 4.4))
    ax.scatter(P_all, Pd_all, s=3, color=GREY, linewidths=0, label=f"ATNF 2.9.0 ({len(P_all)})")
    ax.scatter(P[~gl], Pd[~gl], s=14, color=BLUE, edgecolor="white", linewidth=0.4,
               label=f"UTMOST isolated ({(~gl).sum()})")
    ax.scatter(P[gl], Pd[gl], s=40, color=ORANGE, edgecolor="white", linewidth=0.6, marker="D",
               label=f"UTMOST, glitch terms in .par ({gl.sum()})")
    ax.set(xscale="log", yscale="log", xlabel="Spin period P (s)", ylabel="Period derivative Ṗ (s/s)")
    ax.set_ylim(1e-22, 1e-9)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "phase1_ppdot.png", dpi=160)

    stats = [
        f"isolated pulsars loaded: {len(rows)}",
        f"span (yr): median {np.median(span_yr):.2f}, range {np.nanmin(span_yr):.2f}-{np.nanmax(span_yr):.2f}",
        f"TOAs: median {np.median(ntoa):.0f}, range {np.nanmin(ntoa):.0f}-{np.nanmax(ntoa):.0f}, total {np.nansum(ntoa):.0f}",
        f"median gap (d): median {np.median(med_gap):.1f}; largest gap (d): median {np.median(max_gap):.0f}, max {np.nanmax(max_gap):.0f}",
        f"median TOA uncertainty (us): median {np.median(med_err):.0f}, range {np.nanmin(med_err):.1f}-{np.nanmax(med_err):.0f}",
        f"published red noise (TNRedAmp present): {has_red.sum()} of {len(rows)}; "
        f"TNRedGam median {np.nanmedian(red_gam):.2f}, range {np.nanmin(red_gam):.2f}-{np.nanmax(red_gam):.2f}",
        f"glitch terms in .par: {gl.sum()} pulsars on the P-Pdot plot; matched to ATNF: {len(P)} of {len(rows)}",
    ]
    (ROOT / "results/phase1/sample_stats.txt").write_text("\n".join(stats) + "\n")
    print("\n".join(stats))


if __name__ == "__main__":
    main()
