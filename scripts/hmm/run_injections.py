"""Task 2.7b: run Dunn et al.'s HMM on every simulated dataset, in parallel and resumably.

Run with the HMM environment:
    TEMPO2=~/miniforge3/envs/hmm/share/tempo2 ~/miniforge3/envs/hmm/bin/python \
        scripts/hmm/run_injections.py [--workers 8] [--chunk 20] [--n-null 20]

Injection sets s0..s8: only the injected gap is evaluated (the pass rule scores ln K there).
Null set: the first n_null datasets per pulsar with ALL gaps evaluated (empirical
false-alarm rate of K_th = 10^0.5, reported alongside), one dataset per batch because a full
scan costs ~N_TOA^2 (about an hour per dataset for J1452-6036). Jobs run most expensive first.
Batches whose output already exists are skipped, so an interrupted run can be resumed.
Outputs: data/interim/hmm_results/<PSR>_<set>_<first index>.npz
"""

import argparse
import csv
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIMS = ROOT / "data/interim/hmm_sims"
OUT = ROOT / "data/interim/hmm_results"
TRUTH = ROOT / "results/phase2/hmm_sims_truth.csv"


def run(job):
    par, tims, gaps, out, engine, neighbours = job
    if out.exists():
        return f"skip {out.name}"
    cmd = [sys.executable, str(ROOT / "scripts/hmm/run_hmm_stage1.py"), "--par", str(par),
           "--tims", *map(str, tims), "--out", str(out), "--doi", "dunn", "--engine", engine]
    if gaps is not None:
        cmd += ["--gaps", *map(str, gaps)] + (["--neighbours"] if neighbours else [])
    res = subprocess.run(cmd, capture_output=True, text=True)
    return f"{'ok  ' if res.returncode == 0 else 'FAIL'} {out.name}" + ("" if res.returncode == 0 else "\n" + res.stderr[-800:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=20)
    ap.add_argument("--n-null", type=int, default=20)
    ap.add_argument("--engine", default="octave", choices=["octave", "gpu"],
                    help="gpu: scripts/hmm/hmm_gpu.py, validated against Octave (docs/decisions.md 2026-12-03); "
                         "input preparation still runs in parallel on the CPU, GPU jobs run one at a time")
    ap.add_argument("--protocol", default="first", choices=["first", "dunn_code"],
                    help="dunn_code: task 2.7b follow-up sims (hmm_sims_b), neighbour gaps evaluated")
    args = ap.parse_args()
    sims, out, truth_path, nb = SIMS, OUT, TRUTH, False
    if args.protocol == "dunn_code":
        sims, out, truth_path, nb = ROOT / "data/interim/hmm_sims_b", ROOT / "data/interim/hmm_results_b", \
            ROOT / "results/phase2/hmm_sims_b_truth.csv", True
    out.mkdir(parents=True, exist_ok=True)
    truth = list(csv.DictReader(open(truth_path)))
    jobs = []
    for psr in sorted({r["psr"] for r in truth}):
        par = sims / psr / f"{psr}.par"
        for st in sorted({r["set"] for r in truth if r["psr"] == psr}):
            rows = [r for r in truth if r["psr"] == psr and r["set"] == st]
            if st == "null":
                rows = rows[: args.n_null]
            step = 1 if st == "null" else args.chunk
            for i in range(0, len(rows), step):
                part = rows[i:i + step]
                tims = [sims / psr / st / f"sim_{int(r['sim']):03d}.tim" for r in part]
                gaps = None if st == "null" else [int(r["gap_index"]) for r in part]
                jobs.append((par, tims, gaps, out / f"{psr}_{st}_{i:03d}.npz", args.engine, nb))
    ntoa = {}
    for par, tims, gaps, _, _, _ in jobs:
        if par not in ntoa:
            ntoa[par] = sum(1 for l in open(tims[0]) if l.strip() and not l.startswith(("FORMAT", "MODE", "C ", "#")))
    cost = lambda j: ntoa[j[0]] ** 2 if j[2] is None else ntoa[j[0]] * len(j[1])
    jobs.sort(key=cost, reverse=True)
    print(f"{len(jobs)} batches, {args.workers} in parallel", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for k, msg in enumerate(pool.map(run, jobs), 1):
            print(f"[{k}/{len(jobs)}] {msg}", flush=True)


if __name__ == "__main__":
    main()
