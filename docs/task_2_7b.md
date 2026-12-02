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
