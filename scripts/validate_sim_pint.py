"""Task 2.3: end-to-end check of the fast simulator against PINT (gate G2, part 1).

    python scripts/validate_sim_pint.py [--workers 6]

Protocol (fixed before the first run, 2026-12-02):
- Pulsars: J0134-2937 (TCB, white only), J1731-4744 (modelled glitch, red noise),
  J1257-1027 (extended version), J1644-4559 (most TOAs), J1740-3015 (re-timed .par),
  J0030+0451 (millisecond pulsar: wrapping at small glitches).
- Cases: dnu/nu in {1e-10, 1e-9, 1e-8, 1e-7} at two epochs each (mid-points of the TOA gaps
  nearest 40% and 80% of the span): 48 cases.
- PINT path: add a Glitch component (GLEP, GLF0 = dnu/nu * F0) to the published model; make
  noise-free fake TOAs at the real epochs (make_fake_toas_fromtim); fit the published model
  without the glitch using the true pulse numbers (the authors' fit of data containing an
  unknown glitch); renumber each TOA to the nearest pulse of that fit; refit (WLS, its own
  free parameters, red-noise component dropped); post-fit residuals.
- Fast path: psrglitch.simulate.fit_wrap_fit on the noise-free glitch ramp (barycentric time).
- Revision (2026-12-02, after the first run): the first version wrapped the raw ramp before
  any fit, on both paths. 14 of 48 cases failed, all wrapping cases: a glitch before TZRMJD
  shifts the phase reference, so the raw-ramp wrapping is not defined consistently. Both
  paths now fit before wrapping, which is also the physically right order (see simulate.py).
- Pass: max |PINT - fast| <= max(1e-3 * max |fast|, 0.1 * median TOA error).
The test is noise-free on purpose: the noise model was validated separately (tasks 2.1-2.2);
here only the signal path (glitch, pulse numbering, refit) is compared.

Writes results/phase2/sim_vs_pint.csv and results/phase2/sim_vs_pint.txt.
"""

import argparse
import copy
import csv
import sys
import tempfile
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
PULSARS = ["J0134-2937", "J1731-4744", "J1257-1027", "J1644-4559", "J1740-3015", "J0030+0451"]
SIZES = [1e-10, 1e-9, 1e-8, 1e-7]
FRACS = [0.4, 0.8]


def run_pulsar(psr: str) -> list[dict]:
    warnings.filterwarnings("ignore")
    from pint.fitter import WLSFitter
    from pint.simulation import make_fake_toas_fromtim

    from psrglitch.io import load_pulsar
    from psrglitch.simulate import SimSetup, fit_wrap_fit, glitch_signal

    cfg = yaml.safe_load((ROOT / "configs/data.yaml").read_text())
    src = (cfg.get("version_overrides") or {}).get(psr, "pulsars")
    tim = ROOT / "data/raw/utmost" / src / psr / f"{psr}.tim"
    par = Path(ROOT / (cfg.get("timing_overrides") or {}).get(psr)) if psr in (cfg.get("timing_overrides") or {}) \
        else ROOT / "data/raw/utmost" / src / psr / f"{psr}.par"
    base, real_toas, info = load_pulsar(par, tim)
    setup = SimSetup.load(ROOT / "data/interim/sim_cache" / f"{psr}.npz")
    mjd = setup.mjd
    n_gl = sum(1 for p in base.params if p.startswith("GLEP_"))
    rows = []
    for frac in FRACS:
        k = int(np.argmin(np.abs(mjd - (mjd[0] + frac * (mjd[-1] - mjd[0])))))
        k = min(max(k, 1), len(mjd) - 3)
        tg = 0.5 * (setup.bmjd[k] + setup.bmjd[k + 1])       # middle of a TOA gap (barycentric)
        for dfof in SIZES:
            text = par.read_text() + f"\nGLEP_{n_gl + 1} {tg:.10f}\nGLF0_{n_gl + 1} {dfof * float(base.F0.value):.15e}\n"
            with tempfile.NamedTemporaryFile("w", suffix=".par", delete=False) as fh:
                fh.write(text)
            glm, _, _ = load_pulsar(fh.name, tim)
            Path(fh.name).unlink()
            fake = make_fake_toas_fromtim(str(tim), glm, add_noise=False)
            if "pulse_number" in fake.table.colnames:
                fake.table.remove_column("pulse_number")
            fake.compute_pulse_numbers(glm)                 # true pulse numbers
            m0 = copy.deepcopy(base)
            if "PLRedNoise" in m0.components:
                m0.remove_component("PLRedNoise")
            f1 = WLSFitter(fake, m0, track_mode="use_pulse_numbers")
            f1.fit_toas(maxiter=3)                          # the authors' fit
            r1 = f1.resids.time_resids.to_value("s")
            fake.table["pulse_number"] = np.asarray(fake.table["pulse_number"]) + np.round(r1 / setup.period_s)
            f2 = WLSFitter(fake, copy.deepcopy(f1.model), track_mode="use_pulse_numbers")
            f2.fit_toas(maxiter=3)                          # our pipeline's refit
            r_pint = f2.resids.time_resids.to_value("s")
            r_fast = fit_wrap_fit(setup, glitch_signal(setup.bmjd, np.array([tg]), np.array([dfof]))[0])
            amp = float(np.abs(r_fast).max())
            diff = float(np.abs(r_pint - r_fast).max())
            tol = max(1e-3 * amp, 0.1 * float(np.median(setup.err_s)))
            wrapped = bool(np.any(np.abs(r1) > setup.period_s / 2))   # the fit could not hold phase
            rows.append({"psr": psr, "source": "retimed" if "retimed" in str(par) else src, "epoch_mjd": tg,
                         "dfof": dfof, "wrapped": wrapped, "max_abs_fast_us": amp * 1e6,
                         "max_abs_diff_us": diff * 1e6, "tol_us": tol * 1e6,
                         "prewrap_max_over_P": float(np.abs(r1).max() / setup.period_s), "pass": diff <= tol})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [r for rr in pool.map(run_pulsar, PULSARS) for r in rr]
    out = ROOT / "results/phase2"
    with open(out / "sim_vs_pint.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n_pass = sum(r["pass"] for r in rows)
    lines = [f"cases: {len(rows)}; pass: {n_pass}; fail: {len(rows) - n_pass}  "
             f"(rule: max|PINT-fast| <= max(1e-3*max|fast|, 0.1*median sigma))"]
    for r in rows:
        lines.append(f"  {r['psr']:12s} {r['source'][:8]:8s} MJD {r['epoch_mjd']:9.2f} dnu/nu {r['dfof']:.0e} "
                     f"{'wrap' if r['wrapped'] else '    '}  max|fast| {r['max_abs_fast_us']:12.3f} us  "
                     f"max|diff| {r['max_abs_diff_us']:10.4f} us  tol {r['tol_us']:8.3f}  pre-wrap {r['prewrap_max_over_P']:9.2f} P  {'PASS' if r['pass'] else 'FAIL'}")
    (out / "sim_vs_pint.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if n_pass == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
