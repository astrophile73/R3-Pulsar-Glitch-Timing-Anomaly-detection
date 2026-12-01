# Data provenance

Every input dataset, where it comes from, its licence, and how it is pinned. Raw files live in `data/raw/` and are never edited. Their SHA-256 sums go in `data/raw/MANIFEST.sha256`, committed alongside them.

## 1. UTMOST first open data release (benchmark set)

| Item | Value |
|---|---|
| Source | <https://github.com/Molonglo/TimingDataRelease1> |
| Pinned commit | `e6c36c26b54749d89d29c148da98f0919b3ce5a8` (2020-03-03, "Updated citation to arXiv preprint"). This is the repository's latest commit; checked 2026-12-01 |
| Licence | MIT (repository `LICENSE`) |
| Cite | Lower et al. 2020, MNRAS 494, 228, doi:10.1093/mnras/staa615, arXiv:2002.12481. The release README asks users to cite it |
| Content at the pinned commit | 1,167 files: 304 `.par`, 304 `.tim`, 1 `.clk` (in `clock_file/`), plus 280 posterior `.csv` (222 MB) and 276 `.pdf` plots (82 MB). Pulsars sit in `pulsars/` and `extended_pulsars/` |
| What we fetch | `.par`, `.tim`, `.clk`, `README.md`, `LICENSE`: about 3.1 MB. The CSV and PDF files are not used |
| Destination | `data/raw/utmost/`, keeping the repository's own paths |
| Known traps | A `.par` file with no `UNITS` line is TCB, not TDB. TOAs are not guaranteed to be time-sorted. The release was timed with DE430. J1709−4429's glitch solution sits on a sidereal-day alias. Details are in `../rnaas_glitch_search/docs/research_plan.md` (answer key) |

## 2. Benchmark limits: Dunn et al. 2022

| Item | Value |
|---|---|
| Paper | Dunn et al. 2022, MNRAS 512, 1469, doi:10.1093/mnras/stac551, arXiv:2202.12442 |
| In hand | Table 3 (candidates), Table 4 (glitches), Table 6 (limits for the 7 glitching objects). Transcribed and checked in the answer key's `data/external/` |
| Missing | Per-pulsar 90% limits for all 282 objects. These are only in the MNRAS supplementary material, which needs a browser download or a request to the author. Needed by Phase 4 (V7), **not** by Phase 1 |

## 3. Glitch labels: ATNF Pulsar Catalogue

| Item | Value |
|---|---|
| Source | psrcat package v2.9.0, `glitch.db` at `../psrcat_tar/glitch.db` |
| SHA-256 | `f6feaf8f502d03bba7bf7de30b66d1a2f6a522d0fc363ab44612eee6393fab0b` (recorded 2026-11-16 in the answer key; re-verify on copy) |
| Cite | Manchester et al. 2005, AJ 129, 1993, plus the original reference given for each glitch |
| Use | (1) the range of injected Δν/ν; (2) catalogued glitches inside the UTMOST spans, for V5 |

## 4. Later sources (not needed for Phase 1)

| Dataset | Source | Phase |
|---|---|---|
| Jodrell Bank Glitch Catalogue | <https://www.jb.man.ac.uk/pulsar/glitches.html>: scrape once, store in `data/raw/labels/`, checksum | 1 (labels) or 4 |
| MeerKAT TPA (Keith et al. 2024) | doi:10.5281/zenodo.8430591 | After the note |
| MeerKAT PTA, NANOGrav 15-yr | Out-of-domain false-alarm tests only | After the note |
