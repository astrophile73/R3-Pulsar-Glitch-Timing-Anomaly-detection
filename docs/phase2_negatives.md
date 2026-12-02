# Phase 2, task 2.4: hard negatives

**Code:** `src/psrglitch/negatives.py`, tested in `tests/test_negatives.py`.

**Report:** `scripts/negatives_report.py`, giving `results/phase2/negatives_summary.txt` and `reports/figures/phase2_negatives_examples.png` (2026-12-02).

## Definitions (ranges fixed before any detector exists)

Each kind adds one pre-fit term to a draw from the pulsar's published noise model. The sum then goes through the same published fit → nearest-pulse → refit path as the glitch simulations, so negatives and positives differ only in the injected term. Epochs are uniform between the 2nd and second-to-last TOA, as for glitches.

| Kind | Definition | Range | Source of the range |
|---|---|---|---|
| steep_red | Power-law red noise replaces the published red noise | γ ~ U(5, 9); post-fit RMS / median σ ~ logU(0.3, 10) | Project rules (γ up to ≈ 9); Vela 8.6 (Lower et al. 2020) |
| switching | Two-state ν̇ (random telegraph), integrated twice into phase | \|Δν̇/ν̇\| peak-to-peak ~ logU(0.003, 0.13); mean dwell ~ logU(50, 500) d | Lyne et al. 2010: 0.3–13% |
| anti_glitch | An F0 step with Δν < 0 | \|Δν/ν\| ~ logU(10⁻¹², 10⁻⁵) | Same range as glitches |
| outlier | One TOA (not the first or last) displaced | ±k σᵢ, k ~ U(5, 30) | The single displaced TOA behind one of Dunn et al.'s vetoed candidates |
| jump | Constant offset after an epoch | ±k × median σ, k ~ logU(1, 50) | Backend or instrument change |
| dm_step | DM change after an epoch | \|ΔDM\| ~ logU(0.01, 1) pc cm⁻³; delay 4.149 ms × ΔDM × (1000/835)² | The wrong-DM ephemeris behind one of Dunn et al.'s vetoed candidates |
| efac | Underestimated TOA errors | Extra white noise so that EFAC′ ~ U(1, 3) | Formal errors are often underestimated (Chukwude & Urama 2010) |

**Physics note:** UTMOST observes at a single frequency (≈ 835 MHz), so a DM step has *exactly* the same signature as a JUMP. Both are generated, with DM steps on a physical scale, but no detector can tell them apart with these data. *(Fact, from the dispersion law.)*

## Checks against the definitions (all pass)

- **Anti-glitch:** exactly the sign-flipped glitch ramp; residuals are positive, because a spin-down makes pulses arrive late.
- **Outlier:** exactly one TOA changes, by the drawn k σᵢ; never the first or last TOA.
- **JUMP and DM step:** zero before the epoch, one constant after it. The DM delay equals K·ΔDM/f².
- **Switching:** recovered ν̇ levels match the drawn ±Δν̇/2 (within 35%, limited by interpolation between TOAs).
- **Steep red noise:** post-fit RMS equals its target exactly; γ stays within 5–9.
- **EFAC:** white variance is inflated by the drawn EFAC′² − 1 (within 5%).
- **Reproducibility:** the same seed gives identical output.

## Across all 278 pulsars (200 realisations per kind per pulsar)

"Visibility" here is the post-fit RMS of the nuisance alone divided by the pulsar's median white σ.

| Kind | Median visibility | 10–90% | Above the white noise | Outside the validated simulator domain |
|---|---|---|---|---|
| steep_red | 1.56 | 0.38–6.7 | 63% | 0% |
| switching | 2.53 | 0.045–75 | 63% | 0.2% |
| anti_glitch | 8.18 | 0.012–476 | 63% | **15.4%** |
| outlier | 1.72 | 0.53–5.2 | 73% | 0% |
| jump | 1.04 | 0.20–5.4 | 51% | 0% |
| dm_step | 0.195 | 0.018–2.1 | 19% | 0% |
| efac | 2.41 | 0.92–4.4 | 88% | 0% |

**What the numbers show:**
- **The ranges give a mix of faint and strong cases**, from below the noise to far above it, so the negatives are hard rather than trivial.
- **Anti-glitches leave the validated domain 15% of the time**, mirroring large glitches. They are treated by the same rule, fixed in task 2.6.
- **DM steps are mostly below the white noise.** At 835 MHz, ΔDM = 0.01–1 gives 0.06–6 ms against a median σ_TOA of 460 µs.

## What the figure shows (each example ≈ 3× the white noise, J0134−2937)

After the same fit:

| Effect | Shape |
|---|---|
| Glitch | A change of slope (a kink) |
| JUMP or DM step | A discontinuity (a sawtooth after the fit) |
| Anti-glitch | The mirror image of a glitch |
| Switching or steep red noise | Smooth wandering |
| Outlier | A single spike |
| EFAC | Larger scatter everywhere |

These are the distinctions the detector must learn. A glitch and an anti-glitch differ only in sign, which is why gate V3 (sign symmetry) exists.
