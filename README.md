# R3: Pulsar glitch and timing-anomaly detection

**How small a pulsar glitch can public timing data reveal, and can a neural detector trained on simulations measure that limit reliably?**

> **Status (2026-12-01): planning complete, Phase 1 (data) starting; no results yet.** This repository holds the research plan, literature review and decision log. No detector exists yet, and nothing here should be cited as a result. Each validated stage will be released on GitHub and archived on Zenodo with a DOI.

## Background

A pulsar is a rotating neutron star whose radio pulses arrive with clock-like regularity. A **glitch** is a sudden spin-up, Δν/ν ≈ 10⁻¹¹ to 10⁻⁵, believed to come from angular momentum moving from the star's superfluid interior to its crust. In timing residuals (measured minus predicted pulse arrival times), a glitch appears as a change of slope beginning at the glitch epoch.

Large glitches are easy to see. Small ones are buried in **timing noise**, the red-noise wander that most young pulsars show. Several open questions about neutron-star interiors depend on the small end: whether glitches have a minimum size, how glitch rates scale across the population, and whether timing noise hides unresolved step-like events. These questions are limited less by missing detections than by the **detection probability (completeness)** of each pulsar's data, which has rarely been measured uniformly.

## Aim

Measure the **per-pulsar glitch detectability**, meaning the smallest Δν/ν detectable with 90% probability at a calibrated false-alarm rate, across the UTMOST open timing data release (Lower et al. 2020). This is done with a one-dimensional neural detector trained on simulated glitches injected into each pulsar's own observing cadence and noise. The detector is benchmarked against the hidden Markov model (HMM) upper limits of Dunn et al. (2022) on the same data.

## Objectives

1. Rebuild the timing residuals for the UTMOST DR1 pulsars with PINT and validate them against the published values.
2. Build a fast glitch simulator and verify it against PINT's own glitch model.
3. Build a classical baseline: a matched filter that uses each pulsar's red-noise model.
4. Train a gap-centred 1D convolutional detector on simulations only, split by pulsar.
5. Calibrate false-alarm rates on independent noise-only simulations, including steep red noise, spin-down switching, anti-glitches and outlier TOAs.
6. Measure completeness per pulsar, compare it with the classical baseline and the HMM, and test recovery of the catalogued glitches.
7. Release code, trained weights, completeness tables and null distributions on Zenodo; write a Research Note of the AAS.

## Research questions

### Machine-learning questions

| # | Question | How it is tested |
|---|---|---|
| ML1 | Can a detector trained only on simulations reach HMM-level 90% completeness at the **same** false-alarm rate, detection definition and injected noise model? | Per-pulsar ratio to the classical baseline and to the HMM limits, reported whatever it shows |
| ML2 | Are its false-alarm rates calibrated, so that the measured rate matches the nominal rate on noise it was not trained on? | Empirical rate vs nominal on independent nulls, within the binomial 95% interval |
| ML3 | Does simulation-trained performance transfer to real data? | Injections into real glitch-free residuals vs pure simulation (≤ 0.2 dex); a domain classifier (AUC ≤ 0.6); recovery of catalogued glitches |
| ML4 | Are the results stable and reproducible, and what does the network add beyond a matched filter? | 90% threshold spread across ≥ 5 seeds (≤ 0.1 dex); clean-clone rerun; ablations of inputs and window length |

### Astrophysical questions

| # | Question | Scope |
|---|---|---|
| Q1 | What is the smallest glitch detectable in each pulsar, and how does that limit scale with timing-noise strength, cadence and the largest data gap? | Research Note |
| Q2 | Given what each pulsar *could* have revealed, is the number of glitches seen in UTMOST DR1 consistent with the population glitch-rate law (Millhouse et al. 2022)? Do the non-detections sharpen it? | Later paper |
| Q3 | In the quietest pulsars, can a size distribution that continues below the catalogued glitch sizes be ruled out? This is the minimum-size question (Espinoza et al. 2014; Janssen & Stappers 2006), tested across a population. | Later paper |
| Q4 | Is timing noise a stationary Gaussian process, or does it contain excess step-like events? Are such events sign-symmetric (noise) or biased to spin-ups (unresolved glitches)? | Later paper |

Machine learning is the instrument here, not the result. A classical baseline that matches or beats the network is a valid and reportable outcome.

## Data

| Role | Source | Access |
|---|---|---|
| Benchmark set | UTMOST DR1: 300 pulsars, 1.0–4.8 yr (Lower et al. 2020, MNRAS 494, 228) | [github.com/Molonglo/TimingDataRelease1](https://github.com/Molonglo/TimingDataRelease1) |
| Benchmark limits | Dunn et al. 2022, MNRAS 512, 1469 ([arXiv:2202.12442](https://arxiv.org/abs/2202.12442)) | Paper tables and supplementary material |
| Glitch labels | ATNF Pulsar Catalogue glitch table (Manchester et al. 2005); Jodrell Bank Glitch Catalogue | psrcat package; [jb.man.ac.uk/pulsar/glitches.html](https://www.jb.man.ac.uk/pulsar/glitches.html) |
| Later application | MeerKAT Thousand-Pulsar-Array (Keith et al. 2024) | [doi:10.5281/zenodo.8430591](https://doi.org/10.5281/zenodo.8430591) |

Raw data are not stored here. They are fetched by script at a pinned commit and checked against `data/raw/MANIFEST.sha256`.

## Method rules

These were fixed before any detector output existed. Gate targets and their history are in [`docs/decisions.md`](docs/decisions.md).

- **Split by pulsar, never by time.** A frozen test set is run once, at the end.
- **No interpolation across data gaps and no per-series min–max scaling.** Residuals are normalised by each pulsar's median TOA uncertainty.
- **Thresholds come from null distributions.** False alarms are reported per pulsar and per pulsar-year, never as balanced-class accuracy.
- **Every candidate glitch** needs vetoes and an independent phase-coherent timing fit, and is reported as a candidate with a false-alarm probability.
- **Failed approaches are recorded** and reported.

## Repository contents

| Path | Contents |
|---|---|
| [`docs/plan_draft.md`](docs/plan_draft.md) | Research questions, phases and gates |
| [`docs/literature_review.md`](docs/literature_review.md) | Literature review and novelty check |
| [`docs/decisions.md`](docs/decisions.md) | Dated decision log |
| [`docs/validation_gates.md`](docs/validation_gates.md) | Validation and phase gates, fixed before any results |
| [`docs/data_provenance.md`](docs/data_provenance.md) | Data sources, pinned commits, licences |
| [`docs/phase_details.md`](docs/phase_details.md) | Every phase and sub-task, three lines each |
| [`docs/phase1_tasks.md`](docs/phase1_tasks.md) | Phase 1 task list and acceptance criteria |
| `Pulsar glitch timing noise ML.md` | Initial strategy report; known errors are corrected in the decision log |

Code: `src/psrglitch/` (package), `configs/` (all tunables), `scripts/`, `tests/`. Planned: `notebooks/`, `runs/`, `reports/figures/`.

## Environment

Linux or WSL2. Python 3.14, PINT (`pint-pulsar`) 1.1.8, PyTorch, Astropy, NumPy. PINT needs 80-bit `numpy.longdouble`, so native Apple Silicon builds are not supported.

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
pytest -q
```

## Status and roadmap

| Phase | Goal | State |
|---|---|---|
| 0 | Literature review, novelty check, questions and gates frozen | Done (ADS query outstanding) |
| 1 | Data ingestion and residual validation | In progress |
| 2 | Simulator and classical baseline | Planned |
| 3 | Detector training on simulations | Planned |
| 4 | Real-data validation and the single test run | Planned |
| 5 | Zenodo release and Research Note | Planned |

## Citation and licence

Not yet citable. A Zenodo DOI will be added at the first release. The code is released under the [MIT License](LICENSE). If you use the data, cite the dataset papers listed above; the UTMOST data release carries its own MIT licence.

## Use of AI tools

Claude Code (Anthropic) is used as an assistant for literature searching, planning documents, code review and repository infrastructure. The author writes the analysis code and the research note, checks every number, figure and reference, and is responsible for all content. AI tools are not authors of this work.
