# Phase 2, task 2.3: fast simulator against PINT

**Code:** `scripts/validate_sim_pint.py`, giving `results/phase2/sim_vs_pint.csv` and `sim_vs_pint.txt` (2026-12-02).

## Protocol (fixed before the first run)

- **Pulsars:** six, chosen to differ:

  | Pulsar | Why it is in the test |
  |---|---|
  | J0134−2937 | TCB `.par`, white noise only |
  | J1731−4744 | A glitch already modelled; red noise |
  | J1257−1027 | Extended version |
  | J1644−4559 | Most TOAs (648) |
  | J1740−3015 | Re-timed `.par` |
  | J0030+0451 | 4.9 ms millisecond pulsar, so wrapping starts at small glitches |

- **Cases:** Δν/ν ∈ {10⁻¹⁰, 10⁻⁹, 10⁻⁸, 10⁻⁷} at two epochs each (mid-points of the TOA gaps nearest 40% and 80% of the span): 48 cases.
- **PINT path:**
  1. add a `Glitch` component to the published model;
  2. make noise-free fake TOAs at the real epochs (`make_fake_toas_fromtim`);
  3. fit the published model without the glitch, using the true pulse numbers (the authors' fit);
  4. renumber each TOA to the nearest pulse;
  5. refit.
- **Fast path:** `psrglitch.simulate.fit_wrap_fit` on the same noise-free ramp.
- **Pass:** max |PINT − fast| ≤ max(10⁻³ × max |fast|, 0.1 × median TOA error).
- **Noise-free on purpose:** the noise path was validated in 2.1–2.2. This test isolates the signal path (glitch, pulse numbering, refit).

## Results

**First run: 34/48 passed.** All 14 failures were wrapping cases. The diagnosis:
- **The refit itself was exact.** Projecting PINT's own pre-fit residuals reproduced its post-fit to 0.001 µs.
- **The disagreement was in pulse numbering.** Both paths wrapped the *raw* ramp before any fit. When the glitch precedes the `.par`'s phase reference (TZRMJD), PINT's fake data carry a constant phase offset (0.79 turns in J0134−2937), which moves the wrapping boundaries.

**The fix is a better physical model, not a tolerance change.** A published solution was fitted to data that already contain any unknown glitch, so the fit comes *before* wrapping (`docs/phase2_simulator.md`). Both paths were changed to that order. Glitch times were also made barycentric, as in PINT, which removed a relative difference of 5×10⁻⁵ caused by the Earth's orbital delay.

**Second run: 46/48 passed.** Agreement is typically 10⁴–10⁶ times tighter than the tolerance. Examples:

| Case | max \|PINT − fast\| | Signal |
|---|---|---|
| J1257−1027, 10⁻⁸ | 0.01 µs | 3.8×10⁵ µs |
| J0134−2937, 10⁻⁷, wrapping | 1.3 µs | 8.9×10⁴ µs |

**The two failures** are J0030+0451 at Δν/ν = 10⁻⁷, at both epochs:

| Epoch | max \|PINT − fast\| | Tolerance | Pre-wrap residual |
|---|---|---|---|
| 1st (40% of span) | 4,799 µs (one pulse period) | 3.8 µs | 22.3 P |
| 2nd (80% of span) | 9.2 µs | 3.8 µs | 14.0 P |

Ranked by the largest residual left by the authors' fit before wrapping (the "pre-wrap" column):
- **every case up to 7.2 P passes** (46/46);
- **the only failures are at 14.0 P and 22.3 P.**

At that scale, which pulse a TOA rounds to depends on its residual to about one part in 10⁶. Any two correct implementations then disagree TOA by TOA, and in both the phase is effectively random.

## Status of the gate: passed within the approved domain (2026-12-02)

**Approved by the author after commit `fa9dd5d`:** validated domain = pre-wrap residual ≤ 7.2 P. 2.3 passes: 46/46 cases inside it. The record below is kept as written before the approval.

By the rule fixed beforehand, **2.3 does not fully pass (46/48)**. The failures lie far outside the range that matters: detection limits are about 10⁻⁸ for typical pulsars and about 10⁻¹⁰ for millisecond pulsars (Dunn et al. 2022), while the failures need 10⁻⁷ in a millisecond pulsar.

**Proposed (post hoc, decided after seeing the result, and labelled as such):** state the simulator's validated domain as *pre-wrap residual ≤ 7.2 P*. `simulate()` now returns `prewrap_over_P` and a `validated` flag for every realisation, so realisations outside the domain can be:
1. excluded from completeness estimates, or
2. counted as "phase lost", which is detectable by loss of coherence.

The tolerance itself is not changed. **2.3 counts as passed only once you approve this domain.**

## What this means for the earlier steps

- **Task 2.2 figure:** the claim that J1731−4744 loses phase at 10⁻⁷ was an artefact of the first order. It stays coherent; see the corrected `docs/phase2_simulator.md`.
- **Unchanged:** the noise model (2.1) and all Phase 1 results.
