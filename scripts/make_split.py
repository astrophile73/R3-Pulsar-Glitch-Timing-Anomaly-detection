"""Task 1.8: freeze the pulsar-level split (test set + K development folds).

    python scripts/make_split.py

Inputs: results/phase1/residual_summary.csv, results/phase1/glitches_in_span.csv, configs/split.yaml.
Outputs (committed, then never edited):
- data/processed/splits/test_pulsars.txt : one pulsar per line
- data/processed/splits/assignments.csv  : psr, set (test | fold0..foldK-1), stratum, reason
- results/phase1/split_balance.txt        : balance of test vs development
Deterministic: the same inputs and seed always give the same split.
Once data/processed/splits/test_pulsars.txt exists (it is frozen when committed), the script
only checks that it reproduces the frozen file and never overwrites it.
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "splits"


def main():
    cfg = yaml.safe_load((ROOT / "configs/split.yaml").read_text())
    rows = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv"))
            if r["source"] == "pulsars" and not r["error"] and not r["binary"]}
    psrs = sorted(rows)
    glitch_psrs = {r["psr"] for r in csv.DictReader(open(ROOT / "results/phase1/glitches_in_span.csv"))}

    reason = {}
    for p in psrs:
        why = []
        if cfg["dev_only"]["catalogued_glitch"] and p in glitch_psrs:
            why.append("catalogued glitch in span")
        if cfg["dev_only"]["par_glitch_terms"] and int(rows[p]["n_glitch_par"]) > 0:
            why.append("glitch terms in .par")
        if p in cfg["dev_only"]["extra"]:
            why.append(cfg["dev_only"]["extra"][p])
        reason[p] = "; ".join(why)

    maxgap = np.array([float(rows[p]["max_gap_d"]) for p in psrs])
    edges = np.quantile(maxgap, np.linspace(0, 1, cfg["strata"]["max_gap_quantiles"] + 1)[1:-1])
    stratum = {p: f"red{'Y' if rows[p]['red_amp'] else 'N'}_gap{int(np.searchsorted(edges, g, side='right'))}"
               for p, g in zip(psrs, maxgap)}

    rng = np.random.default_rng(cfg["seed"])
    n_test = round(cfg["test_fraction"] * len(psrs))
    eligible = defaultdict(list)
    for p in psrs:
        if not reason[p]:
            eligible[stratum[p]].append(p)
    # allocate the test count to strata in proportion to eligible pulsars (largest remainder)
    tot = sum(len(v) for v in eligible.values())
    quota = {s: n_test * len(v) / tot for s, v in eligible.items()}
    alloc = {s: int(q) for s, q in quota.items()}
    for s in sorted(quota, key=lambda s: quota[s] - alloc[s], reverse=True)[: n_test - sum(alloc.values())]:
        alloc[s] += 1
    test = set()
    for s in sorted(eligible):
        test.update(rng.choice(sorted(eligible[s]), size=alloc[s], replace=False).tolist())

    # development folds: dev-only pulsars spread first, then the rest stratum by stratum
    k, assign, counter = cfg["n_folds"], {}, 0
    dev_only = [p for p in psrs if reason[p]]
    for p in rng.permutation(dev_only).tolist():
        assign[p] = f"fold{counter % k}"; counter += 1
    for s in sorted(set(stratum.values())):
        rest = [p for p in psrs if stratum[p] == s and p not in test and p not in assign]
        for p in rng.permutation(rest).tolist():
            assign[p] = f"fold{counter % k}"; counter += 1
    for p in test:
        assign[p] = "test"

    frozen = OUT / "test_pulsars.txt"
    new_text = "\n".join(sorted(test)) + "\n"
    if frozen.exists():
        same = frozen.read_text() == new_text
        print("Frozen split exists: " + ("reproduced exactly." if same else
              "DIFFERS from what these inputs give. The frozen file stands; investigate the inputs."))
        return 0 if same else 1
    OUT.mkdir(parents=True, exist_ok=True)
    frozen.write_text(new_text)
    with open(OUT / "assignments.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["psr", "set", "stratum", "dev_only_reason"])
        for p in psrs:
            w.writerow([p, assign[p], stratum[p], reason[p]])

    def describe(name, group):
        g = lambda key: np.array([float(rows[p][key]) for p in group])
        red = np.mean([bool(rows[p]["red_amp"]) for p in group])
        return (f"{name:8s} n={len(group):3d}  red={red:5.1%}  max_gap med={np.median(g('max_gap_d')):6.0f} d  "
                f"med_gap med={np.median(g('median_gap_d')):5.1f} d  span med={np.median(g('span_d'))/365.25:4.2f} yr  "
                f"sigma_TOA med={np.median(g('median_err_us')):6.0f} us  N_TOA med={np.median(g('ntoa')):5.0f}")

    dev = [p for p in psrs if assign[p] != "test"]
    lines = [f"isolated pulsars: {len(psrs)}; test {len(test)}; development {len(dev)} "
             f"({len(dev_only)} dev-only); seed {cfg['seed']}; max-gap tercile edges {np.round(edges, 1).tolist()} d",
             describe("test", sorted(test)), describe("dev", dev)]
    lines += [describe(f, [p for p in psrs if assign[p] == f]) for f in [f"fold{i}" for i in range(k)]]
    for key in ("max_gap_d", "median_gap_d", "span_d", "median_err_us", "ntoa"):
        a = [float(rows[p][key]) for p in test]
        b = [float(rows[p][key]) for p in dev if not reason[p]]
        lines.append(f"KS test vs eligible dev, {key:13s}: p = {ks_2samp(a, b).pvalue:.2f}")
    lines.append("dev-only by fold: " + ", ".join(
        f"fold{i}: " + " ".join(sorted(p for p in dev_only if assign[p] == f'fold{i}')) for i in range(k)))
    (ROOT / "results/phase1/split_balance.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
