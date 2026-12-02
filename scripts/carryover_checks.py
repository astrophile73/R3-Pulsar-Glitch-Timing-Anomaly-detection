"""Phase 2, task 2.0: phase-coherence check and published noise-model flags.

    python scripts/carryover_checks.py

(a) Coherence. Matching TRES (gate G1) shows that a solution was loaded faithfully, not that it
    tracks the pulsar's phase. A residual-based detector needs coherent phase: if any post-fit
    residual exceeds P/2, the pulse count there is ambiguous. Verdicts:
      coherent  max|res| < 0.3 P;  marginal  0.3-0.5 P;  incoherent  >= 0.5 P.
(b) Noise models. Published TempoNest red noise with spectral index gamma > 10 is flagged as
    likely prior-limited (young pulsars show gamma ~ 2-8; Vela 8.6, Lower et al. 2020).

Writes results/phase2/coherence.csv and results/phase2/noise_flags.csv, and checks that the
frozen test set contains no incoherent pulsar.
"""

import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
GAMMA_FLAG = 10.0


def spin_period(source: str, psr: str) -> float:
    for line in (ROOT / "data/raw/utmost" / source / psr / f"{psr}.par").read_text().splitlines():
        tok = line.split()
        if tok[:1] == ["F0"]:
            return 1.0 / float(tok[1])
    raise ValueError(f"no F0 in {psr}")


def verdict(max_frac: float) -> str:
    return "coherent" if max_frac < 0.3 else ("marginal" if max_frac < 0.5 else "incoherent")


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv"))
            if not r["error"] and not r["binary"]]
    OUT.mkdir(parents=True, exist_ok=True)

    coh = []
    for r in rows:
        d = np.load(ROOT / "data/interim/residuals" / r["source"] / f"{r['psr']}.npz")
        P = spin_period(r["source"], r["psr"])
        mx = float(np.abs(d["resid_s"]).max() / P)
        coh.append({"psr": r["psr"], "source": r["source"], "period_s": P,
                    "rms_over_P": float(r["fit_rms_us"]) * 1e-6 / P, "max_abs_over_P": mx,
                    "verdict": verdict(mx), "pulse_numbers": r["pulse_numbers"]})
    import yaml
    overrides = yaml.safe_load((ROOT / "configs/data.yaml").read_text()).get("timing_overrides", {}) or {}
    for psr, par in overrides.items():  # re-timed solutions (task 2.0b)
        npz = ROOT / "data/interim/residuals/retimed" / f"{psr}.npz"
        if not npz.exists():
            continue
        d = np.load(npz)
        f0 = next(float(l.split()[1]) for l in (ROOT / par).read_text().splitlines() if l.split()[:1] == ["F0"])
        P = 1.0 / f0
        x = d["resid_s"]
        w = 1 / d["err_s"] ** 2
        mx = float(np.abs(x).max() / P)
        coh.append({"psr": psr, "source": "retimed", "period_s": P,
                    "rms_over_P": float(np.sqrt(np.sum(w * x**2) / np.sum(w)) / P), "max_abs_over_P": mx,
                    "verdict": verdict(mx), "pulse_numbers": "release"})
    with open(OUT / "coherence.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(coh[0]))
        w.writeheader()
        w.writerows(sorted(coh, key=lambda x: -x["max_abs_over_P"]))

    noise = []
    for r in rows:
        if r["source"] != "pulsars" or not r["red_amp"]:
            continue
        g, a = float(r["red_gam"]), float(r["red_amp"])
        noise.append({"psr": r["psr"], "log10_amp": a, "gamma": g, "span_yr": float(r["span_d"]) / 365.25,
                      "fit_chi2r": float(r["fit_chi2r"]),
                      "flag": "gamma_gt_10_prior_limited" if g > GAMMA_FLAG else ""})
    with open(OUT / "noise_flags.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(noise[0]))
        w.writeheader()
        w.writerows(sorted(noise, key=lambda x: -x["gamma"]))

    test = set((ROOT / "data/processed/splits/test_pulsars.txt").read_text().split())
    bad_test = [c["psr"] for c in coh if c["psr"] in test and c["verdict"] != "coherent"]
    main_coh = [c for c in coh if c["source"] == "pulsars"]
    g = np.array([n["gamma"] for n in noise])
    a = np.array([n["log10_amp"] for n in noise])
    lines = [
        "    re-timed: " + (", ".join(f"{c['psr']} {c['max_abs_over_P']:.3f}P {c['verdict']}" for c in coh
                                    if c["source"] == "retimed") or "none"),
        "(a) coherence, pulsars/ isolated: " + ", ".join(
            f"{v} {sum(c['verdict'] == v for c in main_coh)}" for v in ("coherent", "marginal", "incoherent")),
        "    not coherent: " + ", ".join(f"{c['psr']} [{c['source'][:8]}] {c['max_abs_over_P']:.2f}P {c['verdict']}"
                                         for c in sorted(coh, key=lambda x: -x["max_abs_over_P"]) if c["verdict"] != "coherent"),
        f"    frozen test set: {'no non-coherent pulsar' if not bad_test else 'CONTAINS ' + ', '.join(bad_test)}",
        f"(b) red-noise models: {len(noise)}; gamma > 10: {(g > GAMMA_FLAG).sum()}; gamma > 15: {(g > 15).sum()}; "
        f"median gamma {np.median(g):.2f}; corr(gamma, log10A) = {np.corrcoef(g, a)[0, 1]:.2f}",
    ]
    (OUT / "carryover_summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if bad_test else 0


if __name__ == "__main__":
    raise SystemExit(main())
