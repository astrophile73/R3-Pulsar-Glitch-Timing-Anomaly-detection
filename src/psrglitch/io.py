"""Load UTMOST timing data with PINT and compute post-fit residuals (Phase 1, tasks 1.2-1.3).

Rules this module enforces, each learnt the hard way (see docs/data_provenance.md):
- A .par file with no UNITS line is TCB (tempo2 default), but PINT assumes TDB. We add
  "UNITS TCB" explicitly so that PINT converts it (allow_tcb=True). Reading it as TDB scrambles
  the pulse phase: residuals near P/sqrt(12) instead of microseconds.
- TOAs are sorted by time before anything else.
- A non-repeatable parameter given twice with the same value (NE_SW in J1757-2421 and
  J0737-3039A) is kept once; different values raise an error rather than being guessed.
- Residuals are post-fit. A pre-fit residual mostly shows timing-model error, not the pulsar.
- The published TRES is the weighted RMS of the published model's residuals as they stand
  (no refit). published_rms() reproduces it and is the loading check for gate G1. Post-fit
  residuals (fit_residuals) are the analysis product and are usually smaller, because a plain
  refit lets F0/F1 absorb part of the red noise the published (whitened) fit left in.
"""

import io
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# Parameters that PINT ignores but we need: tempo2/TempoNest names, read from the .par text.
_TEXT_KEYS = ("UNITS", "TRES", "CHI2R", "NTOA", "BINARY", "TNREDAMP", "TNREDGAM", "TNREDC",
              "TNGLOBALEF", "TNGLOBALEQ", "START", "FINISH", "TRACK")


@dataclass
class ParInfo:
    """Facts read directly from the .par text (independent of how PINT interprets the file)."""
    name: str
    has_units_line: bool
    tres_us: float | None
    chi2r_par: float | None
    ntoa_par: int | None
    binary: str | None
    n_glitches: int
    red_amp: float | None       # TNRedAmp: log10 amplitude (TempoNest convention)
    red_gam: float | None       # TNRedGam: spectral index
    efac: float | None          # TNGlobalEF
    equad_log10: float | None   # TNGlobalEQ: log10(EQUAD / s)
    track: str | None = None    # TRACK: "-2" means use the .tim pulse numbers
    red_c: int | None = None    # TNRedC: number of red-noise Fourier frequencies
    extra: dict = field(default_factory=dict)


def read_par_info(par: str | Path) -> ParInfo:
    vals: dict[str, str] = {}
    glep: set[str] = set()
    name = Path(par).stem
    for line in Path(par).read_text().splitlines():
        tok = line.split()
        if not tok:
            continue
        key = tok[0].upper()
        if key in ("PSRJ", "PSR"):
            name = tok[1]
        if re.fullmatch(r"GLEP_\d+", key):
            glep.add(key)
        if key in _TEXT_KEYS and len(tok) > 1:
            vals[key] = tok[1]

    def num(k, cast=float):
        try:
            return cast(vals[k])
        except (KeyError, ValueError):
            return None

    return ParInfo(
        name=name, has_units_line="UNITS" in vals, tres_us=num("TRES"), chi2r_par=num("CHI2R"),
        ntoa_par=num("NTOA", int), binary=vals.get("BINARY"), n_glitches=len(glep),
        red_amp=num("TNREDAMP"), red_gam=num("TNREDGAM"), efac=num("TNGLOBALEF"),
        equad_log10=num("TNGLOBALEQ"), track=vals.get("TRACK"), red_c=num("TNREDC", int),
    )


def _drop_repeated(text: str, keys: tuple[str, ...]) -> str:
    seen: dict[str, str] = {}
    out = []
    for line in text.splitlines():
        tok = line.split()
        if tok and tok[0].upper() in keys:
            k = tok[0].upper()
            if k in seen:
                if float(seen[k]) != float(tok[1]):
                    raise ValueError(f"{k} given twice with different values: {seen[k]} vs {tok[1]}")
                continue
            seen[k] = tok[1]
        out.append(line)
    return "\n".join(out) + "\n"


def load_pulsar(par: str | Path, tim: str | Path, quiet: bool = True):
    """Return (model, toas, info): PINT model in TDB, TOAs sorted by time, and ParInfo."""
    from pint.models import get_model
    from pint.toa import get_TOAs

    if quiet:
        import pint.logging
        pint.logging.setup(level="ERROR")  # PINT logs through loguru, not warnings
    info = read_par_info(par)
    with warnings.catch_warnings():
        if quiet:
            warnings.simplefilter("ignore")
        text = _drop_repeated(Path(par).read_text(), ("NE_SW",))
        if not info.has_units_line:
            text += "\nUNITS TCB\n"  # tempo2's default, made explicit for PINT
        model = get_model(io.StringIO(text), allow_tcb=True)  # converts TCB -> TDB
        toas = get_TOAs(str(tim), model=model)
    order = np.argsort(toas.get_mjds().value, kind="stable")
    if np.any(np.diff(order) != 1):
        toas = toas[order]
    # Pulse numbers, following tempo2's rule: the release's own -pn flags are used only when the
    # .par says TRACK -2 (J1133-6250 has -pn flags without TRACK -2, and they do not fit its
    # model). Otherwise they are computed from the full published model, glitch terms included.
    # Either way, fits keep phase connection across glitches and gaps.
    pn = toas.table["pulse_number"] if "pulse_number" in toas.table.colnames else None
    use_release = info.track == "-2"
    if use_release and pn is not None and np.all(np.isfinite(np.asarray(pn, dtype=float))):
        info.extra["pulse_numbers"] = "release"
    else:
        if pn is not None:
            info.extra["pulse_numbers_partial"] = int(np.isfinite(np.asarray(pn, dtype=float)).sum())
        toas.compute_pulse_numbers(model)
        info.extra["pulse_numbers"] = "model"
    return model, toas, info


def published_rms(model, toas) -> tuple[float, float]:
    """Weighted RMS (us) and reduced chi2 of the published model's residuals, with no refit."""
    from pint.residuals import Residuals

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = Residuals(toas, model, track_mode="use_pulse_numbers")
        return float(r.rms_weighted().to_value("us")), float(r.chi2_reduced)


@dataclass
class FitResult:
    mjd: np.ndarray        # TOA epochs (days), sorted
    resid_s: np.ndarray    # post-fit residuals (s)
    err_s: np.ndarray      # TOA uncertainties used in the fit (s)
    rms_us: float          # weighted RMS of post-fit residuals (us), comparable with TRES
    chi2r: float           # reduced chi-squared of the fit
    nfree: int             # number of fitted parameters
    converged: bool        # False usually means no step improved chi2 (already at the minimum)


def fit_residuals(model, toas, drop_red_noise: bool = True, maxiter: int = 10) -> FitResult:
    """Weighted least-squares fit of the free parameters; return post-fit residuals.

    drop_red_noise=True reproduces how TRES was computed (plain fit, no whitening).
    """
    import copy

    from pint.fitter import DownhillWLSFitter

    m = copy.deepcopy(model)
    if drop_red_noise and "PLRedNoise" in m.components:
        m.remove_component("PLRedNoise")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = DownhillWLSFitter(toas, m, track_mode="use_pulse_numbers")
        converged = bool(f.fit_toas(maxiter=maxiter))
    r = f.resids
    return FitResult(
        mjd=toas.get_mjds().value.astype(float),
        resid_s=r.time_resids.to_value("s"),
        err_s=m.scaled_toa_uncertainty(toas).to_value("s"),
        rms_us=float(r.rms_weighted().to_value("us")),
        chi2r=float(r.chi2_reduced),
        nfree=len(m.free_params),
        converged=converged,
    )
