# External benchmark values

Small tables transcribed from published papers. They are not data downloads, so they are committed.

| File | Source | Verified |
|---|---|---|
| `dunn2022_table6.csv` | Dunn et al. 2022, MNRAS 512, 1469 (arXiv:2202.12442), Table 6, p. 8: 90% frequentist upper limits Δf₉₀/f (×10⁻⁹) for the seven pulsars with HMM-detected glitches | Checked 2026-12-02 against the text extracted from the arXiv v1 PDF; matches the earlier transcription from the LaTeX source (`../rnaas_glitch_search/data/external/`, 2026-11-03) |

Population values from the same page:
- mean ⟨Δf₉₀/f⟩ = 1.9×10⁻⁸ over 282 pulsars;
- 96% between 10⁻⁹ and 10⁻⁷;
- minimum 4.5×10⁻¹¹ (J1730−2304); the abstract and conclusion give 4.1×10⁻¹¹;
- maximum 2.7×10⁻⁷ (J1123−6259);
- no limit for J1622−4950.

The per-pulsar limits for all 282 pulsars are only in the MNRAS supplementary material, which has not been obtained.

**Dunn et al.'s injection protocol** (App. B, read 2026-11-17): F0 step only; epoch uniform between the 2nd and second-to-last TOA; EFAC/EQUAD/red noise as published in the UTMOST release; 100 simulations per size; logarithmic bisection from Δf ∈ [10⁻⁹, 10⁻⁶] Hz, stopping at |P_d − 0.9| ≤ 0.01; detection = HMM Bayes factor above K_th = 10^0.5 *in the injected gap*.
