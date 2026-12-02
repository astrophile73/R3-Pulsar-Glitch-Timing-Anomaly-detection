# Phase 2, task 2.1: noise model per pulsar

**Code:** `src/psrglitch/noise.py`, tested in `tests/test_noise.py`.

**Check:** `scripts/noise_ppc.py`, giving `results/phase2/noise_ppc.csv` and `noise_ppc.txt`, plus `noise_ppc_pint.*` for the alternative convention (2026-12-02).

## The model

**Red noise** follows PINT 1.1.8's power law, checked against its source:
- PSD P(f) = A²/(12π²) · f_yr^(γ−3) · f^(−γ), with A = 10^`TNRedAmp` and γ = `TNRedGam`;
- a Fourier basis at f_k = k/T for k = 1…`TNRedC` (T is the data span), each weight P(f_k)/T;
- **the covariance equals PINT's `PLRedNoise` matrix to 10⁻⁹ relative precision** on J1731−4744, a real pulsar (unit test).

**Amplitude conventions** are converted only through `convert_amplitude()`. TempoNest log₁₀A relates to tempo2 `RNAMP` by PINT's constant (86400·365.24·10⁶)/(2π√3). Unit-tested.

**White noise** follows the TempoNest convention, σ² = (EFAC·σ)² + EQUAD², from `TNGlobalEF` and `TNGlobalEQ`. PINT ignores both parameters on load.

## Posterior-predictive check

**Rule (fixed before the first run):**
1. Draw 500 noise realisations per pulsar from its published model.
2. Pass each through the same linearised weighted fit as the data.
3. q = fraction of simulated post-fit RMS values below the observed RMS.
4. Consistent if 0.01 ≤ q ≤ 0.99. If every model were right, about 2% (5.6 of 278) would be flagged by chance.

**Results** (278 coherent isolated pulsars, J1740−3015 re-timed):

| Group | n | Consistent | Model predicts too much noise | Model predicts too little |
|---|---|---|---|---|
| All | 278 | **275** | 3 | 0 |
| Red-noise model, γ ≤ 10 | 75 | 75 | 0 | 0 |
| Red-noise model, **γ > 10** | 33 | **33** | 0 | 0 |
| White noise only | 170 | 167 | 3 | 0 |

**The three flagged pulsars are J0536−7543, J0646+0905 and J0842−4851.** These are exactly the pulsars found in task 1.5 to have `.par` statistics computed with TOAs later removed from the `.tim`. Their EFAC/EQUAD were fitted with those bad TOAs included, so they predict more noise than the released data show. Two independent checks agree. *(Measured; cause well supported.)* For simulation, their white noise should be re-estimated from the released TOAs (task 2.2).

**The γ > 10 models all pass.** Their steep spectra put most of the power at the longest timescales, where the fitted F0/F1 absorb it, so the post-fit noise level they predict matches the data. *(Measured.)*

**A caution on what this shows:** the RMS is one number. Passing shows that the predicted *amount* of post-fit noise is right, not that the *spectral shape* is. The γ > 10 values are still not used as physical measurements (Q4). *(Limitation, stated.)*

## The EQUAD convention, settled by the data

PINT's code applies σ = EFAC·√(σ² + EQUAD²) (tempo2 `T2EQUAD` style). TempoNest adds EQUAD after EFAC. The two differ by EFAC² on the EQUAD term, which matters (≥ 1× the median σ²) for 10 pulsars. Running the same check under both:

| Convention | Consistent | Flagged |
|---|---|---|
| **TempoNest**, (EFAC σ)² + EQUAD² | **275** | 3, all explained |
| PINT's code, EFAC²(σ² + EQUAD²) | 254 | 24: 8 too quiet, 16 too noisy |

The pulsars where the conventions diverge most decide it. J1757−2421, J0953+0755, J0630−2834 and J1032−5911 pass under TempoNest (q = 0.39–0.59) and fail under PINT's rule (q = 0.000). **The data support the TempoNest convention.** *(Measured.)*

**Consequence:** using PINT's white-noise model with these `.par` values would mis-state the noise of these pulsars. `psrglitch.noise` is the only path from the published values to simulations.
