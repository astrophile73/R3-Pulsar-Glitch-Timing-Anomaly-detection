# Project task list

> **2026-12-02, Path A adopted:** the first note is classical-first; the neural detector moves to paper 2. The current sequence after Phase 2 is in [`roadmap_v2.md`](roadmap_v2.md). Phases 3–4 below now belong to paper 2.

**Last updated:** 2026-12-01.

Gates are defined in [`validation_gates.md`](validation_gates.md). Every sub-task is described in three lines in [`phase_details.md`](phase_details.md). Phase 1 detail and acceptance criteria are in [`phase1_tasks.md`](phase1_tasks.md). Durations assume about 10 h/week and are estimates. In total, roughly 13–17 weeks to the research note.

## Outstanding items

| Item | Who | Needed by |
|---|---|---|
| ADS novelty query (`scripts/ads_novelty_query.py`, needs a token); closes G0 | Author | Before writing the note |
| Half-page explanation: why a glitch appears as a ramp in residuals | Author | Before 1.3 |
| Dunn et al. 2022 per-pulsar supplement (90% limits for 282 objects) | Author | Phase 4 (V7) |
| Comprehension question: why an ATNF update mid-Phase 4 endangers V5 | Author | Phase 4 |

## Phase 1: Know your data (≈ 2–3 weeks). Gate G1

| # | Task | State |
|---|---|---|
| 1.1 | Fetch the latest UTMOST and ATNF data; record the snapshot and manifest | **Done 2026-12-01** |
| 1.2 | `load_pulsar()`: timing model + TOAs, sorted by time, TCB rule applied | **Done 2026-12-01** |
| 1.3 | `fit_residuals()`: post-fit residuals, RMS, reduced χ² | **Done 2026-12-01** |
| 1.4 | Whole sample; binaries separated; summary table. **G1: ≥ 95% within 5% of `TRES`** | **Done 2026-12-01** |
| 1.5 | Explain at least 3 outliers | **Done 2026-12-01** |
| 1.6 | Sample description: span, cadence, gaps, σ_TOA, red noise | **Done 2026-12-01** |
| 1.7 | Catalogued glitches inside each span; identify the 3rd known glitch the HMM missed | **Done 2026-12-01** |
| 1.8 | Freeze the test split (≈ 20 %, stratified; K = 5 folds) | **Done 2026-12-02** (frozen on commit) |

## Phase 2: Simulator and classical baseline (≈ 3–4 weeks). Gate G2

| # | Task |
|---|---|
| 2.0 | Carry-over checks: Vela, phase coherence of every pulsar, noise-model flags. **Done 2026-12-02** |
| 2.0b | Re-time J1740−3015 to restore its 4 known glitches for V5. **Done 2026-12-02** (Vela not attempted) |
| 2.1 | Noise model per pulsar from the release `.par` files; unit-tested amplitude-convention conversion. **Done 2026-12-02** |
| 2.2 | Fast simulator: F0 step + red noise + white noise, then a refit. **Done 2026-12-02** |
| 2.3 | Simulator checked against PINT's `Glitch` model (G2). **Done 2026-12-02: passed within the approved domain (pre-wrap ≤ 7.2 P)** |
| 2.4 | Noise-only sets with hard negatives: steep red noise, ν̇ switching, anti-glitches, outliers, JUMPs, EFAC > 1. **Done 2026-12-02** |
| 2.5 | Classical baseline: step test using each pulsar's red-noise covariance. **Done 2026-12-02** |
| 2.6 | Baseline false-alarm calibration and completeness, following the Dunn et al. protocol. **Done 2026-12-02** (v2 statistic approved) |
| 2.7 | Reproduce several Dunn et al. limits. **G2: within 2–3×**. **2026-12-02: FAILS as specified (baseline 8–40× below the HMM); option A: proceed with conditions** |
| 2.7b | Dunn's HMM on our simulations (like-for-like G2 part 2; condition (i)). **In progress: inputs generated; HMM environment to be installed by the author** (`docs/task_2_7b.md`) |
| 2.8 | *(Recommended)* Zenodo v0.1: classical completeness tables |

## Phase 3: ML detector (≈ 3–4 weeks). Gate G3

| # | Task |
|---|---|
| 3.1 | Gap-centred input windows; no interpolation, no min–max scaling |
| 3.2 | Training data from training pulsars only |
| 3.3 | 1D CNN, plus an LSTM on the same splits |
| 3.4 | Training runs: seeds, run folders, logged configs |
| 3.5 | Per-pulsar thresholds from noise-only simulations |
| 3.6 | Ablations; ≥ 5 seeds. **G3: beats the baseline at a fixed false-alarm rate on validation pulsars** |

## Phase 4: Validation (≈ 2–3 weeks). Gate G4

| # | Task |
|---|---|
| 4.1 | V1 seed stability · V2 false-alarm calibration · V3 sign symmetry · V4 sim-to-real |
| 4.2 | V5 known-glitch recovery · V6 parameter pulls vs PINT fits |
| 4.3 | V7 comparison report (needs the supplement) · V8 clean-clone rerun |
| 4.4 | Single frozen test-set run; vet any candidates |

## Phase 5: Release and research note (≈ 1–2 weeks)

| # | Task |
|---|---|
| 5.1 | Zenodo v1.0: code, weights, completeness tables, null score distributions |
| 5.2 | RNAAS draft: ≤ 1,500 words, one figure (our limit vs the HMM per pulsar), AI-use disclosure |
| 5.3 | Read by a pulsar-timing researcher, then submit |

## After the note

The full paper (Q2–Q4) and the MeerKAT TPA application.
