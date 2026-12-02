"""Hard negatives: noise-only realisations containing effects that imitate a glitch (task 2.4).

Each kind adds a pre-fit residual term (seconds) to a draw from the pulsar's published noise
model; the sum then goes through the same published-fit -> nearest-pulse -> refit path as the
glitch simulations (psrglitch.simulate.fit_wrap_fit), so negatives and positives differ only
in the injected term. Ranges (fixed 2026-12-02, before any detector exists):

  steep_red   power-law red noise with gamma ~ U(5, 9) replacing the published red noise;
              amplitude set so its post-fit RMS / median sigma_TOA ~ logU(0.3, 10)
  switching   two-state nu-dot (random telegraph): |d nudot / nudot| peak-to-peak ~ logU(0.003, 0.13)
              (Lyne et al. 2010: 0.3-13 %), mean dwell time ~ logU(50, 500) d
  anti_glitch an F0 step with dnu < 0; |dnu/nu| ~ logU(1e-12, 1e-5) (same range as glitches)
  outlier     one TOA (not the first or last) displaced by +/- k sigma_i, k ~ U(5, 30)
  jump        constant offset after an epoch: +/- k * median sigma, k ~ logU(1, 50)
  dm_step     DM change after an epoch: |dDM| ~ logU(0.01, 1) pc/cm^3; delay
              K dDM / f^2, K = 4.148808e3 s MHz^2 cm^3/pc, f = 835 MHz (UTMOST, single band,
              so a DM step has the same signature as a JUMP)
  efac        white errors underestimated: extra white noise so that EFAC' ~ U(1, 3)

All epochs are uniform between the 2nd and second-to-last TOA, as for glitches.
"""

import numpy as np

from psrglitch.simulate import DAY, SimSetup, draw_epochs, fit_wrap_fit, glitch_signal, project

KINDS = ("steep_red", "switching", "anti_glitch", "outlier", "jump", "dm_step", "efac")
K_DM = 4.148808e3          # s MHz^2 cm^3 / pc
F_MHZ = 835.0


def _logu(rng, lo, hi, n):
    return 10 ** rng.uniform(np.log10(lo), np.log10(hi), n)


def _steep_red(s: SimSetup, rng, n):
    from psrglitch.noise import NoiseModel
    gamma = rng.uniform(5.0, 9.0, n)
    target = _logu(rng, 0.3, 10.0, n) * np.median(s.err_s)
    out = np.empty((n, s.n_toa))
    for i in range(n):                       # unit-amplitude draw, then scale to the target post-fit RMS
        nm = NoiseModel(efac=1.0, log10_A=-12.0, gamma=gamma[i], n_harm=s.noise.n_harm)
        F, phi = nm.red_basis(s.t_s)
        x = (rng.standard_normal(len(phi)) * np.sqrt(phi)) @ F.T
        post = project(s, x)
        out[i] = x * target[i] / np.sqrt(np.mean(post**2))
    return out, {"gamma": gamma, "postfit_rms_s": target}


def _switching(s: SimSetup, rng, n):
    frac = _logu(rng, 0.003, 0.13, n)        # peak-to-peak |d nudot / nudot|
    dwell = _logu(rng, 50.0, 500.0, n)       # mean dwell time (d)
    grid = np.arange(s.bmjd[0] - 1, s.bmjd[-1] + 2, 1.0)
    out = np.empty((n, s.n_toa))
    for i in range(n):
        t, state, switches = grid[0], rng.choice([-1.0, 1.0]), []
        while t < grid[-1]:
            t += rng.exponential(dwell[i])
            switches.append(t)
        st = state * (-1.0) ** np.searchsorted(np.array(switches), grid)   # +/-1 per day
        dnudot = 0.5 * frac[i] * abs(s.f1) * st                             # Hz/s
        dnu = np.cumsum(dnudot) * DAY                                       # Hz
        dphi = np.cumsum(dnu) * DAY                                         # turns
        out[i] = -np.interp(s.bmjd, grid, dphi) / s.f0                      # residual (s)
    return out, {"frac_ptp": frac, "mean_dwell_d": dwell}


def _anti_glitch(s, rng, n):
    size = _logu(rng, 1e-12, 1e-5, n)
    ep, gap = draw_epochs(s, n, rng)
    return glitch_signal(s.bmjd, ep, -size), {"dfof": -size, "epoch_mjd": ep, "gap_index": gap}


def _outlier(s, rng, n):
    idx = rng.integers(1, s.n_toa - 1, n)
    k = rng.uniform(5.0, 30.0, n) * rng.choice([-1.0, 1.0], n)
    out = np.zeros((n, s.n_toa))
    out[np.arange(n), idx] = k * s.err_s[idx]
    return out, {"toa_index": idx, "k_sigma": k}


def _step(s, rng, n, amp):
    ep, gap = draw_epochs(s, n, rng)
    return amp[:, None] * (s.bmjd[None, :] > ep[:, None]), ep, gap


def _jump(s, rng, n):
    amp = _logu(rng, 1.0, 50.0, n) * np.median(s.err_s) * rng.choice([-1.0, 1.0], n)
    x, ep, gap = _step(s, rng, n, amp)
    return x, {"offset_s": amp, "epoch_mjd": ep, "gap_index": gap}


def _dm_step(s, rng, n):
    ddm = _logu(rng, 0.01, 1.0, n) * rng.choice([-1.0, 1.0], n)
    x, ep, gap = _step(s, rng, n, K_DM * ddm / F_MHZ**2)
    return x, {"ddm": ddm, "epoch_mjd": ep, "gap_index": gap}


def _efac(s, rng, n):
    efac = rng.uniform(1.0, 3.0, n)
    extra = np.sqrt(efac**2 - 1.0)[:, None] * s.noise.white_sigma(s.err_s)[None, :]
    return rng.standard_normal((n, s.n_toa)) * extra, {"efac_extra": efac}


_MAKERS = {"steep_red": _steep_red, "switching": _switching, "anti_glitch": _anti_glitch,
           "outlier": _outlier, "jump": _jump, "dm_step": _dm_step, "efac": _efac}


def nuisance_signal(setup: SimSetup, kind: str, rng: np.random.Generator, n: int):
    """Pre-fit nuisance term (n x N, seconds) and its drawn parameters."""
    if kind not in _MAKERS:
        raise ValueError(f"unknown kind {kind!r}; choose from {KINDS}")
    return _MAKERS[kind](setup, rng, n)


def simulate_negative(setup: SimSetup, kind: str, rng: np.random.Generator, n: int, wrap: bool = True) -> dict:
    """Noise-only realisations (n x N post-fit residuals) containing one nuisance of `kind`.

    For steep_red the published red noise is replaced (white noise kept); for the others the
    full published noise model is drawn, as in psrglitch.simulate.simulate.
    """
    from dataclasses import replace

    x, params = nuisance_signal(setup, kind, rng, n)
    nm = setup.noise if kind != "steep_red" else replace(setup.noise, log10_A=None, gamma=None)
    noise = nm.simulate(setup.t_s, setup.err_s, rng, n=n)
    resid, prewrap = fit_wrap_fit(setup, noise + x, wrap, return_prewrap=True)
    return {"resid_s": resid, "kind": kind, "params": params, "prewrap_over_P": prewrap}
