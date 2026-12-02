# Phase 2, task 2.2: fast simulator

**Code:**
- `src/psrglitch/simulate.py`, tested in `tests/test_simulate.py`;
- per-pulsar cache: `scripts/build_sim_cache.py`, giving `data/interim/sim_cache/` and `results/phase2/sim_cache_summary.csv`;
- benchmark and figure: `scripts/sim_benchmark.py`, giving `results/phase2/sim_benchmark.txt` and `reports/figures/phase2_sim_examples.png` (2026-12-02).

## What one realisation does

It mirrors how the real pipeline would see a glitch it doesn't know about:
1. **Noise:** a draw from the published noise model (task 2.1), passed through the timing fit. The published solution has already absorbed the real noise, so the simulated noise starts in the same state.
2. **Glitch:** an F0 step at an epoch drawn uniformly between the 2nd and the second-to-last TOA, as in Dunn et al. 2022 App. B. The residual is −(Δν/ν)(t − t_g) after t_g. **The sign was checked against PINT:** fake TOAs from a model with a `Glitch` component, residuals against the model without it. They agree up to a constant equal to +(Δν/ν)(TZRMJD − t_g) to within 0.2 µs, and the constant is absorbed by the fitted phase offset.
3. **Pulse numbering:** each residual is assigned to the nearest pulse (|r| ≤ P/2), as model-based numbering does. Large glitches therefore lose phase, as they would in real data.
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
| **Speed:** 10⁵ realisations (log-uniform Δν/ν 10⁻¹²–10⁻⁵, red + white noise, wrap, refit) | **0.4 s** for the median pulsar (78 TOAs); **4.3 s** for the largest (J1644−4559, 648 TOAs); all 278 × 10³ in 1.3 s |

## What the example figure shows (J1731−4744, same noise seed in each panel)

| Glitch size | What appears |
|---|---|
| Noise only | Red noise wandering at the few-ms level |
| 10⁻⁹ | A kink of a few ms near the glitch |
| 10⁻⁸ | A kink of hundreds of ms; the residuals wrap at ±P/2 ≈ ±415 ms |
| 10⁻⁷ | Phase completely lost |

**Implication for later phases:** above about 10⁻⁸ in this pulsar, a glitch shows up as loss of phase coherence rather than as a clean kink. Both the classical baseline (2.5) and the network (Phase 3) must handle wrapped residuals, or the pipeline must flag phase loss as a detection in its own right. Dunn et al.'s HMM is unaffected, because it does not use residuals. *(Inference; to be quantified in 2.5–2.6.)*

## Not yet validated

The simulator is linearised. Task 2.3 compares it, end to end, with PINT's non-linear fit of fake TOAs made from a model with a `Glitch` component. **No training happens before 2.3 passes.**
