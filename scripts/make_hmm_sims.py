"""Task 2.7b: simulated TOA files for running Dunn et al.'s HMM on OUR simulations.

    python scripts/make_hmm_sims.py [--n 100] [--n-null 200]

For each shared pulsar (Dunn et al. 2022 Table 6, coherent in our pipeline): TOAs built the way
Dunn et al. built theirs (their App. B), from our simulator's ingredients:
  noise-free TOAs from the timing model we use WITH ITS CATALOGUED GLITCHES REMOVED
  (make_fake_toas_fromtim, real epochs, frequencies and errors), plus a draw from the published noise model (psrglitch.noise:
  TempoNest white + red) and an F0 step at an epoch uniform between the 2nd and the
  second-to-last TOA. No fit is applied: the HMM analyses raw TOAs.
Sizes: 9 values of dnu/nu log-spaced from 0.1x to 10x Dunn's Table 6 limit; n datasets each;
plus n_null noise-only datasets (the HMM's real false-alarm rate at K_th = 10^0.5).
Writes data/interim/hmm_sims/<PSR>/{null,s0..s8}/sim_###.tim, the .par used, and
results/phase2/hmm_sims_truth.csv (epoch, injected gap index, size).

--protocol dunn_code (task 2.7b follow-up, pre-registered 2026-12-03): fresh seed 20261203,
epochs from the 3rd TOA (as Dunn et al.'s public upper-limit code), no noise-only sets; writes
data/interim/hmm_sims_b/ and results/phase2/hmm_sims_b_truth.csv. --psrs and --truth allow one
process per pulsar (per-pulsar seeds, so the outputs do not depend on how the run is split).
"""

import argparse
import copy
import csv
import shutil
import warnings
import zlib
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/interim/hmm_sims"
PSRS = ["J1257-1027", "J1452-6036", "J1703-4851", "J1731-4744", "J1740-3015"]
SEED = 20261202


def main():
    warnings.filterwarnings("ignore")
    import astropy.units as u
    from pint.simulation import make_fake_toas_fromtim

    from psrglitch.io import load_pulsar
    from psrglitch.simulate import SimSetup, draw_epochs, glitch_signal

    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--n-null", type=int, default=200)
    ap.add_argument("--protocol", default="first", choices=["first", "dunn_code"])
    ap.add_argument("--psrs", nargs="+", default=PSRS)
    ap.add_argument("--truth", default=None)
    args = ap.parse_args()
    out_dir, seed, first = OUT, SEED, 1
    truth_path = ROOT / "results/phase2/hmm_sims_truth.csv"
    if args.protocol == "dunn_code":
        out_dir, seed, first, args.n_null = ROOT / "data/interim/hmm_sims_b", 20261203, 2, 0
        truth_path = ROOT / "results/phase2/hmm_sims_b_truth.csv"
    if args.truth:
        truth_path = Path(args.truth)
    cfg = yaml.safe_load((ROOT / "configs/data.yaml").read_text())
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    truth = []
    for psr in args.psrs:
        src = cfg["version_overrides"].get(psr, "pulsars")
        tim = ROOT / f"data/raw/utmost/{src}/{psr}/{psr}.tim"
        par = ROOT / cfg["timing_overrides"][psr] if psr in cfg["timing_overrides"] else ROOT / f"data/raw/utmost/{src}/{psr}/{psr}.par"
        model, _, _ = load_pulsar(par, tim)
        # The release/re-timed .par carries the catalogued glitches; TOAs made from it would put the
        # real glitch into every "noise-only" dataset (bug found in task 2.7b, 2026-12-02). Our
        # simulator's nulls contain no glitch, so remove the Glitch component here as well.
        if "Glitch" in model.components:
            model.remove_component("Glitch")
        assert not any(p.startswith("GL") for p in model.params), f"{psr}: glitch terms left in the model"
        s = SimSetup.load(ROOT / f"data/interim/sim_cache/{psr}.npz")
        base = make_fake_toas_fromtim(str(tim), model, add_noise=False)
        if "pulse_number" in base.table.colnames:
            base.table.remove_column("pulse_number")
        order = np.argsort(base.get_mjds().value)
        assert np.allclose(base.get_mjds().value[order], s.mjd, atol=1e-6), "fake TOAs do not match the cache epochs"
        d = out_dir / psr
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        # the HMM gets the same glitch-free model the TOAs were made from (no local identity lines)
        (d / f"{psr}.par").write_text("".join(l for l in model.as_parfile().splitlines(True)
                                              if not l.startswith(("# User", "# Host", "# OS", "# Python"))))
        rng = np.random.default_rng([seed, zlib.crc32(psr.encode())])
        sizes = dunn[psr] * np.logspace(-1, 1, 9)
        sets = ([("null", 0.0, args.n_null)] if args.n_null else []) + [(f"s{i}", sz, args.n) for i, sz in enumerate(sizes)]
        for name, size, n in sets:
            (d / name).mkdir()
            ep, gap = draw_epochs(s, n, rng, first=first)
            r = s.noise.simulate(s.t_s, s.err_s, rng, n=n) + glitch_signal(s.bmjd, ep, np.full(n, size))
            for k in range(n):
                t = copy.deepcopy(base)
                shift = np.empty(len(order))
                shift[order] = r[k]                       # back to the .tim's own TOA order
                t.adjust_TOAs(shift * u.s)
                f = d / name / f"sim_{k:03d}.tim"
                t.write_TOA_file(str(f), format="tempo2")
                f.write_text("".join(l for l in f.read_text().splitlines(True)
                                     if not l.startswith(("C User", "C Host", "C OS", "C Python"))))
                truth.append({"psr": psr, "set": name, "sim": k, "dfof": size,
                              "epoch_mjd": ep[k] if size else "", "gap_index": int(gap[k]) if size else ""})
        print(f"{psr}: {sum(n for _, _, n in sets)} .tim files; sizes {sizes.min():.2e}-{sizes.max():.2e}")
    with open(truth_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(truth[0]))
        w.writeheader()
        w.writerows(truth)


if __name__ == "__main__":
    main()
