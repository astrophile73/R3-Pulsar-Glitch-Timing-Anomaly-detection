# Checkpoint, 2026-12-03

A snapshot of why this project exists, what was planned, what has been done and what comes next. Statements are labelled **fact** (with the file that shows it), **inference** or **open**. Detailed reasoning for every choice is in [`decisions.md`](decisions.md).

## 1. Purpose and motivation

**The scientific gap.** A pulsar glitch is a sudden spin-up (Δν/ν ≈ 10⁻¹¹–10⁻⁵), thought to come from angular momentum moving from the superfluid interior to the crust. Several open questions about neutron-star interiors depend on the *small* end of the size distribution: is there a minimum glitch size, how do glitch rates scale across the population, does timing noise hide unresolved step-like events? These questions are limited less by missing detections than by **not knowing how small a glitch each pulsar's data could have revealed**. That detection probability (completeness) has rarely been measured uniformly across a sample.

**The benchmark.** Dunn et al. (2022) searched the public UTMOST timing release (Lower et al. 2020) with a hidden Markov model (HMM) and published 90% upper limits per pulsar. That gives a public dataset with a published benchmark to measure against.

**The original idea.** This project began as a question about anomaly detection in pulsar timing ("can a model find glitches in blind data?"). An early notebook on a single pulsar showed what goes wrong without care: pre-fit residuals mistaken for signal, no holdout, unseeded runs. The project was restarted on 2026-11-17 with fixed rules (split by pulsar, null-calibrated thresholds, pre-registered gates).

## 2. Objectives and questions

**Overall aim:** measure the per-pulsar glitch detectability (smallest Δν/ν found with 90% probability at a calibrated false-alarm rate) across UTMOST DR1, and benchmark it against the HMM limits.

**Deliverables:** a Research Note of the AAS (≤ 1,500 words, one figure), a Zenodo record of code and completeness tables, and this public repository. A full paper follows.

**Questions, as re-scoped on 2026-12-02 (Path A):**

| # | Question | Where it is answered |
|---|---|---|
| Q1 | What is the smallest glitch detectable in each pulsar, and how does the limit scale with TOA precision, span, cadence, gaps and red noise? | Note 1 (classical baseline) |
| ML1–ML4 | Can a simulation-trained network match the classical baseline's completeness while keeping its false-alarm rate calibrated, including on noise the model does not describe? | Paper 2 |
| Q2 | Is the number of glitches seen consistent with the population glitch-rate law, given each pulsar's completeness? | Paper 2 / later |
| Q3 | Can a size distribution continuing below catalogued sizes be ruled out in the quietest pulsars? | Later |
| Q4 | Is timing noise stationary and Gaussian, or does it contain sign-biased step-like events? | Later |

## 3. The plan, and how it changed

**Original plan (2026-11-17):** five phases. Data (G1), simulator and classical baseline (G2), neural detector (G3), validation including a single frozen test-set run (G4), then release and note. Gates and validation targets V1–V8 were frozen before any result existed ([`validation_gates.md`](validation_gates.md)).

**Change on 2026-12-02 (Path A, recorded in `decisions.md`):** the classical baseline turned out calibrated and 8–40× more sensitive than the published HMM limits. Note 1 therefore became **classical-first**: calibrated completeness for UTMOST DR1 from the baseline, with the HMM comparison checked like for like. The neural detector moved to paper 2, with a sharper question: robustness where the noise model is wrong, which is exactly where the baseline is weak (§5). The sequence is in [`roadmap_v2.md`](roadmap_v2.md).

## 4. Progress

### Phase 0: literature and planning (done, one item outstanding)
- Literature review and novelty check ([`literature_review.md`](literature_review.md)). **Fact:** searches through November 2026 found no neural glitch detector on radio TOA residuals. **Open:** the ADS query (needs the author's token) to close G0.

### Phase 1: data (done; G1 passed)
- Latest UTMOST and ATNF data fetched with a recorded snapshot and checksums.
- **Fact:** 278 of 283 isolated pulsars reproduce the published `TRES` within 5% (98.2%; target 95%) — `results/phase1/g1.txt`.
- Sample: median span 3.1 yr, median 78 TOAs, median largest gap 149 d; 113 pulsars have published red-noise models — `results/phase1/sample_stats.txt`.
- 20 distinct catalogued glitches in 14 pulsars lie inside the data spans (22 rows, as two appear in both release versions) — `results/phase1/glitches_in_span.csv`.
- **Test split frozen:** 57 test pulsars, 226 development pulsars, balanced on gaps, precision and red noise (KS p ≥ 0.35) — `results/phase1/split_balance.txt`. The test set has not been touched.

### Phase 2: simulator, baseline, benchmark (done except Zenodo v0.1)
| Task | Outcome (fact unless stated) |
|---|---|
| 2.0 Phase coherence | 276 coherent, 1 marginal, 6 incoherent pulsars; J1740−3015 re-timed to coherence (0.054 P). Incoherent pulsars hold 8 of the 12 known glitches originally counted for V5 |
| 2.1 Noise models | Posterior-predictive check: 274 of 278 consistent (5.6 false flags expected if all were right) |
| 2.2–2.3 Fast simulator | Agrees with PINT's `Glitch` model in 46 of 48 cases; the 2 failures lie outside the approved domain (pre-fit ramp > 7.2 P) |
| 2.4 Hard negatives | Seven nuisance kinds (steep red noise, ν̇ switching, anti-glitches, outliers, JUMPs, DM steps, EFAC > 1) |
| 2.5–2.6 Classical baseline | Phase-continuous GLS step test, thresholds at 1% false-alarm probability per pulsar from 20,000 nulls. Median 90% limit **7.1 × 10⁻¹⁰** on 220 of 221 development pulsars (Dunn et al.'s mean over 282: 1.9 × 10⁻⁸) |
| 2.7 Reproduce Dunn's limits (G2 part 2) | **Failed as written:** the baseline is 8–40× *below* the HMM limits. Two checks confirm the baseline's numbers: PINT's own GLS fit gives the same σ(Δν/ν) to 4 significant figures in all 5 shared pulsars, and injections into real noise give limits 0.85–1.49× the simulated ones |
| 2.7b Dunn's HMM on our simulations | First run (pre-registered): **failed** for 2 of 5 pulsars. Follow-up (pre-registered, protocol of Dunn's public code): **passed**, all 5 within 3× of Table 6. Details below |
| 2.8 Zenodo v0.1 | Not yet done |

**Task 2.7b in more detail** (`task_2_7b.md`, `results/phase2/hmm_*.txt`):
- Dunn et al.'s HMM code was installed and run under Octave. **Fact:** on the real J1257−1027 data it gives ln K = 16.38 for the catalogued glitch, against their published 16.4.
- Three defects were found and fixed before any result was analysed: two Octave/MATLAB incompatibilities, and simulated "noise-only" data that wrongly contained each pulsar's real glitch.
- A GPU port (PyTorch, float64) reproduces the Octave results exactly on every comparison (all five pulsars) and is about 60× faster per full scan.
- **First run:** within 3× of Table 6 for J1452, J1731, J1740 (0.88–1.21×); failed for J1257 (4.4×) and J1703 (10×), both with the HMM *less* sensitive on our data than published.
- **Diagnosis (post hoc):** the misses sit in one long early data gap. Dunn's public code starts injection epochs at the 3rd TOA and counts detections in neighbouring gaps; our reading of their paper did neither.
- **Follow-up with that protocol (pre-registered):** J1257 2.73×, J1452 0.94×, J1703 0.87×, J1731 0.85×, J1740 0.71×. The first run's failure stands as that test's result; the follow-up explains it.

### Gate status
| Gate | Status |
|---|---|
| G0 novelty and questions | Questions frozen; ADS query outstanding |
| G1 data | **Passed** (98.2%) |
| G2 part 1 simulator vs PINT | **Passed** within the approved domain |
| G2 part 2 vs Dunn et al. | **Failed as written** (baseline far deeper); revised like-for-like test (2.7b) failed in its first form and passed under Dunn's public-code protocol |
| G3, G4, V1–V8 | Not yet reached (V3–V5 apply to note 1 via C2–C3) |

## 5. What has been learned (so far)

- **Fact:** on identical simulated datasets the phase-coherent GLS baseline reaches 90% limits 8–330× below the HMM's at comparable false-alarm rates (HMM: 2 of 100 noise-only datasets; baseline: 1% per pulsar). Because our simulations reproduce Dunn's limits under their protocol, the baseline's advantage is a property of the methods, not of easy simulations.
- **Inference:** the baseline uses the whole post-glitch phase ramp; the HMM tracks frequency from gap to gap on a fixed 4 × 10⁻¹⁰ Hz grid with a wander strength set by the grid rather than fitted.
- **Fact:** the methods are complementary. The baseline loses large glitches once the residuals wrap by more than half a period, mostly to its glitch-versus-jump veto; the HMM keeps detecting them.
- **Fact:** the baseline's weakness is misspecified noise. On steep red noise and ν̇ switching drawn outside the assumed model, it raises false alarms in about a third of realisations (median over pulsars) — `results/phase2/baseline_completeness_v2.txt`. This motivates paper 2.
- **Open:** the independent false-alarm check passes for 192 of 221 pulsars against about 210 expected by chance; its specification was found faulty (`decisions.md`) and is to be revisited before the frozen test run.

## 6. Plan ahead

**Note 1 (classical-first), in order:**

| Step | What | Check |
|---|---|---|
| 1 | Like-for-like HMM vs baseline: both with epochs from the 3rd TOA and the same detection definition (existing results, no new HMM runs) | Reported as found; this is the comparison the note will quote |
| 2 | 2.8 Zenodo v0.1: classical completeness tables, code, the HMM comparison | Citable record; README and AI-use statement updated first |
| 3 | C1 Baseline on the **real** data of development pulsars: candidates, vetoes (bracketing-TOA removal, sign test), independent PINT fits | No candidate without vetoes and a PINT fit |
| 4 | C2 Known-glitch recovery (V5) | V5 as frozen |
| 5 | C3 Robustness: real-noise injections for all development pulsars (V4); sign symmetry on real data (V3) | V3, V4 as frozen |
| 6 | C5 Q1 analysis plan, pre-registered before step 7 | Written before any test-set number exists |
| 7 | C4 **Single frozen test-set run** (57 pulsars) | Reported as found |
| 8 | C6 Note draft (≤ 1,500 words, one figure), read by a pulsar-timing researcher, Zenodo v1.0, submission | — |

**Paper 2:** a simulation-trained neural detector judged on whether it keeps the baseline's completeness while staying calibrated on misspecified noise (gate G3 on both Gaussian and misspecified nulls), then Q2–Q4 and the MeerKAT TPA data.

**Outstanding author items:**
- ADS novelty query (closes G0).
- Check Dunn et al. 2022 App. B against their public code: injection epoch range, detection window, whether the detected glitch was kept in their simulations.
- Update the README status and the AI-use statement so they match current practice before any release.
- Open cross-check questions in the conversation record.

**Risks to watch:**
- J1257's follow-up agreement is narrow (2.73× of a 3× rule); untested protocol differences remain (noise injection, refit, sigmoid estimator).
- Whether Dunn's public code is exactly what produced the 2022 limits is not established.
- The false-alarm check (§5) must be resolved before the single test-set run, which can only be done once.
