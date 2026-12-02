# Phase 1: know your data

**Goal:** a validated set of post-fit residuals for every isolated UTMOST DR1 pulsar, a description of the sample, and a frozen test split.

**Gate G1:** PINT RMS within 5% of the published `TRES` for ≥ 95% of the pulsars loaded; at least 3 of the outliers explained; test split frozen.

**Time:** about 2–3 weeks at 10 h/week (estimate).

**Who:** you write the code. I review it, write tests and infrastructure, and help when you're stuck. `../rnaas_glitch_search/` is the answer key: compare your numbers with it *after* you have them, never before.

## Tasks

| # | Task | Output | Done when |
|---|---|---|---|
| 1.1 | **Fetch the data.** `scripts/fetch_utmost.py` downloads the latest UTMOST `.par`/`.tim`/`.clk` files and the latest ATNF package, and records the snapshot (`SNAPSHOT.yaml`, `MANIFEST.sha256`) | Data in `data/raw/`; snapshot and manifest committed | Re-running changes nothing; `sha256sum -c MANIFEST.sha256` passes |
| 1.2 | **Load one pulsar.** In `src/psrglitch/io.py`, write `load_pulsar(par, tim)` returning PINT model + TOAs, **sorted by time**, with the TCB/TDB rule applied (no `UNITS` line → TCB) | Works on J1731−4744 and one pulsar without a `UNITS` line | Unit test on both passes |
| 1.3 | **Fit and residuals.** `fit_residuals(model, toas)`: weighted fit of the free parameters; return times, residuals and errors (in seconds), plus post-fit RMS and reduced χ² | A table row per pulsar | Agrees with the answer key on 4 pulsars, to rounding |
| 1.4 | **Whole sample.** A script that runs 1.2–1.3 on every pulsar, separates binaries, and writes `data/interim/residuals/*.npz` plus `data/interim/summary.csv` | One row per pulsar: N_TOA, span, median σ_TOA, RMS, `TRES`, reduced χ², max gap, has red noise, n glitch terms | **G1 metric:** fraction within 5% of `TRES` |
| 1.5 | **Explain outliers.** For at least 3 pulsars outside 5%, find the cause | A short note per pulsar in `docs/` | Each cause backed by a plot or a number |
| 1.6 | **Explore the sample.** `notebooks/01-sample.ipynb`: distributions of span, cadence, largest gap, σ_TOA, red-noise amplitude | Figures in `reports/figures/` | Each figure regenerates with one command |
| 1.7 | **Cross-match glitches.** Catalogued glitches (ATNF) falling inside each pulsar's span; find the 3rd known glitch the HMM missed (start with the 3 new glitches in Lower et al. 2020) | `data/interim/glitches_in_span.csv` | Matches the 12 known DR1 glitches, or the mismatch is explained |
| 1.8 | **Freeze the split.** About 20% test, stratified by red noise and cadence; decide where the 7 known-glitch pulsars go; K = 5 folds on the rest | `data/processed/splits/test_pulsars.txt` committed | Decision logged; file never edited again |

## Before you write 1.2: three things to settle in your own words

1. Why must TOAs be sorted before anything else? (Your first notebook has the answer.)
2. Why does a missing `UNITS` line matter, and what would the residuals look like if you got it wrong? (The answer key's 2026-10-30 lab notebook entry has the story; read it afterwards.)
3. Why do we fit before computing residuals? (Your first notebook again: 1091 µs pre-fit vs 21 µs post-fit.)

## Rules that apply from the first line of code

- Run Python from the project environment (`../pulsar_env/bin/python`, by absolute path to avoid a harmless `sys.prefix` warning).
- Nothing in `data/raw/` is ever edited by hand or by code after download.
- Every number that goes into a document must trace to a script and its output file.
- Tests (`pytest -q`) pass before every commit.
- Commit messages take the form `area: what and why`.

## Progress

| Task | Date | Result |
|---|---|---|
| 1.1 | 2026-12-01 | Done. `scripts/fetch_utmost.py`: 611 UTMOST files (304 `.par`, 304 `.tim`, 1 `.clk`, README, LICENSE) at `e6c36c2`, each checked against its git blob hash; 3 ATNF files checked against SHA-256; manifest of 614 files passes `sha256sum -c`. A re-run downloads nothing and leaves the manifest unchanged. All 611 UTMOST files are byte-identical to the answer key's copy |
| 1.1 (revised) | 2026-12-01 | Simplified to "download latest, record what you got". Hand-maintained hashes and the pinned commit were removed from the config. `--update` refreshes the data, and a plain run only reports whether a newer version exists upstream. The new snapshot is byte-identical to the first download (same 614-file manifest) |
| 1.2 | 2026-12-01 | Done. `src/psrglitch/io.py`: `load_pulsar` (TCB made explicit, TOAs sorted, pulse numbers by tempo2's rule, duplicate `NE_SW` removed) and `read_par_info` |
| 1.3 | 2026-12-01 | Done. `fit_residuals` (WLS, red-noise component dropped, release pulse numbers kept) and `published_rms` (the G1 check). Tests: published-model RMS = `TRES` within 0.1% for TDB, TCB and TCB+glitch pulsars |
| 1.4 | 2026-12-01 | Done. `scripts/build_residuals.py`: 300 + 4 extended files; 294 load, 6 binaries fail on PINT model support. **G1: 278/283 isolated pulsars within 5% of `TRES` (98.2%): PASS** (`results/phase1/g1.txt`) |
| 1.5 | 2026-12-01 | Done. `docs/phase1_outliers.md`: all 5 remaining outliers explained (stale `.par` statistics in 4; invalid `CHI2R` in J1825−0935); 3 loader corrections documented |
| 1.6 | 2026-12-01 | Done. `scripts/plot_sample.py` → `reports/figures/phase1_sample.png`, `phase1_ppdot.png`, `results/phase1/sample_stats.txt` |
| 1.7 | 2026-12-01 | Done. `scripts/crossmatch_glitches.py`, `docs/phase1_glitches.md`: all 12 known DR1 glitches recovered; the 3rd HMM miss is Vela MJD 56922 (0.39×10⁻⁹); 8 more catalogued small glitches inside spans; J1740−3015's third glitch has 3 conflicting epochs (open) |
| 1.8 | 2026-12-02 | Done (frozen on commit). `scripts/make_split.py`, `configs/split.yaml` → `data/processed/splits/test_pulsars.txt` (57) and `assignments.csv`; balance in `results/phase1/split_balance.txt`. Known-glitch and other development-only pulsars (18) never in test. The script refuses to overwrite the frozen file. **Phase 1 complete; G1 passed** |
