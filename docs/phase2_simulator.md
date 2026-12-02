# Phase 2, task 2.2: fast simulator

**Code:**
- `src/psrglitch/simulate.py`, tested in `tests/test_simulate.py`;
- per-pulsar cache: `scripts/build_sim_cache.py`, giving `data/interim/sim_cache/` and `results/phase2/sim_cache_summary.csv`;
- benchmark and figure: `scripts/sim_benchmark.py`, giving `results/phase2/sim_benchmark.txt` and `reports/figures/phase2_sim_examples.png` (2026-12-02).

> **Revised 2026-12-02 by task 2.3.** The first version wrapped the raw glitch ramp before any fit; the PINT check showed this is wrong. The order below is the corrected one. Glitch times are now barycentric, as in PINT.

## What one realisation does

It mirrors how the real pipeline would see a glitch it doesn't know about:
1. **Noise and glitch:**
   - a draw from the published noise model (task 2.1);
   - plus an F0 step at an epoch drawn uniformly between the 2nd and the second-to-last TOA, as in Dunn et al. 2022 App. B;
   - the residual is −(Δν/ν)(t_b − t_g) after t_g, in barycentric time t_b, as in PINT's `Glitch`;
   - **the sign was checked against PINT:** they agree up to a constant equal to +(Δν/ν)(TZRMJD − t_g), within 0.2 µs.
2. **The published fit:** the release solution was fitted to data that already contain any unknown glitch, so noise and glitch go through the timing fit together. The fit absorbs part of the ramp.
3. **Pulse numbering:** what remains is assigned to the nearest pulse (|r| ≤ P/2). Wrapping happens only where even the best fit cannot hold the residual within half a period. Then coherence is genuinely lost, and the authors would probably have found the glitch.
4. **Refit:** each pulsar's own linearised weighted fit (PINT design matrix of its free parameters, raw-error weights). This is the projection used for the real data.

**Gap index:** the TOA gap containing the epoch is recorded with every realisation. That is the label for detection "in the injected gap" (gates V1, V2 and V7).

## Cache

- **Size:** 278 coherent isolated pulsars, with J1740−3015 through its re-timed `.par`; built in 19 s, 3 MB.
- **White-noise override** for the three pulsars that failed the 2.1 check. EFAC is re-estimated from the released TOAs as √(post-fit χ²ᵣ), with EQUAD dropped. *This matches the observed noise level by construction.*

| Pulsar | Published EFAC | Re-estimated EFAC |
|---|---|---|
| J0536−7543 | 3.41 | 1.23 |
| J0646+0905 | 2.53 | 1.34 |
| J0842−4851 | 10.95 | 2.25 |

## Checks

| Check | Result |
|---|---|
| The fit removes the fitted terms, and projecting twice changes nothing | pass |
| Glitch shape and sign (zero before t_g; slope −Δν/ν after) | pass; sign also checked against PINT |
| Epochs lie between the 2nd and second-to-last TOA; gap index brackets the epoch | pass |
| Same seed → identical output; different seed → different | pass |
| Wrapping changes nothing for 10⁻¹² glitches and matters for 10⁻⁶ | pass |
| Noise level agrees with the 2.1 check, an independent code path | pass, within 8%, on J1731−4744, J0134−2937 and J1257−1027 |
| **Speed** (after the 2.3 revision): 10⁵ realisations (log-uniform Δν/ν 10⁻¹²–10⁻⁵, red + white noise, fit, wrap, refit) | **0.5 s** for the median pulsar (78 TOAs); **6.1 s** for the largest (J1644−4559, 648 TOAs); all 278 × 10³ in 1.9 s |

## What the example figure shows (J1731−4744, same noise seed in each panel; revised)

| Glitch size | What appears |
|---|---|
| Noise only | Red noise wandering at the few-ms level |
| 10⁻⁹ | A kink of a few ms at the glitch |
| 10⁻⁸ | A kink of about ±60 ms |
| 10⁻⁷ | A kink of about ±200 ms, **still coherent** (P/2 = 415 ms) |

**Correction to the first version of this page:** it said this pulsar wraps at 10⁻⁸ and loses phase at 10⁻⁷. That was an artefact of wrapping before the fit. With the corrected order, wrapping needs a fast pulsar or a very large glitch. Among the 2.3 test cases it happened only at 10⁻⁷, and at 10⁻⁸ in the 4.9 ms pulsar J0030+0451.

## Validation

See `docs/phase2_validation.md` (task 2.3).
