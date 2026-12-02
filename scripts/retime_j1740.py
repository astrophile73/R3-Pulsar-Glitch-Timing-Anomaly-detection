"""Task 2.0b: phase-coherent re-timing of J1740-3015.

    python scripts/retime_j1740.py

Finding (2026-12-02): the release pulse numbers (-pn, TRACK -2) are correct, but the release
glitch parameters were never fitted to convergence, so the model drifts by about 5 turns.
One linearised weighted fit of F0, F1 and the phase, frequency and spin-down steps of
glitches 3 and 4 restores coherence. (PINT's downhill fitter refuses the step from chi2r ~ 1e8;
the plain WLS fitter takes it.) The red-noise component is dropped for the fit, as for TRES.

Also scans the epoch of glitch 3, which the release .par (57468.5), Dunn et al. 2022
(57476 +/- 17) and ATNF (57499.4) disagree on.

Writes results/phase2/J1740-3015_retimed.par, results/phase2/retime_j1740.txt, and
data/interim/residuals/retimed/J1740-3015.npz.
"""

import copy
import warnings
from pathlib import Path

import numpy as np

from psrglitch.io import fit_residuals, load_pulsar

ROOT = Path(__file__).resolve().parents[1]
PAR = ROOT / "data/raw/utmost/pulsars/J1740-3015/J1740-3015.par"
TIM = PAR.with_suffix(".tim")
FREE = ["F0", "F1", "GLPH_3", "GLF0_3", "GLF1_3", "GLPH_4", "GLF0_4", "GLF1_4"]
OUT_PAR = ROOT / "results/phase2/J1740-3015_retimed.par"


def fit(model, toas, glep3=None):
    from pint.fitter import WLSFitter

    m = copy.deepcopy(model)
    if "PLRedNoise" in m.components:
        m.remove_component("PLRedNoise")
    for p in m.free_params:
        if p not in FREE + ["RAJ", "DECJ"]:
            getattr(m, p).frozen = True
    for p in FREE:
        getattr(m, p).frozen = False
    if glep3 is not None:
        m.GLEP_3.value = glep3
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = WLSFitter(copy.deepcopy(toas), m, track_mode="use_pulse_numbers")
        f.fit_toas(maxiter=2)
    return f


def main():
    model, toas, info = load_pulsar(PAR, TIM)
    P = 1 / model.F0.value
    mjd = toas.get_mjds().value
    nu = model.F0.value
    f = fit(model, toas)
    res = f.resids.time_resids.to_value("s")
    lines = [
        f"J1740-3015 re-timing (P = {P * 1e3:.2f} ms, N = {toas.ntoas})",
        f"release solution: largest |residual| 4.03 P (incoherent; results/phase2/coherence.csv)",
        f"re-timed: weighted RMS {f.resids.rms_weighted().to_value('us') / 1e3:.3f} ms, "
        f"largest |residual| {np.abs(res).max() / P:.3f} P, chi2r {f.resids.chi2_reduced:.1f} (red noise not modelled)",
        f"glitch 3: dnu/nu = {f.model.GLF0_3.value / nu * 1e9:.2f}e-9  (Dunn HMM 225, ATNF 227.29, lit 237.7)",
        f"glitch 4: dnu/nu = {f.model.GLF0_4.value / nu * 1e9:.2f}e-9  (Dunn HMM 829, ATNF 838.7, lit 842.3)",
        "glitch 3 epoch scan (chi2 of the re-fit with GLEP_3 fixed):",
    ]
    k = int(np.searchsorted(mjd, 57468.5))
    lines.append(f"  bracketing TOAs: {mjd[k - 1]:.2f} | {mjd[k]:.2f}")
    for ep in (57461.0, 57468.46, 57476.0, 57485.0, 57490.0, 57499.4, 57510.0):
        g = fit(model, toas, glep3=ep)
        r = g.resids.time_resids.to_value("s")
        lines.append(f"  GLEP_3 = {ep:9.2f}: chi2 = {g.resids.chi2:.4g}, largest |residual| {np.abs(r).max() / P:.3f} P")

    OUT_PAR.parent.mkdir(parents=True, exist_ok=True)
    header = ("# J1740-3015 re-timed (psrglitch task 2.0b); TDB; red noise omitted from the fit; release noise values appended.\n"
              "# Use with the release .tim and its -pn pulse numbers (TRACK -2).\n")
    text = "\n".join(l for l in f.model.as_parfile().splitlines()
                     if not l.startswith(("# User", "# Host", "# OS", "# Python"))) + "\n"  # no local identity
    if "TRACK" not in text:
        text += "TRACK -2\n"
    # keep the release noise model with the solution (it is not refitted here); found missing in task 2.7
    rel = [l for l in PAR.read_text().splitlines()
           if l.split()[:1] and l.split()[0].upper() in ("TNREDAMP", "TNREDGAM", "TNREDC", "TNGLOBALEF", "TNGLOBALEQ")]
    text += "\n".join(rel) + "\n"
    OUT_PAR.write_text(header + text)

    # independent check: reload the written .par from scratch and refit as the pipeline does
    m2, t2, _ = load_pulsar(OUT_PAR, TIM)
    chk = fit_residuals(m2, t2)
    lines.append(f"reload check: written .par + release .tim -> RMS {chk.rms_us / 1e3:.3f} ms, "
                 f"largest |residual| {np.abs(chk.resid_s).max() / P:.3f} P")
    out = ROOT / "data/interim/residuals/retimed"
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "J1740-3015.npz", mjd=chk.mjd, resid_s=chk.resid_s, err_s=chk.err_s,
             pub_resid_s=chk.resid_s)
    (ROOT / "results/phase2/retime_j1740.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
