# Measure completeness first, discover micro-glitches later

The project is viable and appears to target a real gap, but the plan as written would stall at the first download. Each of the three data specifications is wrong in a different way. ATNF PSRCAT is a catalogue of fitted parameters plus a glitch table, and it distributes no times of arrival (ToAs). "FITS" (PSRFITS) holds folded pulse profiles, not residuals. "At least 500 pulsars" can be met only by the MeerKAT Thousand-Pulsar-Array (TPA) release: **597 pulsars over about 4 years at a median 27-day cadence, containing just 11 glitches**. The corrected plan takes tempo2 `.par`/`.tim` files from TPA (Zenodo) and UTMOST DR1 (GitHub) as inputs. It uses PSRCAT (via psrqpy) and the Jodrell Bank glitch catalogue for labels and metadata, and millisecond pulsars (MSPs) from MeerKAT PTA and NANOGrav as a control. It trains almost entirely on simulated glitches injected into real observing cadences, because public data contain only about two dozen real glitches.

The second correction is scientific. At public-data cadence and precision, the typical 90%-completeness limit sits near **Δν/ν ~ 10⁻⁸**. Most "micro-glitch" candidates in the literature are statistically symmetric with their sign-flipped twins, the signature of red noise. "Discovering micro-glitches" (10⁻¹¹–10⁻⁹) is therefore realistic only in the quietest pulsars. The defensible first result is a calibrated per-pulsar completeness map, benchmarked directly against published hidden-Markov-model (HMM) upper limits on the same public UTMOST data. New candidates are a bonus, not the deliverable. Release an RNAAS note only after the pipeline passes the real-data validation gates. Then aim for a refereed paper in RASTI or ApJS, with Zenodo DOIs for code, weights and completeness tables.

## Each of the three data specifications fails differently

**PSRCAT is the right catalogue for the wrong job.** The latest release, v2.9.0 (6 October 2026), lists **4,503 pulsars** ([ATNF history](https://www.atnf.csiro.au/people/pulsar/psrcat/catalogueHistory.html)). A January 2026 paper counts its glitch table at **572 glitches in 194 radio pulsars** ([Cozzolongo et al. 2026](https://arxiv.org/html/2601.03939v1)). Combining ATNF with Jodrell Bank gave **719 glitches in 239 pulsars** as of September 2022 ([Antonopoulou et al. 2022](https://arxiv.org/pdf/2211.13885)). That makes PSRCAT the natural source for target selection, spin-down metadata (ν, ν̇, age, Ė) and glitch labels. It has no time series to train on.

A second trap is easy to miss. Catalogue parameters are summaries. Their reference epoch and noise model will not match any particular ToA set, so they cannot serve as timing models. Always use the `.par` file released with the ToAs. (This is an inference from the data-release structure, not a documented warning.)

**PSRFITS is the wrong layer of the data stack.** PSRFITS holds folded profile archives. TPA and MeerKAT PTA distribute ToAs as TEMPO2 `.tim` files and ephemerides as `.par` files, with PSRFITS archives offered separately ([Keith et al. 2024](https://arxiv.org/html/2404.02051v1); [Miles et al. 2024](https://arxiv.org/pdf/2412.01148)). Turning archives into ToAs means cleaning with PSRCHIVE, template-matching with `pat`, and fitting against a `.par`. One person can do that for tens of pulsars, but not for hundreds (inference). The only good reason to touch PSRFITS in this project comes later. Profile-shape features could help separate magnetospheric state switching from glitches, because spin-down switching correlates with profile changes ([Lyne et al. 2010](https://ar5iv.arxiv.org/html/1006.5184)).

**"500 confirmed pulsars" optimises the wrong quantity.** The only public ToA set that large is the TPA release. It covers **597 pulsars from March 2019 to May 2023** at a median 27-day cadence. **294 of those pulsars have a gap of about a year**. The release contains **11 glitches in 9 pulsars**. It deliberately **excluded the 6 "glitch-dominated" pulsars**, which are exactly the strongest glitchers ([Keith et al. 2024](https://arxiv.org/html/2404.02051v1)). UTMOST DR1 adds **300 pulsars (280 non-recycled) over 1.0–4.8 yr with 12 glitches** ([Lower et al. 2020](https://export.arxiv.org/pdf/2002.12481)).

My own arithmetic gives TPA about 2,500 pulsar-years, which yields roughly **0.004 detected glitches per pulsar-year**. The binding constraint is not the number of pulsars. It is the number of real positives (about 23 across both sets), together with baseline length and cadence. The long-baseline glitch archives are not public as ToA sets, as far as these notes could confirm. Jodrell Bank has timed some pulsars for more than 50 years ([Basu et al. 2022](https://arxiv.org/abs/2111.06835)) but publishes only a glitch-parameter table ([JBO glitches page](https://www.jb.man.ac.uk/pulsar/glitches.html)). The Parkes young-pulsar programme holds **124 glitches in 52 of 74 pulsars** ([Lower et al. 2021](https://arxiv.org/pdf/2109.07612)), but I could not verify a public `.tim` release for it.

### The revised data plan

| Role | Source | Content | Size | Format and access |
|---|---|---|---|---|
| Primary input, benchmark set | UTMOST DR1 | ToAs + tempo2 ephemerides, 835 MHz | 300 pulsars, 1.0–4.8 yr, 12 glitches | `.par`/`.tim` at github.com/Molonglo/TimingDataRelease1 (per [Lower et al. 2020](https://export.arxiv.org/pdf/2002.12481)) |
| Primary input, application set | MeerKAT TPA (Keith et al. 2024) | `.tim` with flags; full-noise and simplified `.par`; `.restable` residuals; ν̇ tables | 597 pulsars, ~4 yr, 11 glitches | [Zenodo 10.5281/zenodo.8430591](https://doi.org/10.5281/zenodo.8430591) plus MeerTime portal |
| Labels and metadata | ATNF PSRCAT v2.9.0 | Spin parameters, derived quantities, glitch table | 4,503 pulsars; ~572 glitches | psrqpy (Python) or offline `psrcat.db` |
| Labels (most complete) | Jodrell Bank Glitch Catalogue | Epoch, Δν/ν, Δν̇/ν̇, reference | 543 glitches / 178 pulsars (2022) | [HTML table](https://www.jb.man.ac.uk/pulsar/glitches.html); scrape and checksum |
| Negative-domain control | MeerKAT PTA 4.5-yr | 83 MSPs, 245,907 ToAs | ToAs + ephemerides only | [DOI 10.57891/j0vh-5g31](https://arxiv.org/pdf/2412.01148) |
| Negative-domain control (northern) | NANOGrav 15-yr | 68 MSPs | `.par`/`.tim` | [Zenodo 16051178](https://zenodo.org/records/16051178) |
| Optional, later | Fermi 3PC ephemerides | 294 timing models, `.par` only | ToAs require folding LAT photons | [FSSC](https://fermi.gsfc.nasa.gov/ssc/data/access/lat/ephems/) |

Making UTMOST, not TPA, the first target is a deliberate choice. Dunn et al. published **per-pulsar 90%-completeness upper limits for 282 UTMOST pulsars** from an HMM search ([Dunn et al. 2022](https://arxiv.org/pdf/2202.12442)). Lower et al. published Bayesian red-noise fits for the same release ([Lower et al. 2020](https://arxiv.org/abs/2002.12481)). That gives a ready-made head-to-head benchmark on identical public data, which is worth more to a referee than extra pulsars. TPA becomes the application set once the detector has been validated. For TPA, use the simplified `.par` with PINT, because the full versions carry tempo2-specific noise parameters ([Keith et al. 2024](https://arxiv.org/html/2404.02051v1)).

**Volume is not a constraint (inference).** All the `.par`/`.tim` files together should come to tens to hundreds of megabytes. Do not download the PSRFITS archives (TB-scale). The simulated training set dominates storage. One million windows of 64 ToAs × 6 float32 channels is about 1.5 GB (my estimate), and on-the-fly generation removes even that.

The MSP control needs one caution. MSPs differ from canonical pulsars in white-noise level, DM and chromatic noise, and cadence. If MSPs enter training as negatives, the network can learn "MSP versus young pulsar" instead of "glitch versus noise". Use them as an out-of-domain false-alarm test, not as training negatives.

### What is fact, what is assumed, what is uncertain

| Status | Statement |
|---|---|
| Fact (cited) | PSRCAT has no ToAs. TPA = 597 pulsars, ~4 yr, 11 glitches, on Zenodo. UTMOST DR1 = 300 pulsars, 12 glitches, on GitHub. MPTA = 83 MSPs. |
| Fact (cited) | Population-mean HMM 90% limit on UTMOST is Δν/ν = 1.9×10⁻⁸ (range 4.1×10⁻¹¹ to 2.7×10⁻⁷). |
| Assumption | TPA ∪ UTMOST ≈ 600–700 unique pulsars (heavy southern overlap; not computed). |
| Assumption | Each TPA observation yields about one ToA, so about 24k canonical ToAs. |
| Uncertain | Whether Parkes P574 ToAs, CHIME/Pulsar, LOFAR, FAST or an extended TPA release are public in late 2026. Not checked. |
| Uncertain | Whether a DL residual-based glitch detector has been published. None found, but the search was not exhaustive. |
| Uncertain | psrqpy's current glitch-table API; libstempo `add_glitch`. Not verified. |

## A gap-centred 1D CNN trained on simulations is the robust design

The physics sets the architecture. In PINT's glitch model, the phase after epoch GLEP is GLPH + dt·GLF0 + ½dt²·GLF1 + GLF0D·GLTD(1 − e^(−dt/GLTD)) ([PINT glitch source](https://nanograv-pint.readthedocs.io/en/latest/_modules/pint/models/glitch.html)). A Δν therefore appears as a phase ramp beginning at the glitch, and Δν̇ adds curvature. A global F0/F1 refit then partly absorbs both, most strongly near the data edges. The epoch is only defined to within the inter-ToA gap that contains it, as seen with a roughly 30-day gap for J0040−7337 ([Carli et al. 2024](https://www.arxiv.org/pdf/2408.01965)).

The cleanest formulation follows directly. **For every inter-ToA gap k, ask whether a glitch occurred inside it.** For each gap:

1. Take N ToAs on each side (e.g. 16–32).
2. Refit phase, F0 and F1 locally with no glitch term.
3. Feed the resulting residuals to a classifier with regression heads.

This mirrors the sliding-window logic of the classical detectors ([Espinoza et al. 2014](https://www.arxiv.org/pdf/1402.7219); [Singha et al. 2021](https://ar5iv.labs.arxiv.org/html/2106.01942)). It also gives the network a fixed-length input without interpolating over gaps, and limits global-fit absorption. Adjacent gaps will fire together on a single event, so cluster them and keep the maximum, as Espinoza et al. did with their 2–5-trial groups.

### Pipeline stages

| Stage | What it does | Tools | Why |
|---|---|---|---|
| 0. Ingest | Load `.par`/`.tim`, compute post-fit residuals, cross-match PSRCAT and JBO labels to each data span | PINT (`pint-pulsar`), psrqpy, pandas | One code path for real and simulated data |
| 1. Noise model per pulsar | EFAC/EQUAD plus power-law red noise (A, γ) | PINT noise MLE ([arXiv:2405.01977](https://arxiv.org/pdf/2405.01977)) or enterprise/run_enterprise; TPA `.par` noise values as a cross-check | Drives realistic injections and per-pulsar false-alarm calibration |
| 2. Fast simulator (training) | Taylor phase + glitch formula + Fourier-basis GP red noise + white noise, then weighted least-squares refit | NumPy, vectorised | 10⁵–10⁶ samples; PINT is too slow at this scale |
| 3. Reference simulator (validation) | Same injections through `make_fake_toas_fromMJDs(..., add_noise=True, add_correlated_noise=True)` with a PINT `Glitch` component | PINT ([docs](https://nanograv-pint.readthedocs.io/en/latest/_autosummary/pint.simulation.make_fake_toas.html)) | Proves the fast simulator matches real timing software |
| 4. Windowing | Gap-centred windows with per-ToA channels | `src/` package | Fixed size, no interpolation |
| 5. Model | 1D residual CNN over the ToA index, with time channels and pulsar-level conditioning | PyTorch | Simplest model that respects irregular sampling |
| 6. Calibration | Per-pulsar null score distribution, giving a threshold at a target false-alarm rate per pulsar-year | NumPy | Raw scores are not probabilities |
| 7. Vetoes | Bracketing-ToA removal, anti-glitch sign test, outlier and JUMP checks | Custom | Catch real-data systematics the simulator lacks |
| 8. Follow-up | Phase-coherent glitch fit; Bayesian glitch-vs-noise comparison | PINT, enterprise | A candidate is not a detection until a timing fit agrees |

### Inputs, the simulator, and why the negatives matter more than the positives

Each ToA in a window carries up to six channels:

1. The residual divided by the pulsar's median σ_TOA.
2. σ_i / median σ.
3. Signed log time offset from the gap centre.
4. Log interval to the previous ToA.
5. A segment or backend flag.
6. Optionally, local ν and ν̇ from short sliding fits.

Pulsar-level scalars enter the dense head: log ν, log |ν̇|, log σ_TOA, and the fitted red-noise log A and γ. **Never min-max scale each series.** The prior LSTM work interpolated residuals onto a 1-day grid and min-max scaled them to [0, 1] ([Tang et al. 2026](https://arxiv.org/html/2606.03574)). That throws away the absolute amplitude that carries Δν/ν, and it invents data inside gaps.

One subtlety applies to the conditioning scalars. A noise model fitted to data that contain a glitch will inflate the red noise. Fit noise on data with known glitches modelled out, and test sensitivity to that choice.

The simulator is where this project succeeds or fails. Draw glitch sizes for training by inverse-transform sampling from the Jodrell Bank catalogue, as Singha et al. did ([Singha et al. 2021](https://ar5iv.labs.arxiv.org/html/2106.01942)). Use log-uniform grids for completeness measurements. For red-noise priors, the run_enterprise convention of log₁₀A ∈ [−16, −8] and γ ∈ [0, 10] matches MeerKAT young-pulsar work ([Carli et al. 2024](https://www.arxiv.org/pdf/2408.01965)). Young pulsars reach steep spectra, for example Vela at β ≈ 8.6 ([Lower et al. 2020](https://arxiv.org/pdf/2002.12481)). Amplitude conventions differ between TempoNest, enterprise and libstempo, so convert explicitly and unit-test the conversion.

Randomise EFAC above 1. Formal ToA errors are "grossly underestimated" ([Chukwude & Urama 2010](https://ar5iv.arxiv.org/html/1005.1534)), and the HMM authors had to inflate σ_TOA about **5×** to suppress false alarms ([Melatos et al. 2020](https://arxiv.org/html/2005.09388)).

Most important, the negative class must contain more than Gaussian red noise:

- **Anti-glitches** (negative Δν).
- **Two-state ν̇ switching.** Lyne et al. found peak-to-peak Δν̇/ν̇ of about 0.3–13% across 17 pulsars ([Lyne et al. 2010](https://ar5iv.arxiv.org/html/1006.5184)).
- **Single displaced ToAs, wrong-DM offsets and backend JUMPs.** These are exactly the systematics behind three of the vetoed real-data HMM candidates ([Dunn et al. 2022](https://arxiv.org/pdf/2202.12442)).

### Model choice: recommend the boring option, ablate the clever ones

Three input representations have precedent:

- **Uniform-grid interpolation** (Tang et al.): reject it, for the reasons above.
- **LSTM embedding of raw irregular residuals.** This worked inside a normalising-flow PTA inference engine trained on 10⁶ simulations ([Shih et al. 2023](https://arxiv.org/html/2310.12209v1)).
- **State-space tracking of (f, ḟ)** from ToA gaps, as the HMM does ([Melatos et al. 2020](https://arxiv.org/html/2005.09388)).

My recommendation is a small dilated residual 1D CNN over the ToA index of the gap-centred window, with the time channels carrying the irregular spacing. It is fast to train across several seeds, easy to ablate, and deterministic on standard layers. A transformer with continuous-time positional encoding is a legitimate ablation, not the starting point. Every extra degree of freedom makes the sim-to-real gap harder to diagnose.

Outputs:

- A detection logit, trained with focal or class-weighted binary cross-entropy.
- Heteroscedastic Gaussian regression heads for log Δν/ν, Δν̇/ν̇ and, optionally, the recovery amplitude and timescale. The regression loss applies only to positives.

Liu et al. reparameterise post-glitch terms to avoid prior-volume problems. They also show that "S-shaped" post-glitch ν̇ can be explained either by exponential recoveries or by red noise ([Liu et al. 2024](https://arxiv.org/pdf/2406.09219)). Treat recovery-parameter regression as a stretch goal, not a core claim.

### The timing-noise half deserves a sceptical look

Characterising timing noise with deep learning sounds natural, but for about 600 pulsars it buys little speed. Bayesian fits per pulsar are affordable and already published. Lower et al. found **110 of 300 UTMOST pulsars** strongly favour power-law red noise, with strength ∝ ν^−0.84|ν̇|^0.97 ([Lower et al. 2020](https://arxiv.org/pdf/2002.12481)). Amortised simulation-based inference is fast, sampling posteriors in seconds versus about 5 days for MCMC, but it inherits a stationary simulator and needs retraining for new data spans ([Shih et al. 2023](https://arxiv.org/html/2310.12209v1)).

The genuinely new timing-noise output is a per-pulsar classification of the noise **morphology**: smooth stationary red noise, versus red noise plus a population of small steps, versus two-state switching. Each must be scored with calibrated likelihood ratios and validated against the published Bayesian noise parameters on the same pulsars. Build it after the glitch detector passes its gates, not in parallel.

## Eight numeric gates decide whether the pipeline works

No pulsar-specific ML validation standard exists. The field's conventions are injection–recovery and recovery of catalogued glitches. The generic ML-in-astronomy guidance asks for domain baselines, strictly held-out test data, metrics suited to rare classes, robustness to covariate shift and simulation artefacts, run-to-run stability, a stated valid domain, and reports of failed approaches ([Huppenkothen et al. 2023](https://arxiv.org/abs/2310.12528)). The template protocol is Dunn et al.'s: 100 synthetic datasets per glitch size built on each pulsar's real ToA epochs, with logarithmic bisection to the 90%-detection size ([Dunn et al. 2022](https://arxiv.org/pdf/2202.12442)).

The criteria below translate this into pass/fail gates. The targets in the right-hand column are my proposed defaults, not community standards. Fix them in writing before running the test set.

| Gate | Protocol | Proposed pass criterion |
|---|---|---|
| V1. Injection–recovery completeness | Per held-out pulsar: inject at real ToA epochs with that pulsar's own noise model; ≥100 injections per size bin; map ε(Δν/ν, Δν̇/ν̇) and ε against epoch position relative to gaps and edges; quote 50% and 90% thresholds | ε rises monotonically; 90% threshold spread ≤0.1 dex across ≥5 training seeds |
| V2. False-alarm calibration | Independent null set: red noise drawn from each pulsar's noise posterior, including β of 5–9, switching and outliers; report false alarms per pulsar-year, and precision at the realistic base rate | Empirical false-alarm rate within the binomial 95% interval of nominal |
| V3. Sign-symmetry null | Run on sign-flipped real residuals and anti-glitch injections | Anti-glitch candidate rate on real data consistent with the noise-only prediction |
| V4. Hybrid sim-to-real | Inject into real glitch-free residuals instead of simulated noise; run a domain classifier on simulated versus real glitch-free windows | Hybrid 90% thresholds within 0.2 dex of pure-simulation values; domain-classifier AUC ≤0.6 |
| V5. Known-glitch recovery | Catalogued (JBO/ATNF) glitches inside UTMOST/TPA spans and above each pulsar's 90% threshold | Recall consistent with injection-predicted recall; epoch in the correct gap ±1 |
| V6. Parameter accuracy | Compare Δν/ν and Δν̇/ν̇ against PINT phase-coherent fits | Simulation pulls: mean within ±0.2, width 0.8–1.2; real glitches agree within 2σ |
| V7. Baseline comparison | Same held-out pulsars, same false-alarm rate: Espinoza-style sliding ν/ν̇ step test, Singha polynomial regression, and published HMM limits | DL 90% threshold ≤ best classical baseline, and no worse than about 2× the Dunn HMM limit pulsar-by-pulsar on UTMOST |
| V8. Domain and reproducibility | Ablations: drop the σ channel, vary window length, swap noise model; MSP false-alarm test; clean-clone rerun from lock file | Valid domain documented; headline numbers reproduce within the seed spread |

Three points sharpen these gates.

**Small-number honesty.** V5 will rest on roughly 20 real glitches. If injections predict 90% recall for 20 events, recovering 15 or fewer has a binomial probability of about 4% (my calculation), so 15 of 20 counts as a fail. The test catches gross failures and nothing finer. Do not present it as a precision measurement.

**Balanced-class accuracy is meaningless here.** The CNN glitch detector for Fermi data reported about a 2% false-positive rate on balanced simulated test sets, with no rate per pulsar-year ([Sokolova & Panin 2022](https://arxiv.org/html/2006.15956v2)). At a base rate near 0.004 glitches per pulsar-year, a 2% per-window false-alarm rate would swamp every real event. Calibrate against the null, per pulsar-year.

**V7 is the gate most likely to fail, and failure is informative.** Classical methods are strong. The HMM recovered all 9 known UTMOST glitches in its sample, and its threshold gives about a 1% false-alarm probability when timing noise is not much stronger than modelled ([Dunn et al. 2022](https://arxiv.org/pdf/2202.12442)). Singha et al.'s polynomial regression held simulated false alarms to 0–1.8% ([Singha et al. 2021](https://ar5iv.labs.arxiv.org/html/2106.01942)). If the CNN cannot beat these at a fixed false-alarm rate, the guidance to prefer the simplest model that performs well applies ([Huppenkothen et al. 2023](https://arxiv.org/abs/2310.12528)). Report that result rather than hiding it.

**Leakage discipline.** Split train, validation and test by pulsar, never by time. Never let a noise realisation of a test pulsar enter training. Freeze the test pulsars at the start of Phase 1 and leave them untouched until Phase 4. The LSTM residual-forecasting preprint is a cautionary example: it did not clearly state pulsar-disjoint splits and had no Gaussian-process baseline ([Tang et al. 2026](https://arxiv.org/html/2606.03574)).

## Completeness maps are the publishable result; discoveries are a bonus

Start with the uncomfortable fact about micro-glitches. In 29 years of daily Crab timing (8,862 ToAs), an automated search found **381 glitch candidates and 383 anti-glitch candidates**, with Kolmogorov–Smirnov-consistent size distributions. The authors read this as evidence of "a symmetric noise process", alongside a sharp deficit of real glitches below about 0.05 µHz ([Espinoza et al. 2014](https://www.arxiv.org/pdf/1402.7219)). HartRAO data showed the same symmetry: **148 positive versus 137 negative Δν events** ([Chukwude & Urama 2010](https://ar5iv.arxiv.org/html/1005.1534)). Genuine small glitches do exist. Glitches with Δν/ν around 10⁻¹¹–10⁻¹⁰ were measured in slow pulsars with 5.5 years of WSRT timing ([Janssen & Stappers 2006](https://ar5iv.arxiv.org/html/astro-ph/0607260)).

The second fact is about sensitivity. Typical public-data limits sit near 10⁻⁸ (UTMOST mean **1.9×10⁻⁸**), and 4×10⁻¹¹ is reached only in the best pulsar ([Dunn et al. 2022](https://arxiv.org/pdf/2202.12442)). Upper limits scale with the maximum data gap, which matters directly for the 294 TPA pulsars with year-long gaps.

Taken together, a claim of "automated discovery of micro-glitches" in TPA/UTMOST data would be over-reach. The honest framing is "calibrated detection efficiency, plus candidates with quantified false-alarm probabilities".

### Questions the pipeline can answer, ranked by feasibility

| Science question | What the pipeline adds | Feasibility on public data | Scale |
|---|---|---|---|
| Per-pulsar completeness ε(Δν/ν, Δν̇/ν̇) for UTMOST and TPA, compared with HMM limits | Uniform, injection-calibrated selection function | High | RNAAS (subset), then full paper |
| Is the small-glitch end of the size distribution truncated (a minimum size) or continuous into noise? | Observed = intrinsic × ε becomes fittable | Medium; few events per pulsar | Full paper |
| Does glitch activity ∝ ν̇ hold when small events are counted? | Completeness-corrected rates | Medium–low | Full paper, likely with collaborators' data |
| Timing-noise morphology per pulsar (smooth vs steps vs switching) | Calibrated step-vs-smooth decomposition | Medium | Second paper |
| Candidate small glitches with false-alarm probabilities | Ranked list for follow-up | Medium; expect few new events | Section in the full paper |
| Superfluid moment-of-inertia fraction | Activity including small events | Low impact: expected null | Mention only |

The size-distribution question is live. Population studies find the distribution "at least bimodal", and warn that the apparent trend of small-glitch activity with ν̇ is shaped by selection effects ([Fuentes et al. 2017](https://arxiv.org/abs/1710.00952v3)). Jodrell Bank's 2022 update models sizes as a two-Gaussian mixture and finds glitches reverse on average **1.8%** of spin-down ([Basu et al. 2022](https://arxiv.org/abs/2111.06835)). Per-pulsar kernel-density studies find Crab-like power laws but no convincing multimodality within individual pulsars ([Howitt et al. 2018](https://arxiv.org/abs/1809.06038)). Each of these claims depends on a detection-efficiency curve that mostly does not exist. Supplying one is the project's sharpest contribution.

The moment-of-inertia question is the expected null. Activity per unit |ν̇| is **0.010 ± 0.001** and is driven mainly by large glitches ([Fuentes et al. 2017](https://arxiv.org/abs/1710.00952v3)), so adding micro-glitches will barely move the bound. Say so in advance rather than oversell.

### Novelty

The searches behind this report found **no published CNN, RNN or transformer that detects glitches from radio ToA residuals**. The closest deep-learning work is:

- **Sokolova & Panin (A&A).** A CNN on Fermi-LAT H-test frequency–time maps. It reaches about 98% detection for Δf ≳ 10⁻⁷ Hz but falls to about 10% below 10⁻⁸ Hz, limited by window resolution ([Sokolova & Panin 2022](https://www.aanda.org/articles/aa/full_html/2022/04/aa38822-20/aa38822-20.html)).
- **An LSTM residual forecaster** for IPTA MSPs, which never mentions glitches ([Tang et al. 2026](https://arxiv.org/html/2606.03574)).

"Glitch" in gravitational-wave ML means detector transients, a terminology trap for literature searches ([arXiv:2511.16861](https://arxiv.org/html/2511.16861)).

The absence of prior work is an inference from limited searching. Before claiming novelty, run an ADS full-text query combining "timing residuals" with "convolutional", "transformer" or "autoencoder". Read two unverified leads: "Detection of 16 small glitches in 9 pulsars" ([arXiv:2206.12886](https://arxiv.org/html/2206.12886)) and a 2025 report of a glitch in MSP J0900−3144 ([arXiv:2511.11336](https://arxiv.org/pdf/2511.11336)). The second would update the 2022 review's statement that only two MSP micro-glitches are known ([Antonopoulou et al. 2022](https://arxiv.org/pdf/2211.13885)).

## RNAAS buys a timestamp; RASTI or ApJS buys credibility

| Venue | Review | Limits | Cost (2026) | Fit for this project |
|---|---|---|---|---|
| RNAAS | **Not peer reviewed**; editor moderation; published in ~72 h | 1,500 words including abstract, captions and references; **one figure or one table** | **Free** | First citable result: one completeness figure plus a Zenodo DOI |
| RASTI | Peer reviewed; fully OA, CC BY | No page limit; abstract ≤250 words; Data Availability Statement mandatory; AI use must be disclosed | **£1,313** non-members, 20% off for RAS members; discretionary waivers | Best topical fit: ML and pipelines are explicitly in scope |
| ApJS / AJ / ApJ | Peer reviewed; fully OA | 350 words = 1 quantum; each figure or table = 1 quantum | **$1,425** for ≤30 quanta; $3,162 for 31–50; Support Fund covers 5–100% at the editor's discretion | ApJS for a method plus catalogue/completeness product; ApJ only with new astrophysics |
| A&A | Peer reviewed | — | €1,650 optional OA | Credible: published the Fermi CNN glitch paper |
| JOSS | Software review | Repository public >6 months; excludes notebooks and pre-trained models | Free | Later, for the packaged `src/` library only |

Sources: RNAAS terms from the [RNAAS guidelines](https://journals.aas.org/research-note-preparation-guidelines). AAS charges and quanta from the [AAS APC page](https://journals.aas.org/article-charges-and-copyright), and the Support Fund from the [AAS OA FAQ](https://journals.aas.org/faq-accessible/). RASTI terms come from [RASTI instructions](https://dbpia.nl.go.kr/RASTI/pages/general-instructions); that page is a mirror of OUP's, so verify on academic.oup.com before relying on it. A&A from [EDP charges](https://www.edpsciences.org/en/publication-charges); JOSS from the [JOSS docs](https://joss.readthedocs.io/en/latest/submitting.html).

**Recommendation.** Use RNAAS first, but only after gates V1–V5 pass on real data. A simulation-only note is legal but weak, and a note that later turns out wrong is a permanent ADS record. Its single figure should be per-pulsar 90%-completeness thresholds for the CNN plotted against the Dunn et al. HMM limits on UTMOST. Code, weights and tables go on Zenodo.

Then target **RASTI** for the full method-plus-completeness paper. Its scope explicitly names machine-learning methods and pipelines, it has no page limits, and its APC is in the same range as ApJS. Choose **ApJS** instead if the paper becomes catalogue-led, and keep it to 30 quanta or fewer: about 7,000 words plus 8–9 figures and tables lands in the $1,425 tier, while one quantum over 30 more than doubles the charge ([AAS APC page](https://journals.aas.org/article-charges-and-copyright)). In either case, apply for the discretionary waiver or Support Fund at submission. RNAAS is not refereed, so PhD committees will likely weigh it less than a refereed paper. Treat it as a stepping stone.

Two practical constraints affect an unaffiliated author:

- **arXiv endorsement.** Since 21 January 2026, an institutional email alone no longer qualifies a new arXiv submitter. An unaffiliated first-time author needs a personal endorsement from an established astro-ph author ([arXiv blog](https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/)). Send one targeted request, with the published RNAAS note and the manuscript attached, to a pulsar-timing researcher you have already corresponded with. Mass-emailing endorsers is explicitly discouraged ([arXiv endorsement help](https://info.arxiv.org/help/endorsement.html)).
- **AI disclosure.** RASTI and JOSS both require disclosure of AI assistance, so disclose AI-assisted coding and writing everywhere.

For software citation, AAS asks for both the descriptive paper and a version-specific DOI in the `\software{}` section ([AAS software policy](https://journals.aas.org/policy-statement-on-software/)). Cite the TPA paper and its Zenodo DOI, as its authors request ([Keith et al. 2024](https://arxiv.org/html/2404.02051v1)).

## A conda-forge, src-first repository makes every figure re-runnable

The pulsar stack dictates the environment:

- **PINT** installs as `pint-pulsar`. **Never run `pip install pint`**, which installs an unrelated units package.
- PINT needs a true 80- or 128-bit `numpy.longdouble`. Native Apple-Silicon builds lack this, so the PINT project recommends Linux containers such as `nanograv/ng20:cpu` there ([PINT GitHub](https://github.com/nanograv/PINT)).
- **libstempo** needs a compiled tempo2 when installed from pip, but the conda-forge recipe bundles it. Its classifiers stop at Python 3.12 ([PyPI libstempo](https://pypi.org/project/libstempo/)).

So: Linux or WSL2, a conda-forge environment on Python 3.11 or 3.12, locked with conda-lock or pixi. PINT is the primary engine; libstempo/tempo2 is used only for cross-checks.

```
psr-glitch-dl/
├── environment.yml           # conda-forge; pint-pulsar, libstempo, pytorch, astropy, psrqpy
├── conda-lock.yml            # exact solve, committed
├── pyproject.toml            # installs src/psrglitch in editable mode
├── configs/                  # YAML: data.yaml, sim.yaml, train.yaml, eval.yaml
├── data/
│   ├── raw/                  # immutable downloads; git-ignored; MANIFEST.sha256 committed
│   ├── interim/              # residuals, noise fits
│   └── processed/            # windows, splits (splits/test_pulsars.txt frozen early)
├── src/psrglitch/            # io.py, noise.py, simulate.py, windows.py, models.py,
│                             # train.py, calibrate.py, evaluate.py, baselines.py, utils.py
├── notebooks/                # NN-topic.ipynb; orchestration and plots only
├── tests/                    # simulator-vs-PINT, amplitude conventions, seeds, shapes
├── runs/                     # one folder per run: resolved config, git hash, env, metrics
├── reports/figures/
└── docs/decisions.md         # dated decision log, including abandoned approaches
```

Reproducibility follows the PyTorch notes:

- Seed Python, NumPy and torch.
- Set `torch.backends.cudnn.benchmark = False` and call `torch.use_deterministic_algorithms(True)`.
- Seed DataLoader workers and pass a seeded `torch.Generator`.

Even then, PyTorch warns that results "may not be reproducible between CPU and GPU executions, even when using identical seeds" ([PyTorch reproducibility](https://docs.pytorch.org/docs/2.15/notes/randomness.html)). Bitwise determinism is therefore a debugging aid, not the scientific standard. Report every headline metric as mean ± standard deviation over at least 5 seeds.

Every run writes its resolved config, git commit, `pip freeze`/`conda list`, seed and metrics into `runs/<id>/`. Raw `.par`/`.tim` files are checksummed into a committed manifest. Notebooks run headless with papermill and are stripped by nbstripout in pre-commit. Tests check that a PINT fit recovers an injected Δν and Δν̇ from the fast simulator, which is the single most valuable test in the repository.

Releases are tagged on GitHub so the Zenodo integration mints a version DOI, with machine-readable citation metadata. Several of these tooling details (conda-lock, pixi, papermill, nbstripout and Zenodo mechanics) come from standard practice, not from documentation verified for this report. Check them against current docs. PINT downloads clock files and ephemerides on first use, so pin the ephemeris in the `.par` files and record clock-file versions.

## A phased roadmap with go/no-go gates

Durations are indicative full-time-equivalent weeks (my estimate) and will stretch with part-time effort.

| Phase | Work | Weeks | Go/no-go gate |
|---|---|---|---|
| 0. Scope and novelty | ADS full-text search; read arXiv:2206.12886 and Dunn 2022 in full; freeze the research question | 1–2 | **G0:** no prior DL residual glitch detector with completeness curves, or a clear differentiator written down. Otherwise reposition the project as a comparison study. |
| 1. Data and environment | Locked environment; download UTMOST and TPA `.par`/`.tim`; PSRCAT and JBO labels; PINT residuals; per-pulsar noise fits; **freeze test pulsars** | 2–3 | **G1:** PINT residuals reproduce released residuals (TPA `.restable`) for ≥95% of pulsars within tolerance; noise parameters agree broadly with published values. |
| 2. Simulator and baselines | Fast simulator plus PINT reference; nuisance negatives; Espinoza-style and polynomial baselines; reproduce a handful of Dunn HMM limits with the baseline | 3–4 | **G2:** simulator matches PINT on unit tests; baseline limits within about 2–3× of Dunn on shared pulsars. If not, the simulator or noise model is wrong. Fix it before any ML. |
| 3. Model on simulation | CNN training on validation pulsars only; ablations; ≥5 seeds | 3–4 | **G3:** beats the best classical baseline at a fixed false-alarm rate on simulated held-out pulsars, stable across seeds. **No-go:** publish the classical completeness study and stop the DL track. |
| 4. Real-data validation | Hybrid injections, null calibration, sign-symmetry, known-glitch recovery, MSP false-alarm test; then the one-time test-set run | 2–3 | **G4:** V1–V8 pass. Any failure goes back to Phase 2 or 3, with the failure logged in `docs/decisions.md`. |
| 5. RNAAS and Zenodo | One-figure note comparing CNN and HMM completeness; code, weights and tables archived | 1–2 | Submit only if G4 passed. |
| 6. Science run | TPA application; candidate vetting with PINT fits and Bayesian comparison; completeness-corrected size distribution | 6–10 | **G6:** each claimed candidate survives the vetoes and an independent phase-coherent fit. Otherwise report limits only. |
| 7. Paper and software | RASTI or ApJS manuscript; arXiv endorsement; optional JOSS once the repository has been public for 6 months | 4–6 | Refereed submission |

## Conclusion

The real asset in this project is not a neural network but a **selection function**. Every contested claim about small glitches depends on a detection efficiency almost nobody has measured uniformly: the Crab's minimum size, bimodality, the selection-biased trend of small-glitch activity with ν̇, and Poisson versus quasi-periodic waiting times. A network that is merely as good as the HMM, but delivers calibrated ε maps for hundreds of pulsars in minutes and is released openly, is already useful. A network that beats the HMM at a fixed false-alarm rate is a paper. Framed this way, the project survives a negative result. If deep learning fails gate G3, the injection framework and classical completeness maps remain publishable, and the researcher has learned something true about the limits of public data.

The strategic implication is to fight on the ground where a referee can check the work. UTMOST DR1 comes with published per-pulsar HMM limits and Bayesian noise fits, which turn an otherwise unfalsifiable ML claim into a direct comparison. Lead with that benchmark, then spend the credibility it earns on TPA and on the micro-glitch question.
