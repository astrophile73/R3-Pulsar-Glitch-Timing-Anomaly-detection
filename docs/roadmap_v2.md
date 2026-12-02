# Roadmap v2 (Path A, adopted 2026-12-02)

**Why it changed:** Phase 2 showed that the phase-coherent GLS baseline is calibrated and reaches limits 8–40× below Dunn et al.'s HMM limits on all five comparable pulsars. Both the PINT check and the real-noise injections confirm the baseline's numbers (`docs/phase2_dunn.md`). The first note is therefore classical-first, and the neural detector becomes the follow-up paper. The decision is in `docs/decisions.md`.

## Research note 1: calibrated glitch completeness for UTMOST DR1

| Task | What | Gate or check |
|---|---|---|
| **2.7b** | Run Dunn's HMM (`ldunn/glitch_hmm`) on our simulations of J1257−1027, J1452−6036, J1703−4851, J1731−4744 and J1740−3015, with Dunn's protocol. First reproduce one published result on real data to prove the installation | HMM-on-our-sims within 3× of Table 6: G2 part 2 in its intended sense (a revised test, labelled post hoc) |
| 2.8 | Zenodo v0.1: classical completeness tables and code (no HMM claim unless 2.7b is done) | Citable record |
| C1 | Baseline on the **real** data of development pulsars: candidates, vetoes (bracketing-TOA removal, sign test), independent PINT fits | No candidate without the vetoes and a PINT fit |
| C2 | Known-glitch recovery (V5): strip the glitch terms (pulse numbers kept from the full model) and score with the epoch-window rule | V5 as frozen |
| C3 | Robustness: real-noise injections for all development pulsars (V4); sign symmetry on real data (V3) | V3, V4 as frozen |
| C4 | **Single frozen test-set run** of the baseline (57 pulsars): limits, false alarms, candidates | Reported as found |
| C5 | Q1 analysis: how the limits scale with TOA precision, span, cadence, gaps and red noise; comparison with the HMM limits | Pre-registered before C4's numbers are seen |
| C6 | Note draft (≤ 1,500 words, one figure), expert read, Zenodo v1.0, submission | — |

## Paper 2: robust neural detection (the former Phase 3–4)

The question is whether a simulation-trained network can match the GLS baseline's completeness while keeping its false-alarm rate on misspecified noise (steep red noise, ν̇ switching, real-noise injections), where the baseline fails one time in three for strong cases. The gates are G3 (judged on misspecified as well as Gaussian noise) and V1–V8 as frozen. Then Q2–Q4 and the MeerKAT TPA application.
