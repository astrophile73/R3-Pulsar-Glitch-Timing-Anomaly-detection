# Validation gates

These targets were fixed **before any detector output existed**. They may not be changed after results are seen. If a gate fails, the work stops, the failure is logged in [`decisions.md`](decisions.md), and options are proposed. A target is never relaxed to make a gate pass.

- Targets frozen: 2026-11-17.
- V5 wording and V7 status revised: 2026-11-30, still before any detector output.
- Published here: 2026-12-01. This file's git history is the public timestamp.

## Validation gates V1–V8

| Gate | Metric | Target | Role |
|---|---|---|---|
| V1 completeness | Spread of the per-pulsar 90%-completeness threshold across ≥ 5 training seeds | ≤ 0.1 dex | Publication gate |
| V2 false-alarm calibration | Empirical vs nominal false-alarm rate on independent noise-only simulations | Within the binomial 95% interval of nominal | Publication gate |
| V3 sign symmetry | Anti-glitch (spin-down step) candidate rate on real data vs the null prediction | Consistent at α = 0.05 | Publication gate |
| V4 sim-to-real | Hybrid (injections into real glitch-free residuals) vs pure-simulation 90% thresholds; AUC of a domain classifier on simulated vs real glitch-free windows | ≤ 0.2 dex; AUC ≤ 0.6 | Publication gate |
| V5 known glitches | Recall of catalogued (JBO/ATNF) glitches that lie inside a pulsar's data span **and** exceed that pulsar's 90% threshold. The count n is fixed by the thresholds before any detection is examined | Observed count consistent with the injection-predicted count (Poisson-binomial over each glitch's own predicted detection probability) at p ≥ 0.05. At a flat 90%: n = 9 needs ≥ 6, n = 10 needs ≥ 7, n = 12 needs ≥ 9 | Publication gate |
| V6 parameters | Pulls of recovered Δν/ν against PINT phase-coherent fits | Mean within ±0.2; width 0.8–1.2 | Publication gate |
| V7 baselines | Detector 90% threshold vs the best classical baseline and vs the Dunn et al. (2022) HMM limits. All three use the same false-alarm rate, the same detection definition (detected in the injected TOA gap) and the same injected noise model (the UTMOST-release EFAC/EQUAD/red-noise values) | Always reported: the median per-pulsar ratio and its spread, and whether "median ≤ classical" and "≤ 2× HMM" are met. A shortfall is reported as a result | **Reporting criterion**, not a gate |
| V8 reproducibility | Clean-clone rerun of the headline numbers | Within the seed spread | Publication gate |

**Why V7 is not a gate.** The note measures detectability. A detector that is worse than the HMM is still an informative result. Making publication conditional on a favourable comparison would be publication bias.

## Phase gates

| Gate | Passed when |
|---|---|
| G0 | Novelty checked (including ADS); research questions frozen |
| G1 | PINT residuals reproduce the published `TRES` within 5% for ≥ 95% of pulsars; test split frozen |
| G2 | Fast simulator agrees with PINT's glitch model in unit tests; classical baseline limits within 2–3× of Dunn et al. on shared pulsars |
| G3 | Detector beats the best classical baseline at a fixed false-alarm rate on validation pulsars, stable across seeds |
| G4 | V1–V6 and V8 pass; V7 reported; single frozen test run done |

The research note is drafted only after G4.
