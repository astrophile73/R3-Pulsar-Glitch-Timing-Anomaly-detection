"""Task 2.1: the noise model matches PINT and its own analytic covariance."""

from pathlib import Path

import numpy as np
import pytest

from psrglitch.noise import NoiseModel, convert_amplitude, powerlaw_psd

U = Path(__file__).resolve().parents[1] / "data" / "raw" / "utmost" / "pulsars"
needs_data = pytest.mark.skipif(not U.exists(), reason="run scripts/fetch_utmost.py first")


def test_convert_amplitude_round_trip_and_pint_constant():
    fac = (86400.0 * 365.24 * 1e6) / (2.0 * np.pi * np.sqrt(3.0))
    assert convert_amplitude(-12.0, "rnamp") == pytest.approx(1e-12 * fac)
    assert convert_amplitude(convert_amplitude(-9.49, "rnamp"), "log10a") == pytest.approx(-9.49)
    with pytest.raises(ValueError):
        convert_amplitude(1.0, "nonsense")


def test_powerlaw_matches_pint_formula():
    from pint.models.noise_model import powerlaw
    f = np.array([1e-9, 3e-9, 1e-8])
    assert np.allclose(powerlaw_psd(f, -12.3, 4.4), powerlaw(f, 10**-12.3, 4.4), rtol=1e-12)


@needs_data
def test_red_covariance_matches_pint_on_real_pulsar():
    """Same .par, same TOAs: our covariance equals PINT's PLRedNoise covariance."""
    from psrglitch.io import load_pulsar
    psr = "J1731-4744"   # TNRedAmp -9.49, TNRedGam 4.93, TNRedC 10
    model, toas, info = load_pulsar(U / psr / f"{psr}.par", U / psr / f"{psr}.tim")
    pint_cov = model.components["PLRedNoise"].pl_rn_cov_matrix(toas)
    t = toas.get_tdb_seconds(dtype=np.float64)   # PINT's time variable
    ours = NoiseModel.from_par_info(info).red_covariance(t)
    assert info.red_c == 10
    assert np.allclose(ours, pint_cov, rtol=1e-9, atol=1e-6 * np.abs(pint_cov).max())


def test_simulated_covariance_converges_to_analytic():
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 3 * 3.15e7, 12))
    err = np.full(12, 1e-4)
    nm = NoiseModel(efac=1.1, log10_equad=-4.5, log10_A=-11.0, gamma=4.0, n_harm=8)
    x = nm.simulate(t, err, rng, n=40000)
    expect = nm.red_covariance(t) + np.diag(nm.white_sigma(err) ** 2)
    assert np.allclose(np.cov(x.T), expect, rtol=0.05, atol=0.05 * np.abs(expect).max())


def test_white_only_model():
    nm = NoiseModel(efac=2.0)
    assert not nm.has_red
    assert np.allclose(nm.white_sigma(np.array([1.0, 3.0])), [2.0, 6.0])


def test_equad_conventions_differ_as_expected():
    tn = NoiseModel(efac=2.0, log10_equad=np.log10(3.0))
    pi = NoiseModel(efac=2.0, log10_equad=np.log10(3.0), equad_convention="pint")
    assert tn.white_sigma(np.array([4.0]))[0] == pytest.approx(np.sqrt(64 + 9))
    assert pi.white_sigma(np.array([4.0]))[0] == pytest.approx(2.0 * 5.0)
