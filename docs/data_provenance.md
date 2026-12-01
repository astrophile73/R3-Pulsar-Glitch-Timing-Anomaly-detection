# Data provenance

Every input dataset, where it comes from and its licence.

**Version policy (2026-12-01):** `scripts/fetch_utmost.py` downloads the **latest** UTMOST and ATNF data. It records what it got in `data/raw/SNAPSHOT.yaml` (UTMOST commit, ATNF version, package checksum, date) and `data/raw/MANIFEST.sha256` (one SHA-256 per file); both are committed. Raw files in `data/raw/` are never edited by hand. Each study or release uses one frozen snapshot. A newer version means `--update`, a full re-run and a new Zenodo version, never a silent swap mid-study.

## 1. UTMOST first open data release (benchmark set)

| Item | Value |
|---|---|
| Source | <https://github.com/Molonglo/TimingDataRelease1> |
| Version used | Latest commit of `master`, resolved at download time. **Current snapshot:** `e6c36c26b54749d89d29c148da98f0919b3ce5a8` (2020-03-03, "Updated citation to arXiv preprint"); the repository has not changed since |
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

## 3. ATNF Pulsar Catalogue (pulsar properties and glitch labels)

| Item | Value |
|---|---|
| What it is | The ATNF Pulsar Catalogue: published parameters for every known pulsar, a glitch table, the bibliography, and the `psrcat` query program (C source). **It contains no TOAs.** Its parameters come from many papers and epochs, so they are never used as a timing model for UTMOST TOAs; the release's own `.par` files are |
| Version | **2.9.0**: first line of `psrcat.db` is `#CATALOGUE 2.9.0`. The ATNF catalogue history dates this release to 2026-10-06 (from the strategy report; to verify on the ATNF site) |
| Source | <https://www.atnf.csiro.au/research/pulsar/psrcat/downloads/psrcat_pkg.tar.gz> (always the current release). The script downloads it and extracts only the three files below. On 2026-12-01 this URL served a file identical to the copy downloaded on 2026-10-22 (same SHA-256) |
| Package SHA-256 | `psrcat_pkg.tar.gz`: `55daa29f71f344c8de4064969b5812d6cb3a9b851efae0bef004ac9d5f6740c0` (24 files) |
| Files used | `psrcat.db` (parameters), `glitch.db` (glitches), `psrcat_ref` (references). The C sources and the compiled `psrcat` binary are tools, not data |
| Destination | `data/raw/atnf/` (git-ignored); version and checksums recorded in `SNAPSHOT.yaml` and `MANIFEST.sha256` |
| Licence / terms | The package README states no licence. Users are asked to cite the catalogue paper (to verify the exact wording on the ATNF site). Not redistributed: kept out of git and out of the Zenodo record; the record gives the version and checksums instead |
| Cite | Manchester, Hobbs, Teoh & Hobbs 2005, AJ 129, 1993. For any individual value, cite its original reference as well (code in `psrcat_ref`) |

**Files and checksums of the current snapshot** (2026-12-01):

| File | Size (bytes) | Content | SHA-256 |
|---|---|---|---|
| `psrcat.db` | 10,548,603 | 4,503 pulsars | `bac32471fef3e60cfd734f1db85503a9bd0a565018cb98edff54475f87eb642f` |
| `glitch.db` | 107,601 | 626 glitches in 211 pulsars (parsed 2026-11-16 in the answer key) | `f6feaf8f502d03bba7bf7de30b66d1a2f6a522d0fc363ab44612eee6393fab0b` (same as recorded 2026-11-16) |
| `psrcat_ref` | 350,910 | Reference codes → bibliography | `a19516d7051b22813b7b3b9b91b069900786d0312fbb34544de10d9a4040f987` |

**Uses in this project**

1. **Glitch labels:** catalogued glitches inside each UTMOST pulsar's data span (Phase 1 task 1.7), which fix n for gate V5.
2. **Injection range:** catalogued Δν/ν spans about 10⁻¹¹ to 10⁻⁵. Injections are log-uniform over a fixed range, **not** sampled from the catalogue distribution, which under-counts small glitches.
3. **Pulsar properties:** ν, ν̇, characteristic age, spin-down power and surface field for Q1 (detectability vs spin properties), Q2 (glitch rate vs characteristic age) and Q4 (comparisons between pulsars with similar ν, ν̇ and age).
4. **Context:** the UTMOST sample on the P–Ṗ diagram of all 4,503 known pulsars.

**Known quirks of `glitch.db`** (found while parsing on 2026-11-16; details in the answer key's `data/external/README.md`):
- some epochs carry absolute uncertainties such as `51285.7(8.6)`;
- an undocumented `[s]` tag marks the slow glitches of B1822−09 and B1907+10, which must not be pooled with ordinary glitches;
- two entries have `*` for both sizes;
- two have unclosed uncertainty brackets;
- five pairs in the same pulsar lie within 30 d of each other and may be one event reported twice.

## 4. Later sources (not needed for Phase 1)

| Dataset | Source | Phase |
|---|---|---|
| Jodrell Bank Glitch Catalogue | <https://www.jb.man.ac.uk/pulsar/glitches.html>: scrape once, store in `data/raw/labels/`, checksum | 1 (labels) or 4 |
| MeerKAT TPA (Keith et al. 2024) | doi:10.5281/zenodo.8430591 | After the note |
| MeerKAT PTA, NANOGrav 15-yr | Out-of-domain false-alarm tests only | After the note |
