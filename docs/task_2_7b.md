# Task 2.7b: Dunn et al.'s HMM on our simulations

## Purpose

1. **Test G2 part 2's purpose like-for-like.** If Dunn's own HMM, run on *our* simulated datasets, reproduces their published Table 6 limits, then our simulations behave like theirs and our simulator and noise model are vindicated.
2. **Measure the HMM against our GLS baseline on identical data.** This is condition (i) from 2026-12-02: no HMM claim before it is done.

## Pass rule (fixed 2026-12-02, before any HMM run)

- **The rule:** for every shared pulsar (J1257−1027, J1452−6036, J1703−4851, J1731−4744, J1740−3015), the HMM's 90% limit on our simulations must lie within a factor 3 of Dunn's Table 6 value.
- **How the limit is found:** Pd(Δν) on a 9-point grid from 0.1× to 10× Dunn's limit, 100 datasets per size, interpolated at 0.9.
- **What counts as a detection:** K > K_th = 10^0.5 *in the injected gap*, as in Dunn et al.
- **This is a revised form of G2 part 2, labelled post hoc:** it tests the gate's stated purpose, not its original wording.
- **Also reported:** the HMM's empirical false-alarm rate on 200 noise-only datasets per pulsar at K_th, against the nominal ~1%; and the HMM's limits against our baseline's, on identical datasets.

## Dunn et al.'s HMM settings (their §3.3 and Table 2, verified against the PDF)

| Parameter | Value |
|---|---|
| Frequency deviation range | [−3, 3]×10⁻⁷ Hz, all pulsars |
| Frequency bin η_f | **4.0×10⁻¹⁰ Hz, all pulsars** ("a trade-off between sensitivity and computational cost") |
| ḟ deviation range | [max(0.1 ḟ_LS, −10⁻¹⁴), min(−0.1 ḟ_LS, 10⁻¹⁴)] Hz/s |
| ḟ bin η_ḟ | (ḟ₊ − ḟ₋)/11 |
| Timing-noise strength σ | max(10⁻²¹, η_ḟ ⟨x_n⟩^(−1/2)) Hz s^(−3/2): set by the grid, not fitted |
| Threshold K_th | 10^0.5 |
| Injections | 100 synthetic datasets per size; noise at the UTMOST-release level; epoch uniform between the 2nd and second-to-last TOA |

## Hypotheses to test (inferences from the settings, not results)

1. **A frequency-grid floor.** η_f = 4×10⁻¹⁰ Hz is Δν/ν = η_f/f, which is 2.5×10⁻¹⁰ for J1257−1027 (f = 1.62 Hz). Our baseline's limit there, 4.7×10⁻¹¹, is below one grid step. The HMM cannot resolve such a jump by construction.
2. **The noise strength is set by spin-down.** σ grows with |ḟ_LS| rather than with the measured red noise. Where it exceeds the real noise (fast spin-down pulsars such as J1731−4744), sensitivity is lost.

## Status (2026-12-02)

- **Simulated inputs:** `scripts/make_hmm_sims.py` writes `data/interim/hmm_sims/<PSR>/{null,s0..s8}/` (5,500 `.tim` files plus the glitch-free `.par` used); truth table `results/phase2/hmm_sims_truth.csv`. Each realisation is our published-noise draw plus a glitch, added to noise-free PINT TOAs from the timing model **with its catalogued glitches removed**.
- **Defect fixed (first generation):** the noise-free TOAs were made from the full `.par`, so every dataset contained the pulsar's real glitch (J1257 3.2×10⁻⁹ … J1731 3.1×10⁻⁶). Found because a J1257 null gave ln K = 22 at the gap of the catalogued glitch. The earlier 1.5 µs PINT check could not see it (same model on both sides). Regenerated with the same seeds; no injection result had been analysed.
- **HMM installed and validated** (`~/miniforge3/envs/hmm`: Python 3.11, libstempo 2.5.1, Octave 10.3, `ldunn/glitch_hmm` at commit 3e3b80c):
  - the repository demo on real J1452−6036 finds the known glitch in gap MJD 58599.61–58603.60 (max ln K = 887);
  - on the real extended J1257−1027 data, Dunn's Table 2 settings give **ln K = 16.38** in gap MJD 58641.4–58660.4; Dunn et al. 2022 report **16.4** at MJD 58650 ± 16. On the standard release (ends before the glitch) max ln K = −3.5. So Dunn used the extended release, as our pipeline does.
- **Runner:** `scripts/hmm/run_hmm_stage1.py` (inputs as the repository's `run_hmm.py`, then the first detection stage in Octave via `stage1_bf.m`); `scripts/hmm/run_injections.py` (parallel, resumable; injections scored at the injected gap only, 20 nulls per pulsar over all gaps); `scripts/hmm_analysis.py` (pass rule, null FAP, HMM vs baseline on the same datasets).
- **Gap convention:** 0-based HMM gap k lies between sorted TOAs k and k+1, the same as our `gap_index`; the MATLAB index is k+1.

## Installation (author runs; user space, no admin rights; the project environment is untouched)

```bash
# 1. Miniforge (conda) into the home folder
cd ~ && curl -L -O https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
bash Miniforge3-Linux-x86_64.sh -b -p ~/miniforge3

# 2. A separate environment for the HMM: Python 3.11, libstempo (bundles tempo2), GNU Octave
~/miniforge3/bin/conda create -y -n hmm -c conda-forge python=3.11 libstempo tempo2 octave numpy scipy matplotlib

# 3. The HMM code, outside the project repository
mkdir -p ~/astro_projects/radio/r3/external && cd ~/astro_projects/radio/r3/external
git clone https://github.com/ldunn/glitch_hmm.git
~/miniforge3/envs/hmm/bin/pip install ./glitch_hmm/pulsar_hmm

# 4. Quick checks
~/miniforge3/envs/hmm/bin/python -c "import libstempo, pulsar_hmm; print('libstempo', libstempo.__version__)"
~/miniforge3/envs/hmm/bin/octave --version | head -1
```

**After installation (assistant):**
1. (Done differently: the local copy is left unpatched; `scripts/hmm/run_hmm_stage1.py` prepares the inputs as `run_hmm.py` does and calls Octave itself.)
2. Run the repository's J1452−6036 demo, and reproduce a published Dunn result on real data (the HMM detection of J1452−6036's glitch, Table 4).
3. Only then run the 5,500 simulated datasets and evaluate the pass rule.


**Environment fixes found during set-up (needed to reproduce):**
1. `scikit-image` is also required (`conda install -n hmm -c conda-forge scikit-image`).
2. Set `TEMPO2=~/miniforge3/envs/hmm/share/tempo2` (libstempo's "Can't find T2runtime") and `OCTAVE_HOME=~/miniforge3/envs/hmm` (Octave's "'fileread' undefined"); `conda activate hmm` sets both, and the runner sets `OCTAVE_HOME` itself.
3. Two MATLAB-compatibility shims in `scripts/hmm/octave_compat/`; Dunn's code is not modified:
   - `im2col.m`: the one `'sliding'` call the HMM uses (MATLAB Image Toolbox; absent in Octave).
   - `besseli.m`: Octave returns a complex infinity when I₀(κ) overflows (κ ≳ 700); MATLAB returns real +Inf, which Dunn's overflow guard tests for. Without the shim every pulsar with κ > 700 (J1257−1027) fails. Identical to Octave's own values below overflow.

**Risk (resolved by the shims above):** the core is MATLAB code, and whether it runs unchanged under Octave is untested. If it does not, the options are MATLAB access, or porting the failing parts.

## Result (2026-12-03)

Run: 4,500 injection datasets (5 pulsars × 9 sizes × 100) scored at the injected gap, plus 100 noise-only datasets scanned over all gaps. Octave produced 390 datasets and the validated GPU port 4,210; the two engines agree exactly (`docs/decisions.md`, 2026-12-03). Outputs: `results/phase2/hmm_vs_dunn.{txt,csv}`, `reports/figures/phase2_hmm_vs_baseline.png`, regenerated by `scripts/hmm_analysis.py`.

| Pulsar | Table 6 | HMM limit on our simulations [16–84%] | HMM / Table 6 | Within 3× | GLS baseline, same datasets | HMM / baseline | HMM null false alarms |
|---|---|---|---|---|---|---|---|
| J1257−1027 | 1.2e-9 | 5.3e-9 [5.0–5.6] | 4.41 | no | 4.5e-11 | 118 | 0/20 |
| J1452−6036 | 1.4e-8 | 1.55e-8 [1.39–1.74] | 1.11 | yes | 1.86e-9 | 8.3 | 1/20 |
| J1703−4851 | 1.2e-8 | 1.2e-7 [3.3e-8–1.15e-7] | 10.0 | no | 3.6e-10 | 331 | 0/20 |
| J1731−4744 | 6.2e-8 | 7.5e-8 [6.5–8.3] | 1.21 | yes | 1.47e-9 | 51 | 0/20 |
| J1740−3015 | 4.1e-8 | 3.6e-8 [3.4–3.7] | 0.88 | yes | 2.9e-9 | 12.4 | 1/20 |

**Pass rule (fixed before the run): FAIL.** Three pulsars agree with Table 6 to within 25%; J1257−1027 (4.4×) and J1703−4851 (10×, Pd plateaus at 0.84–0.90 from 2× upwards) do not. In both failures the HMM is *less* sensitive on our simulations than Dunn et al. published, not more.

**What the run does establish (on simulated data with the published noise models):**
- On identical datasets, with the same detection definition (injected gap), the GLS baseline's 90% limit is 8–330× below the HMM's. The baseline's advantage is not an artefact of easy simulations: where our simulations reproduce Dunn's limits the gap is 8–51×, and where they do not, the HMM does worse than published, not better.
- False-alarm rates are comparable: the HMM fires on 2 of 100 noise-only datasets at K_th (95% upper limit 25% per pulsar from 20); the baseline is calibrated to 1% per pulsar.
- The HMM keeps detecting large glitches (Pd → 1 at 10×), where the baseline loses them once the residuals wrap. The two methods are complementary at the top of the size range.

**Post-hoc diagnostics** (`scripts/hmm_posthoc.py`, `results/phase2/hmm_posthoc.txt`; defined after the result, verdict unchanged):
- Almost all large-glitch misses fall in one long early gap: J1703 gap 1 (222 d, 54 of 57 misses); J1257 gaps 5 and 4 (336 d and 130 d, 47 of 56).
- Dunn et al.'s public upper-limit code (`hmm_wrapper/do_ul_sigmoid_fit.py`, `do_matlab_analysis_ul.m`) differs from our reading of their App. B: (i) epochs uniform in time from the **3rd** TOA, (ii) a detection counts in the injected gap **or either neighbour**, (iii) noise from libstempo `add_efac`/`add_rednoise` and an F0/F1 refit before the HMM, (iv) a sigmoid fit for the limit. That code may postdate the 2022 analysis (the paper describes bisection).
- With epochs from the 3rd TOA (exact conditioning of our injections), J1703 becomes 1.23× of Table 6; the others are unchanged (J1257 4.45×). J1257 remains unexplained; (ii)–(iii) are untested.

## Follow-up (option B, pre-registered 2026-12-03 13:55 IST before any code or run)

Changes from the first run, and nothing else: injection epochs uniform in time from the **3rd** TOA, and a detection counts in gap **g−1, g or g+1**, both as in Dunn et al.'s public upper-limit code. 4,500 fresh datasets (seed 20261203), GPU engine; every dataset has finite ln K at all three gaps. `scripts/hmm_followup.py` → `results/phase2/hmm_followup.txt`.

| Pulsar | Table 6 | First run HMM/T6 | Follow-up HMM limit [16–84%] | HMM/T6 | Within 3× | Null false alarms, any 3-gap window |
|---|---|---|---|---|---|---|
| J1257−1027 | 1.2e-9 | 4.41 | 3.27e-9 [3.19–3.34] | 2.73 | yes | 0/20 |
| J1452−6036 | 1.4e-8 | 1.11 | 1.31e-8 [1.29–1.33] | 0.94 | yes | 1/20 |
| J1703−4851 | 1.2e-8 | 10.0 | 1.04e-8 [1.01–1.07] | 0.87 | yes | 0/20 |
| J1731−4744 | 6.2e-8 | 1.21 | 5.28e-8 [5.04–5.48] | 0.85 | yes | 0/20 |
| J1740−3015 | 4.1e-8 | 0.88 | 2.92e-8 [2.63–3.12] | 0.71 | yes | 1/20 |

**Follow-up rule: PASS.** The first run's pre-registered result remains a FAIL; the follow-up explains it.

**Reading:**
- Two protocol details, which our reading of Dunn et al.'s App. B missed and their public code contains, account for the failures. J1703 moves from 10× to 0.87×; J1257 from 4.4× to 2.7×. J1257 passes, but narrowly; its remaining factor may come from the untested differences (libstempo noise injection, the F0/F1 refit, the sigmoid estimator).
- With Dunn's protocol, our simulations reproduce their published HMM limits within 3× for all five shared pulsars, four of them within 30%. Our simulator and published-noise realisations behave like theirs, which was the purpose of the revised G2 part 2.
- Uncertain: whether the public code is exactly what produced the 2022 Table 6 (the paper describes a bisection rather than a sigmoid fit).
- The like-for-like HMM-versus-baseline comparison (same epochs, same detection definition) is the first run's: the baseline's limit is 8–330× below the HMM's. The upper end (J1703) is inflated by the HMM's plateau from the early long gap; a comparison on epochs from the 3rd TOA for both methods is the fair version for the note (next step).
