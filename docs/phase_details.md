# Phases and sub-tasks in detail

> **2026-12-02, Path A adopted:** after Phase 2 the first note follows [`roadmap_v2.md`](roadmap_v2.md) (tasks C1–C6). Phases 3–4 below now serve paper 2 (robust neural detection).

**Last updated:** 2026-12-02.

Each sub-task has three lines: **What** it produces, **How** it is done, and **Done when**, the check that closes it. Status is tracked in [`project_tasks.md`](project_tasks.md); gate targets are in [`validation_gates.md`](validation_gates.md). Durations assume about 10 h/week and are estimates.

---

## Phase 0: Scope and novelty. Gate G0. Done (ADS query outstanding)

**0.1 Literature review and novelty**
- What: a review of glitch detection, completeness and timing noise, plus a novelty check for ML on radio TOAs.
- How: arXiv/OpenAlex/INSPIRE searches, forward citations, web searches; the ADS query script is ready.
- Done when: the ADS query is run and screened. Until then, no priority wording in the note.

**0.2 Questions and gates frozen**
- What: research questions Q1–Q4 and ML1–ML4; validation gates V1–V8; phase gates G0–G4.
- How: fixed in writing before any data or detector output and published with dated commits.
- Done when: done 2026-12-01 (`docs/decisions.md`, `docs/validation_gates.md`).

**0.3 Repository and reproducibility scaffolding**
- What: public GitHub repo, MIT licence, `psrglitch` package, pinned requirements, tests.
- How: `pyproject.toml`, `requirements.txt`, `seed_everything`, pytest suite.
- Done when: done; `pytest -q` passes before every commit.

---

## Phase 1: Know your data. Gate G1. Done (G1 98.2%)

**1.1 Fetch the data**
- What: the latest UTMOST `.par`/`.tim` files and the ATNF catalogue in `data/raw/`.
- How: `scripts/fetch_utmost.py` records the snapshot (`SNAPSHOT.yaml`) and checksums (`MANIFEST.sha256`).
- Done when: done; 614 files, `sha256sum -c` passes.

**1.2 Load a pulsar**
- What: `load_pulsar()`, which returns the PINT model, the TOAs and the `.par` facts.
- How: TCB made explicit, TOAs sorted, pulse numbers by tempo2's `TRACK -2` rule.
- Done when: done; tests pass on TDB, TCB and glitching pulsars.

**1.3 Fit and residuals**
- What: `fit_residuals()` for post-fit residuals and `published_rms()` for the loading check.
- How: weighted least squares with the red-noise term dropped; release pulse numbers kept.
- Done when: done; the published model reproduces `TRES` to 0.1% in tests.

**1.4 Whole sample**
- What: residuals for all 300 pulsars plus the 4 extended versions, and a summary table.
- How: `scripts/build_residuals.py`, run in parallel, writes `results/phase1/`.
- Done when: done; G1 = 278/283 isolated pulsars within 5% of `TRES`.

**1.5 Explain outliers**
- What: a cause for every pulsar outside 5%.
- How: compare TOA counts, `START`/`FINISH`, `CHI2R` and pulse-number flags against the `.par`.
- Done when: done; all 5 explained in `docs/phase1_outliers.md`.

**1.6 Describe the sample**
- What: distributions of span, cadence, largest gap, TOA error and red noise, plus a P–Ṗ diagram.
- How: `scripts/plot_sample.py` writes the figures and `sample_stats.txt`.
- Done when: done; each figure regenerates with one command.

**1.7 Cross-match glitches**
- What: every catalogued glitch inside each pulsar's span, with its bracketing TOA gap.
- How: `scripts/crossmatch_glitches.py` with the ATNF parser in `labels.py`.
- Done when: done; all 12 known DR1 glitches found, plus 8 more small ones.

**1.8 Freeze the split**
- What: 57 test pulsars and 5 development folds; known-glitch pulsars never in test.
- How: `scripts/make_split.py`, stratified by red noise × largest gap, fixed seed.
- Done when: done; frozen on GitHub 2026-12-02, and the script refuses to overwrite it.

---

## Phase 2: Simulator and classical baseline (≈ 3–4 weeks). Gate G2

**2.0 Carry-over checks** (done 2026-12-02; `docs/phase2_carryover.md`)
- What: re-check Vela's solutions, a phase-coherence check for every pulsar, and flags for implausible published noise values.
- How: refit Vela under three pulse-numbering modes; largest residual against P/2; list red-noise models with γ > 10.
- Done when: done. Neither Vela version is coherent; 6 incoherent pulsars are excluded from residual metrics; 33 γ > 10 models are flagged for the 2.1 check.

**2.0b Re-time J1740−3015** (done 2026-12-02; largest residual 0.054 P; Vela not attempted)
- What: a phase-coherent solution for J1740−3015 (4 known glitches), and Vela if time allows.
- How: phase-connect piecewise around each glitch with PINT, fitting glitch terms with tracked pulse numbers.
- Done when: largest residual < 0.3 P and the glitch sizes agree with the catalogue, which returns its glitches to V5.

**2.1 Noise model per pulsar** (done 2026-12-02; `docs/phase2_noise.md`; 275/278 pass; TempoNest EQUAD convention confirmed by the data)
- What: white noise (EFAC, EQUAD) and power-law red noise (amplitude, index) for each pulsar.
- How: read the TempoNest values from the `.par` (PINT ignores `TNGlobalEF/EQ`), then convert to one convention.
- Done when: the conversion is unit-tested; simulated noise has the published power spectrum; the post-fit residual RMS it predicts matches the observed RMS (posterior-predictive check), else the model is marked unreliable.

**2.2 Fast simulator** (done 2026-12-02; `docs/phase2_simulator.md`; 1e5 realisations in 0.4–4.3 s)
- What: synthetic residuals at each pulsar's real TOA epochs and errors, with or without a glitch.
- How: an F0 step at a random epoch between the 2nd and second-to-last TOA, plus red and white noise, then refit F0, F1 and phase.
- Done when: it produces 10⁵ realisations in minutes, deterministic for a given seed.

**2.3 Check against PINT** (done 2026-12-02: passed within the approved validated domain, pre-wrap ≤ 7.2 P, 46/46; `docs/phase2_validation.md`)
- What: proof that the fast simulator matches real timing software.
- How: the same injections through PINT's `make_fake_toas_fromMJDs` with a `Glitch` component, then compare residuals.
- Done when: agreement within tolerance on unit tests (**part of G2**). No training before this passes.

**2.4 Noise-only sets with hard negatives** (done 2026-12-02; `docs/phase2_negatives.md`)
- What: null realisations containing the things that imitate glitches.
- How: steep red noise (index up to about 9), two-state spin-down switching, anti-glitches, outlier TOAs, JUMPs, EFAC above 1.
- Done when: each nuisance type is generated, plotted and checked against its definition.

**2.5 Classical baseline** (done 2026-12-02; `docs/phase2_baseline.md`; phase-continuous GLS step test + global jump veto)
- What: the opponent the network has to beat, a step test that knows the red noise.
- How: for each TOA gap, a generalised least-squares fit with and without an F0 step; the statistic is Δχ².
- Done when: it recovers clear injected glitches in the correct gap, and its statistic is computed for every gap.

**2.6 Baseline calibration and completeness** (done 2026-12-02; `docs/phase2_completeness.md`; median 90% limit 7.1×10⁻¹⁰; v2 statistic approved)
- What: per-pulsar thresholds and 90% detectable glitch sizes for the baseline.
- How: threshold at about 1% false-alarm probability per pulsar from nulls; bisect on Δν/ν with 100 injections per size, as Dunn et al. did.
- Done when: every development pulsar has a threshold and a 90% limit, with its Monte Carlo uncertainty.

**2.7 Reproduce Dunn et al.** (2026-12-02: G2 part 2 FAILS as specified, baseline 8–40× below the HMM; sensitivity confirmed by PINT and by real-noise injections; option A chosen: proceed, with an HMM run before any HMM claim and G3 judged on misspecified noise; `docs/phase2_dunn.md`)
- What: a check that our machinery gives sensible limits on shared pulsars.
- How: compare baseline limits with Dunn's Table 6 (the 7 glitching pulsars), and with more pulsars once the supplement arrives.
- Done when: limits within 2–3× of Dunn's (**G2**). If not, the simulator or noise model is wrong, so fix it before any ML.

**2.7b HMM on our simulations** (added 2026-12-02; `docs/task_2_7b.md`)
- What: Dunn et al.'s HMM run on our simulated datasets of the five shared pulsars.
- How: Dunn's settings (§3.3, Table 2); 100 datasets per size, 9 sizes; K > 10^0.5 in the injected gap; runs under Octave in a separate environment.
- Done when: HMM limits within 3× of Table 6 for every shared pulsar (revised G2 part 2, labelled post hoc); HMM vs baseline reported on identical data.

**2.8 Zenodo v0.1 (recommended)**
- What: a first citable release of the classical completeness tables and code.
- How: tag a GitHub release; enter the Zenodo metadata (creator, AI-use statement) by hand.
- Done when: a DOI exists. This result stands even if the ML fails gate G3.

---

## Phase 3: ML detector (≈ 3–4 weeks). Gate G3

**3.1 Input windows**
- What: a fixed-length window centred on each TOA gap: N TOAs either side, no interpolation.
- How: local refit, then channels for residual/median σ, σ/median σ, signed log time offset and log gap.
- Done when: windows from real and simulated data have identical format, with tests on edge and gap cases.

**3.2 Training data**
- What: on-the-fly simulated windows from training-fold pulsars only, glitch and no-glitch.
- How: log-uniform Δν/ν from 10⁻¹² to 10⁻⁵, hard negatives included, every draw seeded.
- Done when: no test or validation pulsar's cadence or noise reaches training, as checked by a test.

**3.3 Models**
- What: a small dilated 1D CNN, plus an LSTM on the same splits as a comparison.
- How: a detection output and a Δν/ν regression output, which gate V6 needs; class-weighted loss.
- Done when: both train stably on one fold and beat a trivial baseline on held-out simulated data.

**3.4 Training runs**
- What: reproducible runs over the 5 folds (cross-fitting), with every setting logged.
- How: `runs/<id>/` holds the config, git hash, environment, seed and metrics; early stopping on the validation fold.
- Done when: a clean rerun of one run reproduces its metrics within the expected tolerance.

**3.5 Per-pulsar thresholds**
- What: detector thresholds at the same false-alarm rate as the baseline.
- How: null score distributions per pulsar; adjacent gaps that fire together are merged into one event.
- Done when: the empirical false-alarm rate on fresh nulls matches nominal for development pulsars.

**3.6 Ablations and seeds** (condition fixed 2026-12-02: G3 judged on Gaussian nulls AND misspecified noise; the network must beat the baseline at fixed FAR on the misspecified sets)
- What: evidence of what the network relies on, and how stable it is.
- How: drop the σ channel, vary window length, swap the noise model; ≥ 5 seeds for headline numbers.
- Done when: **G3**: it beats the baseline at a fixed false-alarm rate on validation pulsars, stable across seeds. If not, publish the classical result and stop the ML track.

---

## Phase 4: Validation (≈ 2–3 weeks). Gate G4

**4.1 V1–V4: stability, calibration, symmetry, sim-to-real**
- What: seed spread of the limits, false-alarm calibration, the anti-glitch rate, and transfer to real noise.
- How: ≥ 5 seeds; independent nulls; sign-flipped real residuals; injections into real glitch-free residuals plus a domain classifier.
- Done when: each gate meets its frozen target, or work stops and the failure is logged.

**4.2 V5–V6: known glitches and parameters**
- What: recovery of catalogued glitches above each pulsar's threshold, and accuracy of the recovered sizes.
- How: count n before looking at detections; score with the epoch-window rule; compare sizes with PINT phase-coherent fits.
- Done when: recall is consistent with prediction (p ≥ 0.05), and pulls have mean within ±0.2 and width 0.8–1.2.

**4.3 V7–V8: comparison and reproducibility** (condition fixed 2026-12-02: run `ldunn/glitch_hmm` on our simulations of the shared pulsars before any HMM claim)
- What: the per-pulsar comparison with the baseline and the HMM, and a clean-clone rerun.
- How: same false-alarm rate, detection definition and noise model as Dunn et al. (needs the supplement); fresh clone, fetch, rerun.
- Done when: V7 is reported, whichever way it falls; V8 reproduces the headline numbers within the seed spread.

**4.4 Test run and candidates**
- What: the single run on the 57 frozen test pulsars, then any candidate glitches.
- How: set `allow_test: true` once; vet candidates with bracketing-TOA removal, the sign test and an independent PINT fit.
- Done when: test results are reported as they are; each candidate has a false-alarm probability or is rejected.

---

## Phase 5: Release and research note (≈ 1–2 weeks)

**5.1 Zenodo v1.0**
- What: code, trained weights, per-pulsar completeness tables and null score distributions.
- How: GitHub release tag; Zenodo metadata entered by hand; data cited, not redistributed.
- Done when: a version DOI exists and a stranger can rerun from the README.

**5.2 RNAAS draft**
- What: a ≤ 1,500-word note (abstract, captions and references included), one figure, in AASTeX v7.
- How: figure of our 90% limit vs the HMM per pulsar; software citations; AI-use disclosure.
- Done when: every number traces to a run folder and you can defend every sentence unaided.

**5.3 Expert read and submission**
- What: an independent read by someone in pulsar timing, then submission.
- How: send the draft and the Zenodo DOI; answer every objection in writing.
- Done when: objections are resolved or acknowledged, and the note is submitted.

---

## After the note

The full paper (Q2–Q4: rate law with completeness, small-glitch end, step-like events in timing noise), then the MeerKAT TPA application. Target: RASTI or ApJS.
