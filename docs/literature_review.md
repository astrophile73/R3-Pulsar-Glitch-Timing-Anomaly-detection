# Literature review: glitch detection, completeness, and what they constrain

**Date:** 2026-11-30. **Status:** working review, not yet for the note. The ADS full-text query is still open (it needs your account), so no priority claim yet.

**Verification levels**
- **[abs]**: abstract read on its arXiv page on 2026-11-30.
- **[prev]**: checked in an earlier session (PDF or LaTeX source).
- **[snip]**: seen only in search snippets. To verify before citing.

---

## 1. The benchmark and its successors (same telescope)

| Paper | What it gives us | Level |
|---|---|---|
| Lower et al. 2020, MNRAS 494, 228, arXiv:2002.12481, doi:10.1093/mnras/staa615 | UTMOST DR1: 300 pulsars, 1.0–4.8 yr. Reanalyses 9 known glitches and reports **3 new glitches plus 4 glitch-like events in J1825−0935**. Red-noise strength across 280 non-recycled pulsars ∝ ν^(−0.84) \|ν̇\|^(0.97). | [abs] |
| Dunn et al. 2022, MNRAS 512, 1469, arXiv:2202.12442 | HMM on 282 objects: 9 glitches in 7 objects, none new. 90% limits with mean 1.9×10⁻⁸. Per-pulsar limits are only in the supplement. | [prev] |
| Dunn et al. 2025, MNRAS 541, 1792, arXiv:2506.22697 | UTMOST-NS: 173 pulsars, Apr 2021 to Jun 2023. 17 glitches discussed, 1 new (J1902+0615). Offline HMM mean limit **6.3×10⁻⁹**. | [abs] |
| Dong, Melatos, O'Neill, Meyers & Boek 2025, arXiv:2511.15134, doi:10.1093/mnras/staf2053 | Kalman filter on **105 UTMOST pulsars**: crust–superfluid coupling time-scale. 28 pulsars have sharply peaked posteriors, plus population scalings with Ω and Ω̇. | [abs] |
| O'Neill et al. 2024, arXiv:2403.16467; Meyers et al. 2021, arXiv:2107.03047 | The Kalman-filter method and its demonstration on J1359−6038. | [snip] |
| Melatos et al. 2020, ApJ 896, 78, arXiv:2005.09388 | The HMM method. Needed σ_TOA inflated about 5× to suppress false alarms. | [prev] |

**Reading.** Three of the twelve known DR1 glitches were missed by the HMM. Two are the small J1740−3015 events; the third is not yet identified. Lower 2020's "3 new glitches" in DR1 is where to look. *(Uncertain; check in Phase 1.)*

## 2. Does a minimum glitch size exist? The selection-function problem

| Paper | Claim | Level |
|---|---|---|
| Espinoza et al. 2014, MNRAS, arXiv:1402.7219 | 29 yr of daily Crab timing. All glitches lie well above their detectability limits, and the size distribution **drops below about 0.05 µHz**, which they read as an intrinsic minimum. "Glitches are separate from timing noise." | [abs] |
| Espinoza et al. 2020 (Vela) | No evidence for a minimum size in Vela. | [snip] |
| Janssen & Stappers 2006, astro-ph/0607260 | Small glitches (10⁻¹¹–10⁻¹⁰) do exist. The apparent turnover is a detection effect. | [prev, via report] |
| Yu & Liu 2017, MNRAS 468, 3031, arXiv:1704.05983 | Monte Carlo detection probabilities for the Yu et al. 2013 Parkes sample (157 pulsars as a group, 7 individually). Correcting for detection probability **changes the fitted size power-law exponent** for J1341−6220. They recommend that observers publish detection probabilities. | [abs] |
| Lower et al. 2021, MNRAS, arXiv:2109.07612, doi:10.1093/mnras/stab2678 | Parkes, 74 young pulsars: 124 glitches in 52 pulsars. Sample **complete above Δν/ν ≈ 8.1×10⁻⁹**. | [abs] |
| Fuentes et al. 2017, A&A 608, A131, arXiv:1710.00952 | Glitch activity ν̇_g/\|ν̇\| = 0.010 ± 0.001. The trend of small-glitch activity with ν̇ is shaped by selection effects. | [snip; prev via report] |
| Fuentes et al. 2019, arXiv:1907.09887 | Size and waiting-time distributions in 8 prolific glitchers. | [snip] |

**Reading.** The minimum-size question stays open because detection probability is rarely measured per pulsar and uniformly. Yu & Liu 2017 is the closest precedent for our deliverable. It used classical Monte Carlo on one dataset, had no calibrated false-alarm rate, and is now nine years old. We must cite it and set our work against it. It is not a competing ML detector.

## 3. Glitch rates and population statistics

| Paper | Claim | Level |
|---|---|---|
| Millhouse et al. 2022, MNRAS, arXiv:2202.01930, doi:10.1093/mnras/stac194 | Homogeneous Poisson model. Bayes factors favour a rate ∝ τ_c^(−γ) over power laws in ν, ν̇, and γ = 1 is excluded at 99%. **Pulsars with zero glitches carry information**, provided they belong to the same population. | [abs] |
| Melatos et al. 2018, ApJ 863, 196, arXiv:1809.03064 | Size–waiting-time correlations under a state-dependent Poisson process. Few are significant in real data. | [snip] |
| Carlin & Melatos 2019, arXiv:1907.09143 | Size autocorrelation is significant only in the Crab. | [snip] |
| Liu, Wang, Zhou & Kou 2026, arXiv:2608.28523 (accepted ApJ) | 349 glitches in 22 pulsars, classified by the joint distribution of waiting time and amplitude into "Compact" and "Extended" classes. Short-baseline G measurements in the Extended class may be biased low. | [abs] |
| arXiv:2506.02925 (2025, Crab) | A size–waiting-time correlation appears **only after small glitches are merged**. | [snip] |

**Reading.** A zero-glitch pulsar is informative only if you know which glitch sizes you could have seen in it. Millhouse et al. treat a non-detection as a zero count. Per-pulsar completeness ε_i(Δν/ν) turns each zero into a size-dependent exposure. This is the most direct link between our product and an astrophysical inference *(assumption: their likelihood uses no size threshold per pulsar; check the full text)*. The 2025 Crab and 2026 morphology papers show that small-glitch handling changes the conclusions, which again points back to completeness.

## 4. Timing noise versus step-like events

| Paper | Claim | Level |
|---|---|---|
| Espinoza et al. 2014 | 381 glitch candidates and 383 anti-glitch candidates in the Crab, with KS-consistent sizes: a symmetric noise process. | [prev, via report] |
| Chukwude & Urama 2010, arXiv:1005.1534 | HartRAO: 148 positive and 137 negative Δν events. | [prev, via report] |
| Lyne et al. 2010, arXiv:1006.5184 | Two-state ν̇ switching correlated with profile changes. | [prev, via report] |
| Lower 2020 and Dong 2025 (above) | Physical models of the noise on the **same** DR1 TOAs. | [abs] |

**Reading.** The detector's negatives (anti-glitches, switching) are the same phenomena these papers study. A calibrated sign-asymmetry test across about 280 pulsars is a timing-noise measurement in its own right.

## 5. Machine learning: the novelty check, updated

- Searches on 2026-11-30 (two general web searches and one extended search, through Nov 2026) found **no CNN, RNN, transformer or anomaly-detection glitch detector on radio TOA residuals**. Nearest work:
  - Sokolova & Panin 2022, arXiv:2006.15956: a CNN on Fermi gamma-ray H-test maps, simulation only.
  - Tang et al. 2026, arXiv:2606.03574: an LSTM that forecasts residuals, with no glitches.
  - arXiv:2610.12308: shows a linear neural network learns nothing from PTA residuals. **[snip]** Read it; it is a useful caution.
- Earlier sessions: the arXiv, OpenAlex and INSPIRE searches (345 records) and the forward-citation check (104 works) found nothing either.
- **Still open:** the ADS full-text query. Until it is run, the note says "to our knowledge" at most.

## 6. What this means for the project (my assessment)

1. **Fact (Dunn 2022):** HMM limits already exist for 282 DR1 pulsars. "An ML detector that matches the HMM" is a methods result. On its own it answers no astrophysical question. The astrophysics comes from **using** the completeness maps.
2. **Fact (Yu & Liu 2017; Millhouse 2022; Espinoza 2014; Fuentes 2017):** at least three open population questions are limited by unmeasured detection probability. That is the gap our product fills.
3. **Uncertain:** whether ML adds sensitivity over the HMM. The defensible additions are (a) a false-alarm rate **measured** per pulsar, where Dunn's 1% is nominal; (b) a second, independent method on identical data; and (c) amortised speed for TPA (597 pulsars) and UTMOST-NS. Each must be shown, not asserted.
4. **Uncertain:** whether the UTMOST-NS TOAs are public. If they are, they are a second benchmark with published limits (mean 6.3×10⁻⁹). Check.
