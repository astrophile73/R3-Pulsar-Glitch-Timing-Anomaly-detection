# Phase 2, task 2.5: classical baseline

**Code:** `src/psrglitch/baseline.py`, tested in `tests/test_baseline.py`.

**Check:** `scripts/baseline_check.py`, giving `results/phase2/baseline_check.csv` and `.txt`. It uses **development pulsars only**: choosing the baseline's design is model selection, and no realisation from a test pulsar may enter it (2026-12-02).

## The method

The baseline is a generalised-least-squares (GLS) test for a frequency step in each TOA gap. It uses the pulsar's full noise covariance from the published model (white EFAC/EQUAD plus power-law red noise, `psrglitch.noise`), with the timing-model span removed by GLS projection.

**Per gap k (gaps 1 … N−3, as for the injected epochs):**
- **Glitch model.** A *phase-continuous* frequency step, β·[−(t − t_k)₊ − τ·H(t − t_k)].
  - t_k is the gap mid-point.
  - τ = t_k − t_g is the offset of the true epoch inside the gap, fitted within |τ| ≤ L_k/2.
  - This encodes the physics: a real glitch has no phase jump at its epoch.
  - It gives z_k, the signed significance of β (positive for a spin-up, negative for an anti-glitch), and χ²_g,k.
- **Jump model.** A pure step, η·H(t − t_k), covering a JUMP or DM step. It gives χ²_j,k.

**Event level:**
- The best glitch gap is the one maximising χ²_g.
- The realisation counts as glitch-like only if the glitch model beats the best jump model anywhere (max χ²_g ≥ max χ²_j). Otherwise it is vetoed as a jump.

**Detection, as in Dunn et al. 2022:** the glitch z *at the injected gap* exceeds the threshold, and the glitch model wins globally. Thresholds come from noise-only simulations per pulsar in task 2.6. The ±1-gap and in-days localisation are reported as secondary numbers.

**Excluded gaps.** At the gap of a glitch the timing model already fits (GLPH/GLF0/GLF1 free), a new glitch is unidentifiable, because the templates lie in the fitted span. This affects 7 gaps in J1452−6036, J1731−4744 and J1740−3015.
**Consequence for gate V5:** to test recovery of real known glitches, their terms must first be stripped from the timing model, keeping the pulse numbers from the full model.

## How the design was chosen (on a toy pulsar, before any real-data use)

| Version | Detection at injected gap (1% FAP, white noise): 3σ / 4σ / 5σ | False alarms on 5–50σ JUMPs | Exact-gap localisation at 15σ |
|---|---|---|---|
| Free jump term (no phase continuity) | 36% / 74% / 96% | 100% (max over gaps) | 30% |
| Phase-continuous, no veto | 58% / 88% / 99% | 100% | 56% |
| **Phase-continuous + global jump veto (adopted)** | 46% / 72% / 86% | **0.0%** | 56% |

Detection rates in the table are in units of σ for the free-jump error on Δν/ν.

**What the table shows:**
1. **Without phase continuity,** the test throws away the information that pins a glitch to its gap.
2. **Without a global veto,** some neighbouring gap's glitch template fits the sawtooth a JUMP leaves after the fit. Almost every large JUMP then raises a false alarm.
3. **The veto costs some power at low signal.** Noise sometimes makes a jump look better than a weak glitch. It is the only version that is robust to jumps.

## Results on 221 development pulsars (400 realisations per check)

| Check | Result |
|---|---|
| (a) GLS numerics: free-jump z on noise-only simulations should be N(0, 1) | Std 0.957–1.047 (median 0.999); chance scale 1/√(2n) = 0.035; none beyond 3× (0.6 expected) |
| (b) Clear glitches (15σ, anywhere inside a random gap) detected at the injected gap | Median **100%**, worst pulsar 95.8% |
| (b) Localisation | Within 30 d of the true epoch: median 95%, worst 70.5%. Within ±1 gap: median 84%, worst 38% (pulsars with several TOAs per day, where ±1 gap is hours, so days are the right measure) |
| (c) JUMPs of 5–50σ where the glitch model wins | Median **1.3%**; worst J0742−2822 32% (EFAC 21, strong red noise), J1803−2137 15% (52 TOAs), J1757−2421 12% (66 TOAs) |
| (d) Coverage and speed | 22,015 gaps tested, 7 excluded; set-up ≤ 0.31 s per pulsar; all checks in 9 s |

**Limitations, stated:**
- **Jump confusion depends on the pulsar.** It is worst with few TOAs or strong noise. The per-pulsar rate is in the CSV, and the Phase 4 vetoes (bracketing-TOA removal and an independent PINT fit) are the second line of defence.
- **The baseline has not been run on real data.** That waits until thresholds are fixed in task 2.6, so that no threshold can be chosen after seeing real results.
