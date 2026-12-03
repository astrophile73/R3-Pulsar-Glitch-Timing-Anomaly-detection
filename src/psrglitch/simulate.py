"""Fast glitch simulator at each pulsar's real TOA epochs (Phase 2, task 2.2).

One realisation reproduces what the real data contain when a glitch is present but not in
the timing model:
1. noise + glitch: a draw from the published noise model (psrglitch.noise) plus an F0 step at
   epoch t_g, uniform between the 2nd and second-to-last TOA (Dunn et al. 2022, App. B).
   Residual = -(dnu/nu)(t_b - t_g) for t_b > t_g, in barycentric time t_b, as PINT's Glitch
   component (sign and time base checked against PINT, 2026-12-02);
2. the published fit: the release solution was fitted to data that already contain any unknown
   glitch, so both are passed through the timing fit together (the fit absorbs part of the ramp);
3. pulse numbering: what remains is assigned to the nearest pulse (|r| <= P/2). Wrapping
   happens only where even the best fit cannot hold the residual within half a period; then
   phase coherence is genuinely lost, as in real data;
4. refit: the pulsar's own linearised weighted fit again (PINT design matrix, raw-error
   weights), the projection used for the real data.
Task 2.3 found that wrapping the raw ramp before any fit (the first version) disagrees with
PINT whenever the glitch precedes the phase reference epoch; the order above does not.

Everything is linear algebra on a per-pulsar cache (scripts/build_sim_cache.py), so 10^5
realisations take seconds. Randomness comes only from the Generator passed in.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from psrglitch.noise import NoiseModel

DAY = 86400.0


@dataclass
class SimSetup:
    psr: str
    mjd: np.ndarray          # TOA epochs (days, topocentric UTC), sorted
    bmjd: np.ndarray         # barycentric (TDB) arrival times (days), the glitch time base
    t_s: np.ndarray          # TDB seconds (PINT's time variable for the noise basis)
    err_s: np.ndarray        # raw TOA uncertainties (s), the fit weights
    period_s: float
    Q: np.ndarray            # orthonormal basis of the whitened design matrix (N x p)
    noise: NoiseModel
    params: tuple            # fitted parameter names, for the record
    f0: float = float("nan")  # spin frequency (Hz)
    f1: float = float("nan")  # spin-down rate (Hz/s), for nu-dot switching

    @property
    def n_toa(self) -> int:
        return len(self.mjd)

    def save(self, path: Path) -> None:
        n = self.noise
        np.savez(path, psr=self.psr, mjd=self.mjd, bmjd=self.bmjd, t_s=self.t_s, err_s=self.err_s,
                 period_s=self.period_s, Q=self.Q, params=np.array(self.params), f0=self.f0, f1=self.f1,
                 noise=np.array([n.efac, np.nan if n.log10_equad is None else n.log10_equad,
                                 np.nan if n.log10_A is None else n.log10_A,
                                 np.nan if n.gamma is None else n.gamma, n.n_harm]))

    @classmethod
    def load(cls, path: Path) -> "SimSetup":
        d = np.load(path)
        efac, leq, la, g, nh = d["noise"]
        val = lambda x: None if np.isnan(x) else float(x)
        return cls(str(d["psr"]), d["mjd"], d["bmjd"], d["t_s"], d["err_s"], float(d["period_s"]), d["Q"],
                   NoiseModel(float(efac), val(leq), val(la), val(g), int(nh)), tuple(d["params"]),
                   float(d["f0"]) if "f0" in d else float("nan"), float(d["f1"]) if "f1" in d else float("nan"))


def project(setup: SimSetup, r: np.ndarray) -> np.ndarray:
    """Post-fit residuals: remove the weighted least-squares fit of the design matrix. r: (..., N)."""
    sw = 1.0 / setup.err_s
    rw = np.atleast_2d(r) * sw
    rw = rw - (rw @ setup.Q) @ setup.Q.T
    out = rw / sw
    return out if np.ndim(r) > 1 else out[0]


def glitch_signal(mjd: np.ndarray, epoch_mjd: np.ndarray, dfof: np.ndarray) -> np.ndarray:
    """Timing residual (s) of an F0 step: -(dnu/nu)(t - t_g) after t_g. Shapes (n,) -> (n, N)."""
    dt = (mjd[None, :] - np.asarray(epoch_mjd)[:, None]) * DAY
    return -np.asarray(dfof)[:, None] * np.clip(dt, 0.0, None)


def draw_epochs(setup: SimSetup, n: int, rng: np.random.Generator,
                first: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """Epochs (barycentric MJD) uniform between TOA `first` (0-based; default the 2nd TOA) and the
    second-to-last TOA, and the index of the TOA gap that contains each (gap k lies between TOA k
    and TOA k+1). first=2 is the range in Dunn et al.'s public upper-limit code (task 2.7b)."""
    ep = rng.uniform(setup.bmjd[first], setup.bmjd[-2], n)
    return ep, np.searchsorted(setup.bmjd, ep) - 1


def simulate(setup: SimSetup, dfof, rng: np.random.Generator, n: int | None = None,
             wrap: bool = True) -> dict:
    """Simulated post-fit residuals (n x N, seconds).

    dfof: scalar or array of fractional glitch sizes; 0 gives noise only.
    """
    dfof = np.atleast_1d(np.asarray(dfof, float))
    n = len(dfof) if n is None else n
    dfof = np.broadcast_to(dfof, (n,))
    epochs, gaps = draw_epochs(setup, n, rng)
    noise = setup.noise.simulate(setup.t_s, setup.err_s, rng, n=n)
    resid, prewrap = fit_wrap_fit(setup, noise + glitch_signal(setup.bmjd, epochs, dfof), wrap,
                                  return_prewrap=True)
    return {"resid_s": resid, "epoch_mjd": epochs, "gap_index": gaps, "dfof": np.array(dfof),
            "prewrap_over_P": prewrap, "validated": prewrap <= VALIDATED_PREWRAP_P}


# Task 2.3: agreement with PINT verified up to a pre-wrap residual of 7.2 pulse periods (46/46
# cases); the two cases at 14 and 22 periods (a 1e-7 glitch in a 4.9 ms pulsar) failed, because
# nearest-pulse rounding is chaotic there. Realisations beyond this are flagged, not trusted
# individually.
VALIDATED_PREWRAP_P = 7.2


def fit_wrap_fit(setup: SimSetup, r: np.ndarray, wrap: bool = True, return_prewrap: bool = False):
    """Published fit, nearest-pulse numbering of what remains, refit (steps 2-4).

    With return_prewrap, also returns max |pre-wrap residual| / P per realisation.
    """
    pre = project(setup, r)
    prewrap = np.abs(np.atleast_2d(pre)).max(axis=-1) / setup.period_s
    if wrap:
        P = setup.period_s
        pre = pre - P * np.round(pre / P)
    out = project(setup, pre)
    return (out, prewrap) if return_prewrap else out
