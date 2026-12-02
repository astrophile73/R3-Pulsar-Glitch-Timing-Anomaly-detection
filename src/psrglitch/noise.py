"""Per-pulsar noise model (Phase 2, task 2.1).

Conventions follow PINT 1.1.8 (pint/models/noise_model.py), checked against its source:
- Power-law red noise: PSD P(f) = A^2 / (12 pi^2) * f_yr^(gamma - 3) * f^(-gamma)  [s^3],
  with A = 10**TNRedAmp and gamma = TNRedGam. Fourier basis at f_k = k / T, k = 1..TNRedC
  (T = data span); weight phi_k = P(f_k) * (1 / T) for each of the sine and cosine terms.
  Covariance C = F diag(phi) F^T, which depends only on time differences.
- The tempo2 "RNAMP/RNIDX" convention: RNAMP = A * (86400 * 365.24 * 1e6) / (2 pi sqrt 3),
  RNIDX = -gamma. Convert only through convert_amplitude().
- White noise: TempoNest TNGlobalEF (EFAC) and TNGlobalEQ (log10 EQUAD in s). We use the
  TempoNest convention sigma^2 = (EFAC sigma)^2 + EQUAD^2. PINT's code applies
  EFAC * hypot(sigma, EQUAD) instead ("pint" option). The two differ by EFAC^2 on the EQUAD
  term, which matters for 10 UTMOST pulsars; the posterior-predictive check
  (scripts/noise_ppc.py --convention) tests which reading the data support.
"""

from dataclasses import dataclass

import numpy as np

DAY = 86400.0
F_YR = 1.0 / (365.25 * DAY)                      # 1/yr in Hz, as astropy's u.year (Julian)
_RNAMP_FAC = (86400.0 * 365.24 * 1e6) / (2.0 * np.pi * np.sqrt(3.0))  # PINT's constant


def convert_amplitude(value: float, to: str) -> float:
    """Convert red-noise amplitude between conventions.

    to="rnamp": TempoNest log10(A)  -> tempo2 RNAMP
    to="log10a": tempo2 RNAMP       -> TempoNest log10(A)
    """
    if to == "rnamp":
        return 10.0 ** value * _RNAMP_FAC
    if to == "log10a":
        return float(np.log10(value / _RNAMP_FAC))
    raise ValueError("to must be 'rnamp' or 'log10a'")


def powerlaw_psd(f: np.ndarray, log10_A: float, gamma: float) -> np.ndarray:
    A = 10.0 ** log10_A
    return A**2 / (12.0 * np.pi**2) * F_YR ** (gamma - 3.0) * np.asarray(f, float) ** (-gamma)


@dataclass
class NoiseModel:
    efac: float = 1.0
    log10_equad: float | None = None   # log10(EQUAD / s)
    log10_A: float | None = None       # TempoNest red-noise amplitude
    gamma: float | None = None
    n_harm: int = 30                   # PINT's default when TNRedC is absent
    equad_convention: str = "temponest"  # "temponest": (EFAC s)^2 + EQUAD^2; "pint": EFAC^2 (s^2 + EQUAD^2)

    @classmethod
    def from_par_info(cls, info) -> "NoiseModel":
        return cls(efac=info.efac if info.efac is not None else 1.0,
                   log10_equad=info.equad_log10, log10_A=info.red_amp, gamma=info.red_gam,
                   n_harm=info.red_c if info.red_c else 30)

    @property
    def has_red(self) -> bool:
        return self.log10_A is not None and self.gamma is not None

    def white_sigma(self, err_s: np.ndarray) -> np.ndarray:
        equad = 10.0 ** self.log10_equad if self.log10_equad is not None else 0.0
        err = np.asarray(err_s)
        if self.equad_convention == "pint":
            return self.efac * np.sqrt(err**2 + equad**2)
        return np.sqrt((self.efac * err) ** 2 + equad**2)

    def red_basis(self, t_s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Fourier basis F (N x 2K, alternating sin, cos) and weights phi (2K) in s^2."""
        t = np.asarray(t_s, float)
        T = t.max() - t.min()
        f = np.arange(1, self.n_harm + 1) / T
        F = np.empty((len(t), 2 * len(f)))
        F[:, 0::2] = np.sin(2 * np.pi * t[:, None] * f)
        F[:, 1::2] = np.cos(2 * np.pi * t[:, None] * f)
        phi = np.repeat(powerlaw_psd(f, self.log10_A, self.gamma) / T, 2)
        return F, phi

    def red_covariance(self, t_s: np.ndarray) -> np.ndarray:
        if not self.has_red:
            return np.zeros((len(t_s), len(t_s)))
        F, phi = self.red_basis(t_s)
        return (F * phi) @ F.T

    def simulate(self, t_s: np.ndarray, err_s: np.ndarray, rng: np.random.Generator,
                 n: int = 1) -> np.ndarray:
        """n noise realisations (n x N) in seconds: white (EFAC/EQUAD) plus red."""
        sig = self.white_sigma(err_s)
        out = rng.standard_normal((n, len(sig))) * sig
        if self.has_red:
            F, phi = self.red_basis(t_s)
            out += (rng.standard_normal((n, len(phi))) * np.sqrt(phi)) @ F.T
        return out
