"""Task 2.7b follow-up (option B), analysed exactly as pre-registered in docs/decisions.md
(2026-12-03, before any code or run).

    python scripts/hmm_followup.py

Simulations: data/interim/hmm_sims_b (fresh seed; epochs uniform in time from the 3rd TOA, as Dunn
et al.'s public upper-limit code). HMM results: data/interim/hmm_results_b (ln K at gaps g-1, g, g+1).
Detection: ln K > ln 10^0.5 in ANY of g-1, g, g+1 (as do_matlab_analysis_ul.m). Limit: first upward
crossing of Pd = 0.9, log-linear interpolation over the 9 sizes. Rule: every shared pulsar within
3x of Table 6. The first run's FAIL stands regardless; this run can only explain it.
Also: the neighbour-gap false-alarm rate on the first run's 100 noise-only scans (fraction of
datasets where ANY window of 3 consecutive gaps fires; an upper bound for one injected window).
Writes results/phase2/hmm_followup.txt.
"""

import csv
import importlib.util
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TH = np.log(10**0.5)
_spec = importlib.util.spec_from_file_location("cb", ROOT / "scripts/completeness_baseline.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)


def load(dirname, psr, pattern):
    res = {}
    for f in (ROOT / dirname).glob(f"{psr}_{pattern}_*.npz"):
        st, i0 = f.stem.rsplit("_", 2)[1:]
        for j, b in enumerate(np.load(f, allow_pickle=True)["lnbf"]):
            res[(st, int(i0) + j)] = np.asarray(b, float)
    return res


def main():
    truth = list(csv.DictReader(open(ROOT / "results/phase2/hmm_sims_b_truth.csv")))
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    first = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase2/hmm_vs_dunn.csv"))}
    lines = ["Task 2.7b follow-up (pre-registered 2026-12-03): epochs from the 3rd TOA; detection in gap g-1, g or g+1",
             "pulsar        Table 6   first run (HMM/T6)    follow-up limit [16-84%]          HMM/T6  within 3x   n per size   null FA, 3-gap window, any position",
             ]
    rng = np.random.default_rng(20261204)
    verdict, complete = [], True
    for psr in sorted({r["psr"] for r in truth}):
        res = load("data/interim/hmm_results_b", psr, "s*")
        sizes, pd, n = [], [], []
        for i in range(9):
            rows = [r for r in truth if r["psr"] == psr and r["set"] == f"s{i}"]
            det = []
            for r in rows:
                v = res.get((f"s{i}", int(r["sim"])))
                if v is None:
                    continue
                g = int(r["gap_index"])
                det.append(np.nanmax(v[g - 1:g + 2]) > TH)
            sizes.append(float(rows[0]["dfof"]))
            pd.append(np.mean(det) if det else np.nan)
            n.append(len(det))
        complete &= all(k == 100 for k in n)
        lg = np.log10(sizes)
        pda = np.nan_to_num(np.array(pd), nan=0.0)
        if pda[0] >= 0.9:
            pt, flag = lg[0], "<"
        elif pda.max() < 0.9:
            pt, flag = lg[-1], ">"
        else:
            pt, flag = cb.crossing(lg, pda, 0.9), ""
        lo = hi = np.nan
        if flag == "" and all(k == 100 for k in n):
            bs = [cb.crossing(lg, rng.binomial(100, pda) / 100, 0.9) for _ in range(2000)]
            lo, hi = np.nanpercentile(bs, [16, 84])
        ratio = 10**pt / dunn[psr]
        ok = flag == "" and abs(np.log10(ratio)) <= np.log10(3)
        verdict.append(ok)
        nulls = load("data/interim/hmm_results", psr, "null")
        fa = sum(np.nanmax(np.convolve(np.nan_to_num(v > TH).astype(float), np.ones(3), "valid")) > 0
                 for v in nulls.values())
        ci = f"[{10**lo:.2e}-{10**hi:.2e}]" if np.isfinite(lo) else "[-]"
        lines.append(f"{psr}  {dunn[psr]:.1e}   {first[psr]['hmm_limit']:>9s} ({float(first[psr]['hmm_over_dunn'] or 'nan'):5.2f})"
                     f"    {flag}{10**pt:.2e} {ci:25s}  {ratio:5.2f}   {str(ok):9s}  {min(n)}-{max(n)}       {fa}/{len(nulls)}")
        lines.append(f"    Pd per size: {' '.join(f'{p:.2f}' for p in pd)}")
    if complete:
        lines.append(f"FOLLOW-UP RULE (every shared pulsar within 3x of Table 6): {'PASS' if all(verdict) else 'FAIL'}"
                     "   [the first run's pre-registered FAIL stands]")
    else:
        lines.append("INCOMPLETE: not all sizes have 100 datasets; no verdict")
    text = "\n".join(lines) + "\n"
    (ROOT / "results/phase2/hmm_followup.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
