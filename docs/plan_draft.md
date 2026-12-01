# Research plan

**Status:** questions frozen 2026-12-01 (see `docs/decisions.md`). Phase details may still change; the questions and gates may not.

## Deliverables
1. **Zenodo record** with a GitHub mirror: code, trained weights, per-pulsar completeness tables, null score distributions, and the pinned DR1 data commit. One release per milestone; you make each release.
2. **RNAAS note** (≤1,500 words, one figure): answers Q1 only.
3. **Later, a refereed paper** (RASTI or ApJS): Q2–Q4, plus the TPA application.

## Astrophysical questions

| # | Question | Observable | Needs | Feasibility | Where |
|---|---|---|---|---|---|
| **Q1** | What is the smallest glitch detectable in each DR1 pulsar at a *measured* false-alarm rate, and how does that limit scale with the pulsar's timing-noise strength, cadence and largest gap? | ε_i(Δν/ν), the 90% limit per pulsar, regressed on red-noise amplitude and spectral index (Lower 2020), max gap and N_TOA | Simulator, detector, null calibration, Dunn limits (supplement) | **High** | RNAAS |
| **Q2** | Given what each pulsar *could* have revealed, is the number of glitches seen in DR1 (12 known) consistent with the population glitch-rate law (Millhouse et al. 2022)? Does adding the non-detections as size-dependent exposures sharpen the age exponent? | Expected detectable count Σ_i ∫ λ_i(Δν) ε_i(Δν) T_i vs observed; posterior on γ | Q1 tables + JBO/ATNF size distribution + Millhouse likelihood | **Medium** (only about 12 events; mainly a consistency test) | Paper |
| **Q3** | Do the quietest pulsars, where ε reaches 10⁻¹⁰ or below, rule out a power-law size distribution extending below the catalogued sizes? That is the minimum-size question of Espinoza 2014 and Janssen & Stappers 2006, tested across a population instead of in one pulsar. | Predicted vs observed count of small glitches under "power law continues" vs "cut-off at Δν_min" | Q1 + candidates with FAPs + vetoes | **Medium–low**: few pulsar-years at that depth; expected outcome is an upper limit on the rate | Paper |
| **Q4** | Is DR1 timing noise a stationary Gaussian process, or does it contain an excess of step-like events beyond it? Is that excess sign-symmetric (noise) or spin-up-biased (unresolved glitches)? Does it correlate with the crust–superfluid coupling time-scale (Dong 2025)? | Rate of step candidates vs the null prediction, split by sign; correlation with the Lower 2020 and Dong 2025 parameters | Detector run on real data + sign-flip nulls | **Medium** | Paper (or a second note) |

**Recommendation:** commit only to Q1 for the note. It is answerable from DR1 alone, it has an external benchmark, and it stays useful whatever the result. Q2 is the strongest science, but it rests on about 12 events, so it belongs in the paper where its uncertainties can be shown in full.

## Phases (about 10 h/week; durations are my estimate)

| Phase | Work | Who writes it | Gate |
|---|---|---|---|
| 0. Close-out (1 wk) | ADS query; Dunn supplement; ramp explanation; `git init` + first commit; settle V7 and V5 wording (below) | You (docs scaffolding: me) | G0: novelty stands; questions frozen |
| 1. Data (2–3 wk) | Fetch DR1 with checksums; `io.py` (sort, TCB check, PINT fit); RMS vs `TRES`; EDA of gaps and cadence; identify the 3rd missed glitch; freeze test split | You; compare against `rnaas_glitch_search/` | G1: ≥95% within 5% of `TRES` |
| 2. Simulator + baseline (3–4 wk) | F0-step + red + white noise + refit; unit test vs PINT `Glitch`; red-noise matched-filter baseline; reproduce a few Dunn limits | You (test harness: me) | G2: simulator ≡ PINT; baseline within 2–3× of Dunn |
| 3. Detector (3–4 wk) | Gap-centred 1D CNN; ≥5 seeds; ablations | You | G3: beats baseline at a fixed FAR on validation pulsars |
| 4. Validation (2–3 wk) | V1–V8; one frozen test run | You | G4 |
| 5. Release + note (2 wk) | Zenodo v1, GitHub public, RNAAS draft, expert read | You; I review | Submit |

## Decisions needed before any detector output

**Status 2026-11-30: items 1–5 are all settled (see `docs/decisions.md`).** The text below is kept as the record of what was proposed.
1. **V7 conflict:** the project instructions require "≤ 2× HMM" for the note, but the earlier plan counted "worse than HMM" as a valid null note. Recommendation: keep "≤ 2× HMM" as a **reporting criterion**, not a publication gate. Q1 is a measurement; a worse limit is still a result, provided V1–V6 and V8 pass.
2. **V5 n:** n = catalogued glitches inside the spans **above that pulsar's 90% limit**. That fixes n before any detection and replaces "n≈9".
3. **Detection definition for V7:** the injected gap only, matching Dunn. ±1 gap is reported as secondary.
4. **Noise model for V7:** UTMOST-release EFAC/EQUAD/red noise, as Dunn injected. Our own fits run separately.
5. **Fix stale project-instruction items:** the conda-lock / Python 3.11–3.12 instructions (the actual env is pulsar_env, Python 3.14.4); the references to the deleted `docs/roadmap.md`; the "n≈9" example.
