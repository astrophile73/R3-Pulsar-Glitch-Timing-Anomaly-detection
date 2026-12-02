"""Task 2.4: each hard negative matches its definition."""

from pathlib import Path

import numpy as np
import pytest

from psrglitch.negatives import F_MHZ, K_DM, KINDS, nuisance_signal, simulate_negative
from psrglitch.noise import NoiseModel
from psrglitch.simulate import DAY, SimSetup, glitch_signal, project


def toy(n=80, seed=0):
    rng = np.random.default_rng(seed)
    mjd = np.sort(rng.uniform(57000, 58200, n))
    err = rng.uniform(80e-6, 200e-6, n)
    t = (mjd - mjd[0]) * DAY
    M = np.column_stack([np.ones(n), t, t**2])
    Q, _ = np.linalg.qr(M / err[:, None])
    return SimSetup("TOY", mjd, mjd, t, err, 0.5, Q, NoiseModel(efac=1.0, n_harm=10), ("PH", "F0", "F1"),
                    f0=2.0, f1=-2e-14)


S = toy()


def test_every_kind_runs_and_returns_finite_residuals():
    for kind in KINDS:
        out = simulate_negative(S, kind, np.random.default_rng(1), n=5)
        assert out["resid_s"].shape == (5, S.n_toa) and np.isfinite(out["resid_s"]).all()
    with pytest.raises(ValueError):
        nuisance_signal(S, "nonsense", np.random.default_rng(0), 1)


def test_anti_glitch_is_a_sign_flipped_glitch():
    x, p = nuisance_signal(S, "anti_glitch", np.random.default_rng(2), 50)
    assert (p["dfof"] < 0).all()
    assert np.allclose(x, glitch_signal(S.bmjd, p["epoch_mjd"], p["dfof"]))
    assert (x >= 0).all()                    # spin-down step: pulses arrive late


def test_outlier_moves_exactly_one_toa_by_k_sigma():
    x, p = nuisance_signal(S, "outlier", np.random.default_rng(3), 100)
    assert ((x != 0).sum(axis=1) == 1).all()
    i = p["toa_index"]
    assert np.allclose(x[np.arange(100), i] / S.err_s[i], p["k_sigma"])
    assert ((np.abs(p["k_sigma"]) >= 5) & (np.abs(p["k_sigma"]) <= 30)).all()
    assert ((i >= 1) & (i <= S.n_toa - 2)).all()


def test_jump_and_dm_step_are_steps_after_their_epoch():
    for kind in ("jump", "dm_step"):
        x, p = nuisance_signal(S, kind, np.random.default_rng(4), 50)
        for row, ep in zip(x, p["epoch_mjd"]):
            assert np.all(row[S.bmjd <= ep] == 0)
            assert np.unique(row[S.bmjd > ep]).size == 1
    x, p = nuisance_signal(S, "dm_step", np.random.default_rng(5), 20)
    after = x[np.arange(20), -1]
    assert np.allclose(after, K_DM * p["ddm"] / F_MHZ**2)


def test_switching_has_piecewise_constant_nudot_of_the_drawn_size():
    x, p = nuisance_signal(S, "switching", np.random.default_rng(6), 1)
    grid_t = np.arange(S.bmjd[0], S.bmjd[-1], 1.0)
    phi = -np.interp(grid_t, S.bmjd, x[0]) * S.f0          # turns, back from residual seconds
    nudot = np.diff(phi, 2) / DAY**2                       # Hz/s, between TOAs only approximately
    half = 0.5 * p["frac_ptp"][0] * abs(S.f1)
    # interpolation between TOAs blurs it, so test on the dominant levels only
    levels = np.quantile(nudot, [0.1, 0.9])
    assert levels[1] - levels[0] == pytest.approx(2 * half, rel=0.35)


def test_steep_red_hits_its_target_postfit_rms():
    x, p = nuisance_signal(S, "steep_red", np.random.default_rng(7), 30)
    rms = np.sqrt(np.mean(project(S, x) ** 2, axis=1))
    assert np.allclose(rms, p["postfit_rms_s"], rtol=1e-9)
    assert ((p["gamma"] >= 5) & (p["gamma"] <= 9)).all()


def test_efac_inflates_white_variance_as_drawn():
    x, p = nuisance_signal(S, "efac", np.random.default_rng(8), 20000)
    var_ratio = np.var(x, axis=0) / S.noise.white_sigma(S.err_s) ** 2
    expect = np.mean(p["efac_extra"] ** 2 - 1.0)
    assert np.median(var_ratio) == pytest.approx(expect, rel=0.05)


def test_deterministic_for_a_seed():
    a = simulate_negative(S, "jump", np.random.default_rng(9), 10)["resid_s"]
    b = simulate_negative(S, "jump", np.random.default_rng(9), 10)["resid_s"]
    assert np.array_equal(a, b)
