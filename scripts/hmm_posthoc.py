"""Task 2.7b, POST-HOC diagnostics of the HMM pass-rule failure (defined after seeing the results;
they do not change the verdict in results/phase2/hmm_vs_dunn.txt).

    python scripts/hmm_posthoc.py

1. Where the HMM misses large injections (sizes 2x-10x Table 6): injected-gap length and index.
2. Epoch range: Dunn et al.'s public upper-limit code (ldunn/glitch_hmm, hmm_wrapper/
   do_ul_sigmoid_fit.py) draws GLEP uniform in time from toas[2] (the 3rd TOA) to toas[-2]; we drew
   from the 2nd TOA. Our epochs are uniform in time, so keeping only injections after the 3rd TOA
   reproduces their distribution exactly.
Not tested here (needs new runs): their detection rule (ln K above threshold in the injected gap OR
either neighbour, do_matlab_analysis_ul.m), their noise injection (libstempo add_efac/add_rednoise)
and their F0/F1 refit before the HMM. Their public code may be later than the 2022 analysis.
Writes results/phase2/hmm_posthoc.txt.
"""

import collections
import csv
import importlib.util
from pathlib import Path

import numpy as np

from psrglitch.simulate import SimSetup

ROOT = Path(__file__).resolve().parents[1]
TH = np.log(10**0.5)
_spec = importlib.util.spec_from_file_location("cb", ROOT / "scripts/completeness_baseline.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)


def main():
    truth = list(csv.DictReader(open(ROOT / "results/phase2/hmm_sims_truth.csv")))
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    out = ["POST HOC (defined after the pass-rule result; does not change it)",
           "", "1. HMM misses at sizes 2x-10x Table 6, by injected gap",
           "pulsar        Pd    missed  gap length median det/missed [d]  Pd in gaps >100 d (n)  gaps holding the misses (index: n)"]
    rows2 = ["", "2. Epoch range as in Dunn et al.'s public UL code (uniform in time from the 3rd TOA)",
             "pulsar        Table 6   as run (from 2nd TOA)   from 3rd TOA         datasets kept per size"]
    for psr in sorted({r["psr"] for r in truth}):
        s = SimSetup.load(ROOT / f"data/interim/sim_cache/{psr}.npz")
        L = np.diff(s.mjd)
        res = {}
        for f in (ROOT / "data/interim/hmm_results").glob(f"{psr}_s*.npz"):
            st, i0 = f.stem.rsplit("_", 2)[1:]
            for j, b in enumerate(np.load(f, allow_pickle=True)["lnbf"]):
                res[(st, int(i0) + j)] = np.asarray(b, float)
        det, gl, gi = [], [], []
        sizes, pa, pb, nk = [], [], [], []
        for i in range(9):
            rr = [r for r in truth if r["psr"] == psr and r["set"] == f"s{i}"]
            g = np.array([int(r["gap_index"]) for r in rr])
            d = np.array([res[(f"s{i}", int(r["sim"]))][int(r["gap_index"])] > TH for r in rr])
            keep = np.array([float(r["epoch_mjd"]) > s.mjd[2] for r in rr])
            sizes.append(float(rr[0]["dfof"]))
            pa.append(d.mean())
            pb.append(d[keep].mean())
            nk.append(int(keep.sum()))
            if i >= 5:
                det += list(d); gl += list(L[g]); gi += list(g)
        det, gl, gi = map(np.array, (det, gl, gi))
        big = gl > 100
        miss = collections.Counter(gi[~det]).most_common(3)
        out.append(f"{psr}  {det.mean():.2f}  {np.sum(~det):5d}   {np.median(gl[det]):6.0f} / {np.median(gl[~det]) if (~det).any() else float('nan'):6.0f}"
                   f"                {det[big].mean() if big.any() else float('nan'):.2f} ({big.sum()})            "
                   + ", ".join(f"{k}: {v}" for k, v in miss) + f"   [gap lengths: {', '.join(f'{L[k]:.0f} d' for k, _ in miss)}]")
        lg = np.log10(sizes)
        la, lb = cb.crossing(lg, np.array(pa), 0.9), cb.crossing(lg, np.array(pb), 0.9)
        f = lambda x: f"{10**x:.2e} ({10**x / dunn[psr]:5.2f}x)"
        rows2.append(f"{psr}  {dunn[psr]:.1e}   {f(la):22s}  {f(lb):22s}  {min(nk)}-{max(nk)}")
    text = "\n".join(out + rows2) + "\n"
    (ROOT / "results/phase2/hmm_posthoc.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
