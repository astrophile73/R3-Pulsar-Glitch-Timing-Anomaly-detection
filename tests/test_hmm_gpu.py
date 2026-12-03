"""Checks of the batched HMM kernels in scripts/hmm/hmm_gpu.py against direct loop transcriptions
of the MATLAB reference (colmaxf2d_r.m, shift_q.m, logsumexp.m). Runs on the CPU."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("hmm_gpu", ROOT / "scripts/hmm/hmm_gpu.py")
hg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hg)


def mode_l_loop(alpha, Q, mu):
    """colmaxf2d_r.m mode L, transcribed with explicit loops (0-based)."""
    K, N = alpha.shape
    M = Q.shape[1]
    Kk = (Q.shape[0] - 1) // 4
    h = (M - 1) // 2
    y0 = np.hstack([np.full((K, h), -np.inf), alpha, np.full((K, h), -np.inf)])
    out = np.full((K, N), -np.inf)
    for k in range(K):
        Qn = Q[2 * Kk + np.arange(K) - k, :]
        for c in range(N):
            t = mu[k] + c
            if 0 <= t < N:
                out[k, t] = hg.mlogsumexp((y0[:, c:c + M] + Qn).ravel(order="F"))
    return out


def mode_g_loop(alpha, R):
    K, N = alpha.shape
    out = np.empty((K, N))
    for o in range(N):
        out[:, o] = hg.mlogsumexp((alpha + R[:, (np.arange(N) + N - 1 - o)]).ravel(order="F"))
    return out


def test_mround_is_half_away_from_zero():
    assert list(hg.mround(np.array([0.5, 1.5, 2.5, -0.5, -2.5, 2.4]))) == [1, 2, 3, -1, -3, 2]


@pytest.mark.parametrize("M", [1, 3, 7])
def test_normal_step_matches_loop(M):
    rng = np.random.default_rng(1)
    K, N, Kk = 5, 23, 2
    Q = rng.normal(size=(4 * Kk + 1, M))
    alpha = rng.normal(size=(K, N)) * 5
    alpha[1, 3:6] = -np.inf
    mu = rng.integers(-4, 5, size=K)
    QN = np.stack([Q[2 * Kk + np.arange(K) - k, :] for k in range(K)])[None]
    got = hg.normal_step(torch.from_numpy(alpha)[None], torch.zeros(1, dtype=torch.long),
                         torch.from_numpy(QN), torch.from_numpy(mu)[None], M)[0].numpy()
    np.testing.assert_allclose(got, mode_l_loop(alpha, Q, mu), rtol=1e-12, atol=1e-12)


def test_glitch_step_matches_loop():
    rng = np.random.default_rng(2)
    K, N = 5, 17
    alpha = rng.normal(size=(K, N)) * 3
    R = rng.normal(size=(K, 2 * N))
    got = hg.glitch_step(torch.from_numpy(alpha), torch.from_numpy(R)).numpy()
    np.testing.assert_allclose(got, mode_g_loop(alpha, R), rtol=1e-12, atol=1e-12)


def test_kernel_is_normalised_and_centred():
    x = np.arange(-50, 51) * 4e-10
    y = 2e-15 * np.arange(-10, 11)
    q, mu, m = hg.fokker_plank_f(3e-18, 8e5, x, y, 4e-10)
    assert m % 2 == 1 and q.shape == (21, m)
    assert abs(hg.mlogsumexp(q.ravel()) ) < 1e-12
    assert np.argmax(q[10]) == (m - 1) // 2
    assert len(mu) == 11 and mu[5] == 0
