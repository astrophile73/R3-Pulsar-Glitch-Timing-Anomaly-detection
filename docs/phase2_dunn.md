# Phase 2, task 2.7: comparison with Dunn et al. 2022 (gate G2, part 2)

**Code:**
- `scripts/compare_dunn.py`, giving `results/phase2/dunn_comparison.{csv,txt}`;
- `scripts/hybrid_shared.py`, giving `results/phase2/hybrid_shared.txt`.

**Benchmark:** `data/external/dunn2022_table6.csv`, verified against the PDF (2026-12-02).

## Rule (fixed before computing)

- **Shared pulsars:** the Table 6 pulsars that are phase-coherent in our pipeline. That is J1257−1027, J1452−6036, J1703−4851, J1731−4744 and J1740−3015. J0835−4510 and J1709−4429 are excluded (incoherent, task 2.0).
- **Pass:** *every* shared pulsar's baseline (v2) 90% limit is within a factor 3 of Dunn's.

## Result: **G2 part 2 FAILS as specified**

| Pulsar | Dunn HMM Δf₉₀/f | Baseline (sim) | Ratio | Baseline MC (dex) | 100-injection MC (dex) |
|---|---|---|---|---|---|
| J1257−1027 | 1.2×10⁻⁹ | 4.7×10⁻¹¹ | 0.04 (−1.41 dex) | 0.052 | ~0.09 |
| J1452−6036 | 1.4×10⁻⁸ | 1.7×10⁻⁹ | 0.12 (−0.93 dex) | 0.037 | ~0.07 |
| J1703−4851 | 1.2×10⁻⁸ | 3.1×10⁻¹⁰ | 0.03 (−1.59 dex) | 0.084 | ~0.17 |
| J1731−4744 | 6.2×10⁻⁸ | 1.6×10⁻⁹ | 0.03 (−1.60 dex) | 0.043 | ~0.10 |
| J1740−3015 | 4.1×10⁻⁸ | 2.7×10⁻⁹ | 0.07 (−1.18 dex) | 0.027 | ~0.06 |

- **Every pulsar's baseline limit is 8–40 times smaller** than Dunn's. None lies within 3× (or 2×).
- **Monte Carlo scatter cannot explain this.** It is ≤ 0.17 dex even for Dunn's 100-injection estimates (from the slope of our own completeness curves).
- **Population context:** the baseline mean over 220 development pulsars is 2.4×10⁻⁹, against Dunn's 1.9×10⁻⁸ over 282, a ratio of 0.13.

## Diagnosis

G2's premise was that a large mismatch means our simulator or noise model is wrong. Two independent checks rule that out.

1. **Our sensitivity agrees exactly with PINT.**
   - **How:** for each shared pulsar, PINT's own GLS fitter fits a glitch at a gap mid-point, with GLPH and GLF0 free and the published red-noise model, on noise-free fake TOAs.
   - **Result:** its quoted σ(GLF0)/ν equals our σ(Δν/ν) to 4 significant figures, a ratio of 1.000 in all 5 pulsars.
   - **One artefact found and fixed:** for J1740−3015 the first comparison disagreed by 24.6×. The re-timed `.par` from 2.0b had dropped the release red-noise lines, so PINT fitted white noise only. The `.par` now carries the release noise values. The simulator was never affected, because it reads noise from the release `.par`.
2. **The limits hold on real noise.**
   - **How:** glitches injected into each pulsar's *real* residuals, with the 2.6 thresholds kept.
   - **Result:** the real-noise limits are 0.85–1.49 times the simulated ones:

   | Pulsar | Simulated noise | Real noise |
   |---|---|---|
   | J1257−1027 | 4.7×10⁻¹¹ | 4.3×10⁻¹¹ |
   | J1452−6036 | 1.7×10⁻⁹ | 2.5×10⁻⁹ |
   | J1703−4851 | 3.1×10⁻¹⁰ | 2.6×10⁻¹⁰ |
   | J1731−4744 | 1.6×10⁻⁹ | 1.7×10⁻⁹ |
   | J1740−3015 | 2.7×10⁻⁹ | 3.8×10⁻⁹ |

   So the advantage is not optimism from knowing the noise model, at least for these five pulsars.

**Conclusion (inference):** the gap is between methods. The baseline is a phase-coherent GLS test, and uses the phase ramp across all post-glitch TOAs. The HMM tracks spin frequency from TOA gap to TOA gap, with its noise level set by the grid. This is consistent with Dunn et al. 2025, whose noise-matched HMM reaches a mean limit 3× lower on UTMOST-NS data. **Not yet shown directly:** that the HMM, run on *our* simulations, gives Dunn's limits. Any claim in the note that "the classical test is about ten times deeper than the HMM" requires that check (`ldunn/glitch_hmm` is public).

**Observation, not a claim:** J1740−3015's real residuals contain an event at z = −6.1 on the anti-glitch side (threshold 3.77; the glitch model wins). This is for Phase 4. It may be an unmodelled glitch recovery or timing noise.

## What this means for the project

1. **The HMM is no longer the bar to beat.** The phase-coherent GLS baseline already sits about 1 dex below Dunn's limits. V7's "≤ 2× HMM" will be met by any method that reaches the baseline.
2. **The network's opponent is the GLS baseline** (gate G3). Under Gaussian noise drawn from the published model, a GLS test is optimal, so **no network can beat it there**. A network can only win where the noise model is wrong. Task 2.6 showed that one in three strong steep-red-noise or switching realisations already fools the baseline. G3 must therefore be judged on realistic, misspecified noise (the hard negatives and the real-noise injections), not on Gaussian nulls alone. Otherwise the ML track fails by construction.
3. **The note's story may change.** "A phase-coherent classical test reaches about ten times deeper than published HMM limits on the same public data", once confirmed with the HMM itself, is a result in its own right. The project's stated fallback (publish the classical completeness study if the network fails G3) becomes a strong outcome rather than a consolation.

## Decision (author, 2026-12-02): option A

Recorded in `decisions.md`. Phase 3 proceeds with conditions (i) and (ii) below. The options as proposed:

**Option A (recommended):**
- Record G2 part 2 as failed *as written*. Its premise (a mismatch means our simulator is wrong) is refuted by two independent checks, and both checks pass 5/5.
- Proceed to Phase 3.
- Add two conditions, fixed now: (i) before any claim against the HMM, run `ldunn/glitch_hmm` on our simulations of the shared pulsars; (ii) G3 is evaluated on misspecified noise as well as Gaussian nulls.

**Option B:** pause Phase 3 until the HMM has been run on our simulations.

**Option C:** pause until the Dunn supplement allows a full-population comparison.
