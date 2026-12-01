# Phase 1, task 1.5: explaining the `TRES` outliers

**Source:** `results/phase1/residual_summary.csv` and `g1.txt`, from `scripts/build_residuals.py` (2026-12-01, snapshot UTMOST `e6c36c2`).

**Check:** the weighted RMS of the published model's residuals (no refit), computed by PINT, against the `TRES` written in each `.par` file.

**Result:** **278 of 283 isolated pulsars within 5% (98.2%), so G1 passes.**

## How the loader reached 98.2%: three corrections, each a real effect

| Step | G1 | What changed and why |
|---|---|---|
| TCB files read as TDB | 4 of 7 trial pulsars wrong by up to ×567 | PINT assumes TDB when a `.par` has no `UNITS` line; tempo2 assumes TCB. 177 of 300 files have no `UNITS` line. Fix: add `UNITS TCB` explicitly, then let PINT convert |
| Pulse numbers computed from the model | 274/283 (96.8%) | Same count as the answer key, reached independently |
| Release pulse numbers (`-pn`) used where `TRACK -2` | 278/283 (98.2%) | 18 `.tim` files carry the authors' own pulse numbers. Using them where the `.par` asks for them (tempo2's rule) fixes Vela, J1048−5832, J1622−4950 and J1740−3015. J1133−6250 has `-pn` flags without `TRACK -2`; tempo2 ignores them there, and so must we (using them gives ×160) |

## The five remaining outliers

| Pulsar | RMS / `TRES` | `.tim` TOAs vs `.par` `NTOA` | Cause | Confidence |
|---|---|---|---|---|
| J0536−7543 | 0.36 | 188 vs 189 | The `.par` statistics include one TOA that is no longer in the `.tim`. `CHI2R` 11.7 in the `.par` vs 1.5 here: one bad TOA dominated `TRES`, then was removed from the released `.tim` | Measured counts; cause inferred |
| J0646+0905 | 0.55 | 159 vs 160 | Same pattern. Line 138 of the `.tim` is a TOA **commented out** (`C ...`, MJD 58302.09, σ = 3013 µs). `CHI2R` 6.5 vs 2.1 | Measured; cause well supported |
| J0842−4851 | 0.20 | 44 vs 53 | Nine TOAs used for the `.par` statistics are absent from the `.tim`. `CHI2R` 122 vs 5.9 | Measured counts; cause inferred |
| J1709−4429 | 1.13 | 114 vs 111 | Four TOAs lie outside the `.par`'s `START`–`FINISH` range, so `TRES` was computed on a subset. This pulsar's glitch solution also sits on a sidereal-day alias (Δν/ν 54.6×10⁻⁹ in the release vs ≈ 2432×10⁻⁹ with Parkes data; answer-key note of 2026-11-03), so its post-glitch phase cannot be trusted | Measured; alias from earlier work |
| J1825−0935 (B1822−09) | 1.06 | 144 vs 144 | The `.par` gives `CHI2R 0.0000`, which is not a valid fit statistic, so its `TRES` is not a reliable reference either. The pulsar is known for mode changing, slow glitches and four glitch-like events in this very release (Lower et al. 2020). Only 6% off | Measured `CHI2R`; cause plausible |

**For the glitch search:**
- **J1709−4429:** exclude until it is re-timed without the alias. This is consistent with Dunn et al. 2022, whose detection there failed.
- **The other four:** usable. Our residuals come from the `.tim` as released, and the mismatch lies in the `.par` bookkeeping, not in our loading.

## Not in the G1 sample

Six binaries failed to load, all because of PINT model support, not data problems:
- J0437−4715, J1909−3744 and J2051−0827 use tempo2's `T2` binary model;
- J0737−3039A has a DDS/DDGR parameter clash;
- J1600−3053 has a negative M2;
- J2241−5236 has FB*n* terms without FB0.

Binaries are excluded from the glitch sample, as in Dunn et al. 2022.

## The four `extended_pulsars/` duplicates

J0835−4510, J1257−1027, J1452−6036 and J1703−4851 also appear in `extended_pulsars/` with more TOAs and their own `.par`. They are listed in the summary with `source = extended_pulsars`. Which version to use for each is decided in task 1.7, against the known glitches.
