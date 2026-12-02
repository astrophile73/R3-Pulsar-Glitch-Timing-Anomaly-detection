"""Task 2.6: summarise baseline completeness, versions 1 and 2 side by side.

    python scripts/completeness_summary.py

Adds, from the Pd curves, the UPPER EDGE of each pulsar's detection band: the size above the
90 % limit where Pd falls back below 0.9 (large glitches wrap the residuals and a residual-
based test stops recognising them). Writes results/phase2/baseline_versions.txt and
reports/figures/phase2_baseline_completeness.png.
"""

import collections
import csv
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/phase2"
BLUE, ORANGE, GREY, TEXT2 = "#257de0", "#f47230", "#c8c8c8", "#666666"


def load(tag):
    rows = {r["psr"]: r for r in csv.DictReader(open(OUT / f"baseline_completeness{tag}.csv"))}
    cur = collections.defaultdict(list)
    for c in csv.DictReader(open(OUT / f"baseline_pd_curves{tag}.csv")):
        cur[c["psr"]].append((float(c["log10_dfof"]), float(c["pd"])))
    for p, r in rows.items():
        a = np.array(cur[p])
        l90 = float(r["log10_limit90"])
        upper = np.nan
        if np.isfinite(l90):
            after = np.nonzero((a[:, 0] > l90) & (a[:, 1] < 0.9))[0]
            upper = a[after[0], 0] if len(after) else np.inf
        r["log10_upper90"] = upper
    return rows, cur


def summary(rows, label):
    f = lambda k: np.array([float(r[k]) for r in rows.values()])
    l90, up = f("log10_limit90"), f("log10_upper90")
    ok = np.isfinite(l90)
    width = up[ok] - l90[ok]
    lines = [f"[{label}] 90% limit for {ok.sum()}/{len(rows)}: median {10**np.median(l90[ok]):.2e}, "
             f"mean {np.mean(10**l90[ok]):.2e}; band width (upper edge - limit) median {np.median(width):.2f} dex",
             f"[{label}] independent FAP: median {np.median(f('fap_independent')):.4f}; within the 95% band "
             f"that includes threshold error: {np.mean(np.abs(f('fap_independent') - 0.01) <= 1.96 * np.sqrt(2) * np.sqrt(0.0099 / 20000)):.2f} "
             f"(expected 0.95)"]
    lines.append(f"[{label}] hard negatives above threshold (median): " + ", ".join(
        f"{k[4:]} {np.median(f(k)):.3f}" for k in next(iter(rows.values())) if k.startswith("far_")))
    return lines


def main():
    v1, c1 = load("")
    lines = summary(v1, "v1 max z over gaps")
    have2 = (OUT / "baseline_completeness_v2.csv").exists()
    if have2:
        v2, c2 = load("_v2")
        lines += summary(v2, "v2 z at best-fitting gap")
        common = [p for p in v1 if np.isfinite(float(v1[p]["log10_limit90"])) and np.isfinite(float(v2[p]["log10_limit90"]))]
        d = np.array([float(v2[p]["log10_limit90"]) - float(v1[p]["log10_limit90"]) for p in common])
        lines.append(f"v2 - v1 limit (dex) over {len(common)} pulsars: median {np.median(d):+.3f}, 5-95% {np.quantile(d, .05):+.3f} to {np.quantile(d, .95):+.3f}")
    (OUT / "baseline_versions.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    rows, cur = (v2, c2) if have2 else (v1, c1)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4))
    for p, cc in cur.items():
        a = np.array(cc)
        a1.plot(a[:, 0], a[:, 1], color=GREY, lw=0.6, alpha=0.6)
    for p in ("J1730-2304", "J1731-4744", "J0134-2937"):
        if p in cur:
            a = np.array(cur[p])
            a1.plot(a[:, 0], a[:, 1], lw=2, label=p)
    a1.axhline(0.9, color=TEXT2, ls="--", lw=0.8)
    a1.set(xlabel="log10 Δν/ν injected", ylabel="Detection probability (at injected gap, 1% FAP)",
           title="Completeness curves, development pulsars", xlim=(-12, -5))
    a1.legend(frameon=False, fontsize=8)
    l90 = np.array([float(r["log10_limit90"]) for r in rows.values()])
    gap = np.array([float(r["max_gap_d"]) for r in rows.values()])
    red = np.array([r["has_red"] == "True" for r in rows.values()])
    ok = np.isfinite(l90)
    a2.scatter(gap[ok & ~red], 10 ** l90[ok & ~red], s=14, color=BLUE, label="white noise only")
    a2.scatter(gap[ok & red], 10 ** l90[ok & red], s=14, color=ORANGE, label="published red noise")
    a2.set(xscale="log", yscale="log", xlabel="Largest TOA gap (d)", ylabel="90% completeness Δν/ν",
           title="Baseline (v2) 90% limit vs largest gap")
    a2.legend(frameon=False, fontsize=8)
    a2.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    for ax in (a1, a2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "reports/figures/phase2_baseline_completeness.png", dpi=160)


if __name__ == "__main__":
    main()
