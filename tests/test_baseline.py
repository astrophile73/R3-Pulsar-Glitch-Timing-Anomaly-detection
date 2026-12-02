"""Task 2.5: the baseline is correctly normalised, finds glitches where they are, and rejects jumps."""

import numpy as np
import pytest

from psrglitch.baseline import StepTest
from psrglitch.noise import NoiseModel
from psrglitch.simulate import DAY, SimSetup, fit_wrap_fit, glitch_signal, simulate


def toy(n=70, seed=0, red=True):
    rng = np.random.default_rng(seed)
    mjd = np.sort(rng.uniform(57000, 58200, n))
    err = rng.uniform(80e-6, 200e-6, n)
    t = (mjd - mjd[0]) * DAY
    M = np.column_stack([np.ones(n), t, t**2])
    Q, _ = np.linalg.qr(M / err[:, None])
    nm = NoiseModel(efac=1.0, log10_A=-11.5 if red else None, gamma=4.0 if red else None, n_harm=10)
    return SimSetup("TOY", mjd, mjd, t * 1.0, err, 0.5, Q, nm, ("PH", "F0", "F1"), f0=2.0, f1=-1e-14)


@pytest.mark.parametrize("red", [False, True])
def test_gls_covariance_is_right_free_scores_standard_normal(red):
    s = toy(red=red)
    z = StepTest(s).scores_free(simulate(s, 0.0, np.random.default_rng(1), n=4000, wrap=False)["resid_s"])
    assert abs(z.mean()) < 0.03 and z.std() == pytest.approx(1.0, abs=0.03)


def test_noise_free_glitch_is_exact_at_its_gap_and_wins():
    s = toy(red=False)
    T = StepTest(s)
    k = 25
    ep = np.array([s.bmjd[k] + 0.3 * (s.bmjd[k + 1] - s.bmjd[k])])        # off-centre inside the gap
    d = T.detect(glitch_signal(s.bmjd, ep, np.array([1e-9])))
    assert d["gap"][0] == k and d["glitch_wins"][0]
    assert d["dfof"][0] == pytest.approx(1e-9, rel=1e-6)                  # size recovered exactly


def test_clear_glitches_detected_at_injected_gap_and_localised():
    s = toy()
    T = StepTest(s)
    rng = np.random.default_rng(2)
    k = rng.integers(0, len(T.gaps), 500)
    gap = T.gaps[k]
    ep = rng.uniform(s.bmjd[gap], s.bmjd[gap + 1])
    size = 15.0 * T.sigma_beta_free[k]
    r = fit_wrap_fit(s, glitch_signal(s.bmjd, ep, size) + s.noise.simulate(s.t_s, s.err_s, rng, n=500), wrap=False)
    d = T.detect(r)
    assert np.mean(T.z_at_gap(d["scores"], gap) > 8) > 0.97
    assert np.mean(np.abs(d["gap"] - gap) <= 1) > 0.9 and np.mean(d["glitch_wins"]) > 0.97


def test_jump_is_vetoed():
    s = toy(red=False)
    T = StepTest(s)
    k = 30
    jump = 2e-3 * (s.bmjd > 0.5 * (s.bmjd[k] + s.bmjd[k + 1]))           # a large, noise-free JUMP
    d = T.detect(jump)
    assert not d["glitch_wins"][0]


def test_anti_glitch_gives_negative_z():
    s = toy(red=False)
    T = StepTest(s)
    ep = np.array([0.5 * (s.bmjd[25] + s.bmjd[26])])
    d = T.detect(glitch_signal(s.bmjd, ep, np.array([-1e-9])))
    assert d["z"][0] < -10 and d["gap"][0] == 25 and d["dfof"][0] == pytest.approx(-1e-9, rel=1e-6)


def test_gap_of_a_modelled_glitch_is_excluded_not_nan():
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "data/interim/sim_cache/J1731-4744.npz"
    if not p.exists():
        pytest.skip("no cache")
    T = StepTest(SimSetup.load(p))
    assert len(T.excluded_gaps) >= 1 and np.isfinite(T.sigma_beta_free).all()
