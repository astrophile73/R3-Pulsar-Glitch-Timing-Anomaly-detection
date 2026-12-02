# Phase 1, task 1.7: catalogued glitches inside the UTMOST spans

**Source:** `results/phase1/glitches_in_span.csv`, from `scripts/crossmatch_glitches.py` (2026-12-01). Inputs: ATNF 2.9.0 `glitch.db` and the TOA spans of the residuals from task 1.4.

## The 12 known DR1 glitches, all identified

Lower et al. (2020) report 12 glitches in 7 pulsars in DR1. Dunn et al. (2022) detected 9 of them with the HMM. The cross-match recovers all 12, using the `extended_pulsars/` versions for J0835−4510, J1257−1027, J1452−6036 and J1703−4851 (the glitches in the last three lie *only* in the extended spans):

| # | Pulsar | Epoch (ATNF) | Δν/ν (10⁻⁹) | TOA gap (d) | HMM (Dunn 2022) |
|---|---|---|---|---|---|
| 1 | J0835−4510 | 56922.0 | **0.39** | 56921.9–56922.9 (1.0) | **missed** |
| 2 | J0835−4510 | 57734.5 | 1439.8 | 57728.7–57734.6 (5.9) | detected |
| 3 | J0835−4510 | 58515.6 | 2501.2 | 58513.6–58524.6 (11.0) | detected |
| 4 | J1257−1027 | 58649.3 | 3.2 | 58641.4–58660.4 (18.9) | detected |
| 5 | J1452−6036 | 58600.3 | 270.6 | 58599.6–58603.6 (4.0) | detected |
| 6 | J1703−4851 | 58543.1 | 19.0 | 58521.9–58563.8 (41.9) | detected |
| 7 | J1709−4429 | 58178.0 | 2432.8 | 58172.9–58184.8 (12.0) | detected |
| 8 | J1731−4744 | 57978.2 | 3147.9 | 57965.5–58005.3 (39.9) | detected |
| 9 | J1740−3015 | 57296.5 | **1.30** | 57295.5–57302.3 (6.9) | **missed** |
| 10 | J1740−3015 | 57346.0 | **1.94** | 57339.2–57362.2 (23.0) | **missed** |
| 11 | J1740−3015 | 57499.4 † | 227.3 | 57496.9–57505.7 (8.9) | detected |
| 12 | J1740−3015 | 58232.4 | 838.7 | 58229.7–58243.7 (14.0) | detected |

**The third glitch the HMM missed is Vela's MJD 56922 glitch**, Δν/ν = 0.39×10⁻⁹ (jbb+15, which is UTMOST's own early report). It lies well inside the data (first TOA MJD 56666.6), and it is about 17 times smaller than the HMM's 90% limit for Vela (6.7×10⁻⁹, Dunn et al. Table 6). Missing it is therefore expected, not a failure. *(Fact: catalogue and span. Inference: the 12-glitch accounting, which matches Lower et al.'s count.)*

**† J1740−3015's third glitch has three different epochs.** The release `.par` gives MJD 57468.5 (`GLEP_3`), Dunn et al. 57476 ± 17, and ATNF (jbb+16) 57499.4. These fall in different TOA gaps. **Decided 2026-12-02:** for V5, a detection counts in any gap overlapping the epoch window MJD 57459–57499.4 (all three sources with their uncertainties); the same rule applies to every catalogued glitch. See `decisions.md`.

## Eight more catalogued glitches inside the `pulsars/` spans

These are not among Lower et al.'s 12. All are small. Most were reported later, by Jodrell Bank (Basu et al. 2022, `bsa+22`) and Parkes (Lower et al. 2021, `ljd+21`):

| Pulsar | Epoch | Δν/ν (10⁻⁹) | TOA gap (d) | Ref |
|---|---|---|---|---|
| J0820−1350 | 58063.0 | 0.082 | 62.8 | bsa+22 |
| J1705−1906 | 57954.0 | 0.18 | 71.8 | bsa+22 |
| J1825−0935 | 58025.0 | 4.08 | 128.7 | lws+22 |
| J1825−0935 | 58474.5 | 7.2 | 72.8 | lws+22 |
| J1835−1020 | 57589.5 | 3.26 | 14.9 | bsa+22 |
| J1845−0743 | 57939.0 | 0.04 | 22.9 | bsa+22 |
| J1847−0402 | 58244.0 | 0.16 | 3.0 | ljd+21 |
| J2346−0609 | 57495.0 | 0.55 | 108.5 | bsa+22 |

**Why this matters:**
1. **V5's n is larger than "12".** Gate V5 counts every catalogued glitch inside a span that is above that pulsar's 90% threshold. These 8 enter the count if their pulsar's threshold falls below their size. Most are far below typical limits (≈ 10⁻⁸), so likely only the J1825−0935 and J1835−1020 events can qualify. *(Inference; settled once thresholds exist.)*
2. **They are real small glitches in public data that no automated search on DR1 reported**, which makes them natural test cases for Q3/Q4. The two J1825−0935 events may be among the "glitch-like events" Lower et al. (2020) describe in this pulsar. *(To check against that paper.)*
3. **Some lie in long gaps** (J1825−0935: 128.7 d; J2346−0609: 108.5 d). Their epochs are poorly constrained, which limits any epoch-based scoring.

## Version decision (approved 2026-12-02)

For the glitch sample, use the `extended_pulsars/` versions of J1257−1027, J1452−6036 and J1703−4851. They contain the glitch, and they reproduce `TRES` exactly. For **Vela**, the extended version contains glitch 3 but reproduces its `TRES` only to a ratio of 0.56, while the `pulsars/` version matches. Re-check the extended Vela solution before relying on it. **Approved:** extended versions for J1257, J1452 and J1703; Vela stays on `pulsars/` until re-checked, which leaves its MJD 58515.6 glitch out of the sample for now.
