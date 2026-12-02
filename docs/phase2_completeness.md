# Phase 2, task 2.6: baseline thresholds, false alarms and completeness

**Code:**
- `scripts/completeness_baseline.py` (rules fixed in its header before the first run);
- `scripts/completeness_summary.py`.

**Results** (2026-12-02):
- `results/phase2/baseline_completeness{,_v2}.csv`, `baseline_pd_curves{,_v2}.csv`, `baseline_completeness{,_v2}.txt`, `baseline_versions.txt`;
- `reports/figures/phase2_baseline_completeness.png`.

**Scope:** the 221 development pulsars only. Test pulsars wait for the single Phase 4 run.

## Two versions of the event statistic

- **v1, fixed before the first run:** the largest glitch z over all gaps.
- **v2, added after the hard negatives exposed a flaw in v1:** the glitch z at the best-fitting gap, the one that maximises the glitch χ². Everything else is identical.
- **The flaw in v1:** 47% of anti-glitches that do not wrap raised the *spin-up* alarm. After the timing fit an anti-glitch leaves a kink, and a positive glitch template at some other gap fits part of it. v1 picked up that echo; v2 takes the sign from the best explanation.

| | v1 | **v2** |
|---|---|---|
| Median 90% limit (Δν/ν) | 7.15×10⁻¹⁰ | **7.12×10⁻¹⁰** (per pulsar: median −0.002 dex, 5–95% −0.011 to 0.000) |
| Mean 90% limit | 2.41×10⁻⁹ | 2.38×10⁻⁹ |
| Pulsars with a 90% limit | 220/221 | 220/221 |
| Thresholds (z) | 2.68–33.0 (J0742−2822 at 33) | **2.68–3.97** |
| FAP check passes (95% expected, threshold error included) | 95% | 96% |
| Anti-glitches above the spin-up threshold | 38% | **4.0%** |
| Steep red noise / ν̇ switching | 70% / 63% | **36% / 33%** |
| Outlier / JUMP / DM step / EFAC | 4.6 / 4.0 / 2.6 / 7.9% | **3.0 / 2.5 / 2.0 / 5.2%** |

**Proposed: v2 as the baseline of record, pending the author's approval.** It costs nothing in completeness and is far more robust. The choice is made before any comparison with Dunn et al. (2.7) and before any real data. v1 stays in the record.

## Calibration

- **Thresholds:** the 99th percentile of 20,000 noise-only simulations per pulsar, which is 1% FAP per pulsar over its span. Median z = 3.06 (v2). Per pulsar-year the median FAP is 0.0033.
- **Independent check:** 20,000 new nulls per pulsar; the median empirical FAP is 0.0100.
- **Correction to the pre-registered check:** the binomial 95% interval of the nominal 1% ignores that the threshold is itself estimated from 20,000 simulations. Including that error, the expected pass fraction is P(|N(0,1)| < 1.96/√2) = 83% under the original check, and 95% under the corrected band. Observed: 186/221 = 84% (v1) and 192/221 = 87% (v2) under the original check; 95% and 96% under the corrected band.
- **Lesson for gate V2 (the network):** the calibration set must be much larger than the check set, or the threshold error must be in the interval. Otherwise a calibrated detector "fails" V2 about 17% of the time.

## Completeness (v2)

- **90% limits:** median Δν/ν = 7.1×10⁻¹⁰; 5–95% from 9.3×10⁻¹¹ to 6.3×10⁻⁹; 50% limit median 3.3×10⁻¹⁰. Monte Carlo error of the 90% limit: median 0.022 dex.
- **Best:** J1730−2304 at 2.5×10⁻¹¹. **Dunn et al.'s best pulsar is the same one,** at 4.1–4.5×10⁻¹¹.
- **Worst:** J1805−1504 at 1.5×10⁻⁷ (Dunn's worst: 2.7×10⁻⁷, J1123−6259).
- **No limit:** J0742−2822, whose own noise sometimes wraps the residuals.
- **Out-of-domain rule:** no 90% limit is domain-limited; the fraction of out-of-domain injections at every limit is ≤ 5%.
- **The detection band has an upper edge.** Completeness falls back below 90% a median 1.8 dex above the limit, and to about 3% at 10⁻⁵. Large glitches wrap the residuals, and a residual-based test stops recognising them, although any timing astronomer would see phase coherence break. The band is narrowest for millisecond pulsars, about 1 dex for J1730−2304. The 90% limits are unaffected, but the note must state the band, and Phase 3 must handle wrapped residuals or add a coherence-loss alarm.

## Caution: these limits are optimistic by construction

The baseline's GLS covariance *is* the published noise model, and the injections are drawn *from* it, so the test is matched to the truth. The hard negatives show what happens when the noise is not as modelled: one in three strong steep-red-noise or switching realisations raises a false alarm. On real data, where noise models are imperfect, the effective limits will be worse. The comparison with Dunn et al. (2.7) must keep this in mind, and the frozen gates V2–V4 test it.

## Exploratory, for Q1 (development pulsars, baseline only; not a pre-registered test)

Spearman correlation of log(90% limit) with:

| Quantity | ρ | p |
|---|---|---|
| log median σ_TOA | **+0.58** | 5×10⁻²¹ |
| log span | −0.41 | 3×10⁻¹⁰ |
| log N_TOA | −0.24 | 3×10⁻⁴ |
| log largest gap | +0.15 | 0.02 |

For this baseline, TOA precision and span matter far more than the largest gap. Dunn et al. found the largest gap dominates the HMM's sensitivity. This is a lead to test properly for the note, not a result.
