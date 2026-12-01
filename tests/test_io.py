"""Tasks 1.2-1.3: loading and fitting reproduce published values. Needs the fetched data."""

from pathlib import Path

import numpy as np
import pytest

from psrglitch.io import fit_residuals, load_pulsar, published_rms, read_par_info

U = Path(__file__).resolve().parents[1] / "data" / "raw" / "utmost" / "pulsars"
needs_data = pytest.mark.skipif(not U.exists(), reason="run scripts/fetch_utmost.py first")


def files(psr):
    return U / psr / f"{psr}.par", U / psr / f"{psr}.tim"


@needs_data
@pytest.mark.parametrize("psr, tcb", [("J0030+0451", False), ("J0134-2937", True), ("J1731-4744", True)])
def test_published_model_reproduces_tres(psr, tcb):
    model, toas, info = load_pulsar(*files(psr))
    assert info.has_units_line is (not tcb)
    assert model.UNITS.value == "TDB"           # TCB files are converted, not misread
    rms, _ = published_rms(model, toas)
    assert rms == pytest.approx(info.tres_us, rel=1e-3)


@needs_data
def test_toas_sorted_and_complete():
    model, toas, info = load_pulsar(*files("J1731-4744"))
    mjd = toas.get_mjds().value
    assert np.all(np.diff(mjd) >= 0)
    assert toas.ntoas == info.ntoa_par


@needs_data
def test_postfit_not_worse_than_published():
    model, toas, info = load_pulsar(*files("J0134-2937"))
    fit = fit_residuals(model, toas)
    assert fit.rms_us <= info.tres_us * 1.001
    assert fit.chi2r == pytest.approx(info.chi2r_par, rel=0.02)


def test_read_par_info_parses_noise_and_glitches(tmp_path):
    par = tmp_path / "X.par"
    par.write_text("PSRJ J0000+0000\nF0 1.0 1\nGLEP_1 58000\nGLEP_2 58100\nTRES 12.5\n"
                   "TNRedAmp -12.1\nTNRedGam 4.0\nTNGLobalEQ -6.0\n")
    info = read_par_info(par)
    assert (info.name, info.n_glitches, info.tres_us) == ("J0000+0000", 2, 12.5)
    assert (info.red_amp, info.red_gam, info.equad_log10) == (-12.1, 4.0, -6.0)
    assert info.has_units_line is False
