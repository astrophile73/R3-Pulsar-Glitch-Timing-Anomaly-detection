# Phase 2, task 2.0: carry-over checks

**Source:** `scripts/carryover_checks.py`, giving `results/phase2/coherence.csv`, `noise_flags.csv` and `carryover_summary.txt` (2026-12-02, snapshot UTMOST `e6c36c2`). The Vela refits are below.

## (a) Vela, and a gap in gate G1

**Finding: neither version of Vela (J0835−4510) has a phase-coherent solution.** Both were refitted under all three ways of numbering pulses:

| Version | Pulse numbers | Published RMS | Post-fit RMS | Post-fit RMS / P | Largest residual |
|---|---|---|---|---|---|
| `pulsars/` | release (`-pn`) | 1204 ms | 440 ms | 4.9 | 3539 ms |
| `pulsars/` | from model | 26.5 ms | 26.5 ms | 0.30 | 45 ms |
| `pulsars/` | nearest pulse | 26.4 ms | 24.7 ms | 0.28 | 46 ms |
| `extended_pulsars/` | release (`-pn`) | 729 ms | 52.5 ms | 0.59 | 542 ms |
| `extended_pulsars/` | from model | 22.8 ms | 22.4 ms | 0.25 | 55 ms |
| `extended_pulsars/` | nearest pulse | 25.1 ms | 21.6 ms | 0.24 | 47 ms |

Vela's period is P = 89.4 ms, so random phases give RMS = P/√12 = 25.8 ms. Every row is at or above that. The release solution reports χ²ᵣ = 4.7×10⁸, so the release itself does not track Vela's phase. *(Measured.)*

**This exposes a gap in G1.** Matching `TRES` shows that we loaded a solution faithfully, not that the solution tracks the pulsar. Vela "passed" G1 by reproducing an incoherent solution. Gate G1 stands as defined (it tests loading), but a residual-based detector also needs **coherent phase**. That is now checked separately.

**Coherence criterion:** if any post-fit residual exceeds P/2, the pulse count there is ambiguous.
- *coherent:* largest |residual| < 0.3 P
- *marginal:* 0.3–0.5 P
- *incoherent:* ≥ 0.5 P

| Verdict (`pulsars/`, 283 isolated) | Count | Pulsars |
|---|---|---|
| coherent | 276 | |
| marginal | 1 | J0742−2822 (0.46 P) |
| incoherent | 6 | J0835−4510 (39.6 P), J1622−4950 (10.5 P), J1740−3015 (4.0 P), J1048−5832 (3.8 P), J1709−4429 (1.5 P), J1105−6107 (0.60 P) |

Extended Vela is also incoherent (6.1 P). The frozen test set contains **no** non-coherent pulsar (checked by the script). *(Measured.)*

**Consequence for gate V5. This is serious.** Eight of the 12 known DR1 glitches lie in incoherent pulsars: J1740−3015 (4), Vela (3) and J1709−4429 (1). Without new timing solutions, only 4 known glitches remain for V5: J1257−1027, J1452−6036, J1703−4851 and J1731−4744. That is too few for a meaningful recall test. *(Inference from the counts.)*

## (b) Published red-noise models

- **Prevalence:** 113 of 283 pulsars have a published TempoNest red-noise model. Median spectral index γ = 6.08. **33 have γ > 10**, and 15 have γ > 15.
- **Why the steep values are suspect:**
  1. **Physically implausible.** Young pulsars show γ ≈ 2–8; Vela, among the steepest, has 8.6 (Lower et al. 2020).
  2. **They pile up near 18–20**, which looks like the upper edge of the fitting prior. *(Uncertain: the TempoNest prior range used for the release is not stated in the files; check Lower et al. 2020.)*
  3. **γ and amplitude are strongly anti-correlated** (r = −0.73). A steep spectrum puts almost all its power at the longest timescales, where the fitted spin-down (F1) absorbs it, so γ and amplitude trade off against each other.
  4. **Most of these pulsars sit at χ²ᵣ ≈ 1–2,** so the data barely constrain any red noise.

**Policy**, recorded in `decisions.md`:
1. **For the comparison with Dunn et al. (V7):** use the published values unchanged, because that is what they injected.
2. **Before the simulator uses them:** task 2.1 runs a posterior-predictive check. Simulate each published model through the same fit, and compare the predicted post-fit residual RMS with the observed one. Models that fail are marked unreliable.
3. **For any interpretation of the noise itself (Q4):** γ > 10 values are not used as measurements.

## Open decision: re-time J1740−3015 and Vela?

Restoring coherent solutions would return up to 7 known glitches to V5:
- **J1740−3015:** 229 TOAs, 4 glitches. Phase connection is feasible but careful work.
- **Vela:** 1,420 TOAs, large glitches with fast recoveries. Harder.

**Recommendation:** re-time J1740−3015 as an optional task (2.0b) before Phase 4. Leave Vela unless time allows. Dunn et al.'s HMM does not need phase-coherent residuals, because it tracks frequency between TOA gaps. That is a real structural advantage over residual-based methods, and the note should state it.

## (c) Task 2.0b: J1740−3015 re-timed (done 2026-12-02)

The release pulse numbers were right; the release glitch parameters were never fitted to convergence, so the model drifted by about 5 turns. With the release `-pn` numbers kept, one linearised WLS fit of F0, F1 and the phase, frequency and spin-down steps of glitches 3 and 4 gives:

| | Release | Re-timed |
|---|---|---|
| Largest residual | 4.03 P | **0.054 P** (coherent) |
| Weighted RMS | 1,090 ms | **6.1 ms** (red noise not modelled; χ²ᵣ 2,627) |
| Glitch 3 Δν/ν | 228.5×10⁻⁹ (`.par`) | **225.56×10⁻⁹**, against Dunn HMM 225 and ATNF 227.29 |
| Glitch 4 Δν/ν | 838.9×10⁻⁹ (`.par`) | **829.13×10⁻⁹**, against Dunn HMM 829 and ATNF 838.7 |

Two notes on the fit:
- **Fitter:** PINT's downhill fitter refuses the step from χ²ᵣ ≈ 10⁸; the plain WLS fitter takes it in one iteration.
- **Independent check:** reloading the written `.par` from scratch with the release `.tim` reproduces the fit exactly.

**Glitch 3's epoch, settled by the data.** The bracketing TOAs are MJD 57459.0 and 57487.0.
- **Inside the gap:** any epoch fits equally (χ² 5.72–5.74×10⁵), because the glitch phase term absorbs where in the gap it sits.
- **After the TOA at 57487.0:** every epoch fits 4–50× worse and loses coherence, at 57490, at ATNF's 57499.4 and at 57510.
- **So:** UTMOST's own TOAs put glitch 3 in the gap 57459.0–57487.0, consistent with the release `.par` and with Dunn et al.

**Effect on V5:** coherent solutions now hold 8 of the 12 known glitches: J1740−3015 (4), J1257−1027, J1452−6036, J1703−4851 and J1731−4744. Vela (3) and J1709−4429 (1) remain incoherent.
