"""Task 2.7: compare the baseline's 90% limits with Dunn et al. 2022 (gate G2, part 2).

    python scripts/compare_dunn.py

Rule (fixed before running, docs/decisions.md 2026-12-02): G2 part 2 passes if every shared
pulsar (Table 6, phase-coherent in our pipeline) has a baseline v2 90% limit within a factor 3
of Dunn's. Also reported, as context:
- the Monte Carlo scatter a 100-injection estimate (Dunn's protocol) carries for each
  pulsar: the binomial error of Pd at 0.9 with n = 100 (0.03), converted to dex through the
  slope of our own Pd curve at its 90 % crossing;
- the population mean over development pulsars against Dunn's mean over all 282.
Writes results/phase2/dunn_comparison.csv and dunn_comparison.txt.
"""

import collections
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FACTOR = 3.0


def main():
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    ours = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase2/baseline_completeness_v2.csv"))}
    coh = {r["psr"]: r["verdict"] for r in csv.DictReader(open(ROOT / "results/phase2/coherence.csv")) if r["source"] == "pulsars"}
    cur = collections.defaultdict(list)
    for c in csv.DictReader(open(ROOT / "results/phase2/baseline_pd_curves_v2.csv")):
        cur[c["psr"]].append((float(c["log10_dfof"]), float(c["pd"])))
    rows = []
    for psr, d in dunn.items():
        if psr not in ours:
            rows.append({"psr": psr, "dunn": d, "ours": "", "ratio": "", "within3": "",
                         "status": f"excluded: {coh.get(psr, 'not in sample')} solution (task 2.0)"})
            continue
        lo = float(ours[psr]["log10_limit90"])
        a = np.array(cur[psr])
        j = int(np.searchsorted(a[:, 0], lo))
        slope = (a[j, 1] - a[j - 1, 1]) / (a[j, 0] - a[j - 1, 0])          # dPd / d log10 size at 90 %
        rows.append({"psr": psr, "dunn": d, "ours": 10**lo, "ratio": 10**lo / d,
                     "within3": abs(lo - np.log10(d)) <= np.log10(FACTOR),
                     "within2": abs(lo - np.log10(d)) <= np.log10(2.0),
                     "ours_mc_dex": float(ours[psr]["limit90_sd_dex"]),
                     "dunn_like_mc_dex": 0.03 / slope if slope > 0 else np.nan,
                     "max_gap_d": float(ours[psr]["max_gap_d"]), "median_sigma_us": float(ours[psr]["median_sigma_us"]),
                     "status": "compared"})
    with open(ROOT / "results/phase2/dunn_comparison.csv", "w", newline="") as fh:
        keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[1].keys()).index(k) if k in rows[1] else 99)
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    comp = [r for r in rows if r["status"] == "compared"]
    passed = all(r["within3"] for r in comp)
    lim = np.array([float(r["log10_limit90"]) for r in ours.values() if r["log10_limit90"] not in ("", "nan")])
    lines = [f"shared pulsars: {len(comp)} of {len(rows)} in Table 6 (others excluded as incoherent)"]
    for r in rows:
        if r["status"] == "compared":
            lines.append(f"  {r['psr']:12s} Dunn {r['dunn']:.2e}  baseline {r['ours']:.2e}  ratio {r['ratio']:.2f}  "
                         f"({np.log10(r['ratio']):+.2f} dex)  within 3x: {r['within3']}  within 2x: {r['within2']}  "
                         f"MC: ours {r['ours_mc_dex']:.3f} dex, a 100-injection estimate ~{r['dunn_like_mc_dex']:.3f} dex")
        else:
            lines.append(f"  {r['psr']:12s} Dunn {r['dunn']:.2e}  {r['status']}")
    lines += [f"G2 part 2 (every shared pulsar within {FACTOR:.0f}x): {'PASS' if passed else 'FAIL'}; "
              f"within 2x: {sum(r['within2'] for r in comp)}/{len(comp)}; median ratio {np.median([r['ratio'] for r in comp]):.2f}",
              f"context: baseline mean over {len(lim)} development pulsars {np.mean(10**lim):.2e} vs Dunn mean over 282 = 1.9e-08 "
              f"(ratio {np.mean(10**lim) / 1.9e-8:.2f}); medians are not given by Dunn"]
    (ROOT / "results/phase2/dunn_comparison.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
