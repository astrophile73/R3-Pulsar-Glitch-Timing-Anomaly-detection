"""Classical baseline: GLS test for a phase-continuous F0 step, with a global jump veto (task 2.5).

Noise: C = white (EFAC/EQUAD) + power-law red noise from the published model (psrglitch.noise).
The timing-model span is removed by a GLS projection, so pre- or post-fit residuals both work.

Per tested gap k (between TOAs k and k+1; gaps 1 .. N-3, matching the injected epochs):
- glitch model: r = beta (g_k - tau s_k) + noise, where g_k = -(t_b - t_k)_+ is a unit
  frequency step from the gap mid-point t_k, s_k = H(t_b - t_k), and tau = t_k - t_g is the
  offset of the true epoch inside the gap, so |tau| <= L_k / 2. This encodes phase continuity:
  a real glitch has no phase jump at its epoch. tau is fitted within its bounds.
  -> z_k = signed significance of beta (z > 0 spin-up, z < 0 anti-glitch), chi2g_k.
- jump model: r = eta s_k + noise (a JUMP or DM step) -> chi2j_k.
Event-level decision (global model comparison): a realisation is glitch-like only if
max_k chi2g_k >= max_k chi2j_k; otherwise the best explanation is a jump and it is vetoed.

Why this form (tested 2026-12-02, docs/phase2_baseline.md): a free phase-jump term throws
away phase continuity and localises poorly; a phase-continuous test without the veto fires on
almost every large JUMP (a neighbouring gap's template fits the post-fit sawtooth); the
global comparison keeps the power and rejects jumps (false alarms 0.0-0.1 % for 5-50 sigma jumps).
Gaps where a new glitch is unidentifiable are excluded: at the gap of a glitch the timing
model already fits (GLPH/GLF0/GLF1 free), the templates lie in the fitted span (det ~ 0).
Detection follows Dunn et al. 2022: the statistic AT the injected gap exceeds the threshold
(set per pulsar from noise-only simulations in task 2.6), and the glitch model wins globally.
"""

import numpy as np

from psrglitch.simulate import DAY, SimSetup, glitch_signal


class StepTest:
    def __init__(self, setup: SimSetup):
        self.setup = s = setup
        N = s.n_toa
        C = s.noise.red_covariance(s.t_s) + np.diag(s.noise.white_sigma(s.err_s) ** 2)
        Linv = np.linalg.solve(np.linalg.cholesky(C), np.eye(N))     # whitening
        Qm, _ = np.linalg.qr(Linv @ (s.err_s[:, None] * s.Q))         # whitened timing-model span
        self._W = Linv - Qm @ (Qm.T @ Linv)                           # whiten, remove fitted span
        self.gaps = np.arange(1, N - 2)
        self.gap_mid_mjd = tk = 0.5 * (s.bmjd[self.gaps] + s.bmjd[self.gaps + 1])
        self.half_gap_s = 0.5 * (s.bmjd[self.gaps + 1] - s.bmjd[self.gaps]) * DAY
        G = glitch_signal(s.bmjd, tk, np.ones(len(tk))).T              # N x K unit frequency steps
        S = (s.bmjd[:, None] > tk[None, :]).astype(float)              # N x K phase jumps
        self._Gw, self._Sw = self._W @ G, self._W @ S
        a = np.einsum("ij,ij->j", self._Gw, self._Gw)
        b = np.einsum("ij,ij->j", self._Gw, self._Sw)
        c = np.einsum("ij,ij->j", self._Sw, self._Sw)
        det = a * c - b * b
        ok = (det > 1e-10 * a * c) & (c > 0)                           # identifiable gaps only
        if not ok.all():                                               # drop degenerate gaps entirely
            self.excluded_gaps = self.gaps[~ok]
            self.gaps, self.gap_mid_mjd, self.half_gap_s = self.gaps[ok], tk[ok], self.half_gap_s[ok]
            self._Gw, self._Sw = self._Gw[:, ok], self._Sw[:, ok]
            a, b, c, det = a[ok], b[ok], c[ok], det[ok]
        else:
            self.excluded_gaps = self.gaps[:0]
        self._abc = (a, b, c, det)
        self.sigma_beta_free = np.sqrt(c / det)                        # error on dnu/nu with a free jump

    def _uv(self, r):
        rw = np.atleast_2d(r) @ self._W.T
        return rw @ self._Gw, rw @ self._Sw

    def scores_free(self, r):
        """Frequency-step z with a free (unconstrained) jump term; N(0,1) under a correct noise model."""
        u, v = self._uv(r)
        a, b, c, det = self._abc
        return ((c * u - b * v) / det) / self.sigma_beta_free

    def scores(self, r) -> dict:
        """Per gap: phase-continuous glitch z, its chi2, the fitted dnu/nu, and the jump chi2. (n, K) arrays."""
        u, v = self._uv(r)
        a, b, c, det = self._abc
        beta_j, eta_j = (c * u - b * v) / det, (a * v - b * u) / det
        with np.errstate(divide="ignore", invalid="ignore"):
            tau = np.where(beta_j != 0, -eta_j / beta_j, 0.0)
        tau = np.clip(tau, -self.half_gap_s, self.half_gap_s)
        num, den = u - tau * v, a - 2 * tau * b + tau * tau * c
        return {"z": num / np.sqrt(den), "chi2g": num * num / den, "dfof": num / den, "chi2j": v * v / c}

    def detect(self, r) -> dict:
        """Event level: best glitch gap and its signed z; whether the glitch model beats a jump."""
        sc = self.scores(r)
        k = sc["chi2g"].argmax(axis=1)
        i = np.arange(len(k))
        wins = sc["chi2g"][i, k] >= sc["chi2j"].max(axis=1)
        return {"gap": self.gaps[k], "z": sc["z"][i, k], "dfof": sc["dfof"][i, k], "glitch_wins": wins,
                "scores": sc}

    def z_at_gap(self, sc: dict, gap: np.ndarray) -> np.ndarray:
        """Glitch z at a given gap index per realisation (for scoring at the injected gap)."""
        col = np.searchsorted(self.gaps, gap)
        ok = (col < len(self.gaps)) & (self.gaps[np.minimum(col, len(self.gaps) - 1)] == gap)
        z = sc["z"][np.arange(len(col)), np.minimum(col, len(self.gaps) - 1)]
        return np.where(ok, z, np.nan)
