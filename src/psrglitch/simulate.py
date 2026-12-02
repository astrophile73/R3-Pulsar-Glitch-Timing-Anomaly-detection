"""Fast glitch simulator at each pulsar's real TOA epochs (Phase 2, task 2.2).

One realisation follows what the real pipeline does to a glitch it does not know about:
1. noise: a draw from the published noise model (psrglitch.noise), passed through the timing
   fit, because the published solution has already absorbed the real noise;
2. glitch: an F0 step at epoch t_g, uniform between the 2nd and the second-to-last TOA
   (Dunn et al. 2022, App. B). Residual = -(dnu/nu) (t - t_g) for t > t_g; the sign was
   checked against PINT (fake TOAs from a model with a Glitch component, 2026-12-02);
3. pulse numbering: each residual is assigned to the nearest pulse (|r| <= P/2), as
   model-based pulse numbering does; large glitches therefore wrap, as in real data;
4. refit: the linearised weighted fit of the pulsar's own free parameters (PINT design
   matrix, weights from the raw TOA errors), the same projection used for the real data.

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
    mjd: np.ndarray          # TOA epochs (days), sorted
    t_s: np.ndarray          # TDB seconds (PINT's time variable for the noise basis)
    err_s: np.ndarray        # raw TOA uncertainties (s), the fit weights
    period_s: float
    Q: np.ndarray            # orthonormal basis of the whitened design matrix (N x p)
    noise: NoiseModel
    params: tuple            # fitted parameter names, for the record

    @property
    def n_toa(self) -> int:
        return len(self.mjd)

    def save(self, path: Path) -> None:
        n = self.noise
        np.savez(path, psr=self.psr, mjd=self.mjd, t_s=self.t_s, err_s=self.err_s,
                 period_s=self.period_s, Q=self.Q, params=np.array(self.params),
                 noise=np.array([n.efac, np.nan if n.log10_equad is None else n.log10_equad,
                                 np.nan if n.log10_A is None else n.log10_A,
                                 np.nan if n.gamma is None else n.gamma, n.n_harm]))

    @classmethod
    def load(cls, path: Path) -> "SimSetup":
        d = np.load(path)
        efac, leq, la, g, nh = d["noise"]
        val = lambda x: None if np.isnan(x) else float(x)
        return cls(str(d["psr"]), d["mjd"], d["t_s"], d["err_s"], float(d["period_s"]), d["Q"],
                   NoiseModel(float(efac), val(leq), val(la), val(g), int(nh)), tuple(d["params"]))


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


def draw_epochs(setup: SimSetup, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Epochs uniform between the 2nd and second-to-last TOA, and the index of the TOA gap
    that contains each (gap k lies between TOA k and TOA k+1)."""
    ep = rng.uniform(setup.mjd[1], setup.mjd[-2], n)
    return ep, np.searchsorted(setup.mjd, ep) - 1


def simulate(setup: SimSetup, dfof, rng: np.random.Generator, n: int | None = None,
             wrap: bool = True) -> dict:
    """Simulated post-fit residuals (n x N, seconds).

    dfof: scalar or array of fractional glitch sizes; 0 gives noise only.
    """
    dfof = np.atleast_1d(np.asarray(dfof, float))
    n = len(dfof) if n is None else n
    dfof = np.broadcast_to(dfof, (n,))
    epochs, gaps = draw_epochs(setup, n, rng)
    noise = project(setup, setup.noise.simulate(setup.t_s, setup.err_s, rng, n=n))
    pre = noise + glitch_signal(setup.mjd, epochs, dfof)
    if wrap:
        P = setup.period_s
        pre = pre - P * np.round(pre / P)
    return {"resid_s": project(setup, pre), "epoch_mjd": epochs, "gap_index": gaps,
            "dfof": np.array(dfof)}
