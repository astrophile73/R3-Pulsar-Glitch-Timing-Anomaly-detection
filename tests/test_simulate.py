"""Task 2.2: the fast simulator does what it claims."""

import csv
from pathlib import Path

import numpy as np
import pytest

from psrglitch.noise import NoiseModel
from psrglitch.simulate import SimSetup, draw_epochs, glitch_signal, project, simulate

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "interim" / "sim_cache"


def toy_setup(n=60, seed=0, period=0.5):
    rng = np.random.default_rng(seed)
    mjd = np.sort(rng.uniform(57000, 58000, n))
    err = rng.uniform(50e-6, 150e-6, n)
    t = (mjd - mjd[0]) * 86400.0
    M = np.column_stack([np.ones(n), t, t**2])          # phase, F0, F1
    Q, _ = np.linalg.qr(M / err[:, None])
    return SimSetup("TOY", mjd, mjd, t, err, period, Q,
                    NoiseModel(efac=1.0, log10_A=-12, gamma=4, n_harm=10), ("PH", "F0", "F1")), M


def test_projection_removes_fitted_terms_and_is_idempotent():
    s, M = toy_setup()
    for j in range(M.shape[1]):
        assert np.allclose(project(s, M[:, j]), 0, atol=1e-6 * np.abs(M[:, j]).max())
    r = np.random.default_rng(3).normal(size=s.n_toa)
    assert np.allclose(project(s, project(s, r)), project(s, r))


def test_glitch_signal_shape_and_sign():
    mjd = np.array([57000.0, 57100.0, 57200.0, 57300.0])
    g = glitch_signal(mjd, np.array([57150.0]), np.array([1e-9]))[0]
    assert np.all(g[:2] == 0)
    assert g[2] == pytest.approx(-1e-9 * 50 * 86400) and g[3] == pytest.approx(-1e-9 * 150 * 86400)


def test_epochs_inside_and_gap_index_consistent():
    s, _ = toy_setup()
    ep, gap = draw_epochs(s, 5000, np.random.default_rng(1))
    assert ep.min() >= s.bmjd[1] and ep.max() <= s.bmjd[-2]
    assert np.all((s.bmjd[gap] <= ep) & (ep <= s.bmjd[gap + 1]))


def test_epochs_from_third_toa_and_default_unchanged():
    s, _ = toy_setup()
    ep, gap = draw_epochs(s, 5000, np.random.default_rng(1), first=2)
    assert ep.min() >= s.bmjd[2] and gap.min() >= 2
    a = draw_epochs(s, 100, np.random.default_rng(7))
    b = draw_epochs(s, 100, np.random.default_rng(7), first=1)
    assert np.array_equal(a[0], b[0])                    # default is the first run's range


def test_deterministic_for_a_seed():
    s, _ = toy_setup()
    a = simulate(s, 1e-9, np.random.default_rng(42), n=50)
    b = simulate(s, 1e-9, np.random.default_rng(42), n=50)
    c = simulate(s, 1e-9, np.random.default_rng(43), n=50)
    assert np.array_equal(a["resid_s"], b["resid_s"]) and not np.array_equal(a["resid_s"], c["resid_s"])


def test_wrapping_only_matters_for_large_glitches():
    s, _ = toy_setup(period=0.1)
    small = [simulate(s, 1e-12, np.random.default_rng(5), n=20, wrap=w)["resid_s"] for w in (True, False)]
    large = [simulate(s, 1e-6, np.random.default_rng(5), n=20, wrap=w)["resid_s"] for w in (True, False)]
    assert np.allclose(*small)
    assert not np.allclose(*large)


@pytest.mark.skipif(not CACHE.exists(), reason="run scripts/build_sim_cache.py first")
def test_noise_level_agrees_with_posterior_predictive_check():
    """Independent code paths (QR projection here, lstsq in noise_ppc.py) give the same noise level."""
    ppc = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase2/noise_ppc.csv"))}
    for psr in ("J1731-4744", "J0134-2937", "J1257-1027"):
        if psr not in ppc or not (CACHE / f"{psr}.npz").exists():
            continue
        s = SimSetup.load(CACHE / f"{psr}.npz")
        r = simulate(s, 0.0, np.random.default_rng(7), n=2000, wrap=False)["resid_s"]
        w = 1 / s.err_s**2
        med = np.median(np.sqrt(np.sum(w * r**2, axis=1) / np.sum(w))) * 1e6
        assert med == pytest.approx(float(ppc[psr]["sim_median_us"]), rel=0.08)


def test_validity_flag_marks_scrambled_realisations():
    s, _ = toy_setup(period=0.005)
    small = simulate(s, 1e-12, np.random.default_rng(2), n=10)
    huge = simulate(s, 1e-5, np.random.default_rng(2), n=10)
    assert small["validated"].all() and (small["prewrap_over_P"] < 1).all()
    assert not huge["validated"].any()


@pytest.mark.skipif(not (ROOT / "results/phase2/sim_vs_pint.csv").exists(), reason="run validate_sim_pint.py")
def test_pint_agreement_holds_inside_validated_domain():
    from psrglitch.simulate import VALIDATED_PREWRAP_P
    rows = list(csv.DictReader(open(ROOT / "results/phase2/sim_vs_pint.csv")))
    inside = [r for r in rows if float(r["prewrap_max_over_P"]) <= VALIDATED_PREWRAP_P]
    assert len(inside) == 46 and all(r["pass"] == "True" for r in inside)
