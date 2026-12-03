"""Task 2.7b: prepare HMM inputs (as ldunn/glitch_hmm's run_hmm.py does) and run the first
detection stage in Octave for many .tim files at once.

Run with the separate HMM environment (Python 3.11, libstempo, Octave); TEMPO2 must be set:
    TEMPO2=~/miniforge3/envs/hmm/share/tempo2 ~/miniforge3/envs/hmm/bin/python \
        scripts/hmm/run_hmm_stage1.py --par X.par --tims a.tim b.tim ... --out out.npz [--doi dunn|demo]

DOI "dunn": Dunn et al. 2022 Table 2 (frequency [-3, 3]e-7 Hz in 4e-10 Hz bins; fdot
[max(0.1 F1, -1e-14), min(-0.1 F1, 1e-14)] in 11 bins; sigma = max(dfdot / sqrt(<z>), 1e-21)).
DOI "demo": the repository's J1452-6036 demo settings.
Engine "octave" (default): Dunn's MATLAB code under Octave. Engine "gpu": scripts/hmm/hmm_gpu.py
(PyTorch port) run in the project environment on the same input files.
Output .npz: per .tim, the ln Bayes factors for one glitch at each HMM gap (array of length
N_TOA - 1, NaN at the edges), and the sorted TOA MJDs the HMM used.
"""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HMM_CODE = ROOT.parent / "external" / "glitch_hmm" / "matlab_code_logs_stable"


def grids(doi, f1):
    if doi == "demo":
        freqs = np.arange(-3e-7, 3e-6 + 1e-8, 1e-8)
        fdots = np.arange(-1e-15, 1e-15 + 1e-16, 1e-16)
    else:
        freqs = np.arange(-3e-7, 3e-7 + 4e-10 / 2, 4e-10)
        lo, hi = max(0.1 * f1, -1e-14), min(-0.1 * f1, 1e-14)
        fdots = np.linspace(lo, hi, 11)
    if len(fdots) % 2 == 0:                                  # as run_hmm.py: odd number of fdot bins
        fdots = np.linspace(fdots[0], fdots[-1], len(fdots) + 1)
    return freqs, fdots


def main():
    import libstempo
    import pulsar_hmm.HMM as HMM

    ap = argparse.ArgumentParser()
    ap.add_argument("--par", required=True)
    ap.add_argument("--tims", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--doi", default="dunn", choices=["dunn", "demo"])
    ap.add_argument("--engine", default="octave", choices=["octave", "gpu"])
    ap.add_argument("--neighbours", action="store_true",
                    help="with --gaps: also evaluate the gaps either side (Dunn et al.'s public UL code)")
    ap.add_argument("--gaps", nargs="+", type=int, default=None,
                    help="0-based gap index per .tim (gap k lies between sorted TOAs k and k+1) to "
                         "evaluate only that gap; the HMM's MATLAB index is k + 1")
    args = ap.parse_args()
    f1 = libstempo.tempopulsar(parfile=args.par, timfile=args.tims[0])["F1"].val
    freqs, fdots = grids(args.doi, f1)
    work = Path(tempfile.mkdtemp(prefix="hmm_"))
    dirs, mjds = [], []
    for i, tim in enumerate(args.tims):
        h = HMM.HMM.from_tempo2(args.par, tim, freqs, fdots, None, [])
        sigma = max(np.diff(fdots)[0] / np.sqrt(np.mean(h.zs)), 1e-21)
        w = work / f"d{i:05d}"
        w.mkdir()
        for name, arr in (("kappas", h.kappas), ("freqs", h.freqs), ("fdots", h.fdots), ("zs", h.zs)):
            np.savetxt(w / f"{name}.dat", arr)
        np.savetxt(w / "params.txt", [h.f_fiducial, -h.fd_fiducial, h.fdd_fiducial, sigma])
        if args.gaps is not None:
            g = args.gaps[i] + 1
            np.savetxt(w / "gaps.txt", [g - 1, g, g + 1] if args.neighbours else [g], fmt="%d")
        dirs.append(str(w))
        mjds.append(np.concatenate([[0.0], np.cumsum(h.zs) / 86400.0]))
    (work / "list.txt").write_text("\n".join(dirs) + "\n")
    if args.engine == "gpu":
        res = subprocess.run([str(ROOT.parent / "pulsar_env" / "bin" / "python"), str(HERE / "hmm_gpu.py"),
                              "--list", str(work / "list.txt")], stdout=subprocess.DEVNULL,
                             stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            raise RuntimeError("GPU engine failed:\n" + res.stderr[-2000:])
    else:
        run_octave(work)
    lnbf = [np.loadtxt(Path(d) / "lnbf.dat") for d in dirs]
    np.savez(args.out, lnbf=np.array(lnbf, dtype=object), dt_days=np.array(mjds, dtype=object),
             tims=np.array(args.tims), doi=args.doi, sigma=sigma, n_freq=len(freqs), n_fdot=len(fdots),
             engine=args.engine)
    shutil.rmtree(work)
    print(f"{len(dirs)} datasets; grid {len(freqs)} x {len(fdots)}; sigma {sigma:.3e}; engine {args.engine}")


def run_octave(work):
    cmd = (f"addpath('{HMM_CODE}'); addpath('{HMM_CODE}/HMM'); addpath('{HMM_CODE}/Utilities'); "
           f"addpath('{HERE}'); addpath('{HERE}/octave_compat'); stage1_bf('{work}/list.txt');")
    prefix = Path(os.environ.get("CONDA_PREFIX", Path.home() / "miniforge3/envs/hmm"))
    env = dict(os.environ, OCTAVE_HOME=str(prefix))         # what `conda activate` would set
    res = subprocess.run([str(prefix / "bin" / "octave-cli"), "--no-gui", "--quiet", "--eval", cmd],
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError("Octave failed:\n" + res.stderr[-2000:])


if __name__ == "__main__":
    main()
