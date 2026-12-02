"""Task 2.7b: analyse the HMM runs and compare with Dunn et al.'s Table 6 and with our baseline.

    python scripts/hmm_analysis.py

Pass rule (fixed before any HMM run, docs/decisions.md 2026-12-02): for every shared pulsar the
HMM's 90% limit on our simulations lies within a factor 3 of Dunn's Table 6.
- HMM detection: ln K > ln(10^0.5) at the injected gap (Dunn's definition).
- 90% limit: first upward crossing of Pd(size) at 0.9, log-linear interpolation over the 9 sizes
  (0.1x-10x Dunn's limit). If Pd >= 0.9 already at the smallest size the limit is reported as
  "<" that size; if it never reaches 0.9, as ">" the largest. Censored limits are never numbers.
  Interval: 16-84% of 2000 binomial resamples of Pd at each size.
- Baseline (v2) on the SAME datasets: the noise realisations and epochs make_hmm_sims.py drew
  are regenerated (same seed and draw order; checked against the stored truth), passed through
  the pipeline's fit and scored at the injected gap with the v2 thresholds from task 2.6.
  (a) at the 9 HMM sizes; (b) because the glitch is additive, on a finer grid of sizes reaching
  below the HMM grid, with the same 900 noise realisations and epochs. Also reported: the fraction
  of datasets whose pre-fit residuals stay below 0.5 P at each size. Above that, nearest-pulse
  numbering wraps the residuals and the baseline loses large glitches, mostly to its glitch-vs-jump
  veto (the upper edge of the detection band, docs/phase2_completeness.md).
- HMM false-alarm rate: null datasets with all gaps evaluated; fraction with max ln K above
  threshold (20 per pulsar; reported with its binomial 95% interval, not a gate).
Writes results/phase2/hmm_vs_dunn.csv, hmm_vs_dunn.txt and reports/figures/phase2_hmm_vs_baseline.png.
"""

import collections
import csv
import importlib.util
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
LNK_TH = np.log(10**0.5)
SEED, N_NULL, N_INJ = 20261202, 200, 100      # as used by make_hmm_sims.py
FINE = np.arange(-12.0, -5.0 + 1e-9, 0.125)  # baseline grid (b), as completeness_baseline.py
BLUE, ORANGE, TEXT2 = "#257de0", "#f47230", "#666666"

_spec = importlib.util.spec_from_file_location("cb", ROOT / "scripts/completeness_baseline.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)


def regenerate(psr, dunn):
    """Noise, epochs and gaps per set, as make_hmm_sims.py drew them (same seed and draw order)."""
    from psrglitch.simulate import SimSetup, draw_epochs
    s = SimSetup.load(ROOT / f"data/interim/sim_cache/{psr}.npz")
    rng = np.random.default_rng([SEED, zlib.crc32(psr.encode())])
    sizes = dunn[psr] * np.logspace(-1, 1, 9)
    out = {}
    for name, size, n in [("null", 0.0, N_NULL)] + [(f"s{i}", sz, N_INJ) for i, sz in enumerate(sizes)]:
        ep, gap = draw_epochs(s, n, rng)
        out[name] = (size, ep, gap, s.noise.simulate(s.t_s, s.err_s, rng, n=n))
    return s, out


def limit(lg, pd, n=None, rng=None, nboot=2000):
    """(point, flag, lo, hi) of the 90% crossing; flag '<' / '>' when censored by the grid."""
    pd = np.asarray(pd, float)
    if pd[0] >= 0.9:
        pt, flag = lg[0], "<"
    elif pd.max() < 0.9:
        pt, flag = lg[-1], ">"
    else:
        pt, flag = cb.crossing(lg, pd, 0.9), ""
    lo = hi = np.nan
    if n is not None and flag == "":
        bs = [cb.crossing(lg, rng.binomial(n, pd) / n, 0.9) for _ in range(nboot)]
        lo, hi = np.nanpercentile(bs, [16, 84])
    return pt, flag, lo, hi


def fmt(pt, flag):
    return f"{flag}{10**pt:.2e}"


def main():
    from psrglitch.baseline import StepTest
    from psrglitch.simulate import fit_wrap_fit, glitch_signal

    rng = np.random.default_rng(20261203)
    truth = list(csv.DictReader(open(ROOT / "results/phase2/hmm_sims_truth.csv")))
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    v2 = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase2/baseline_completeness_v2.csv"))}
    res = collections.defaultdict(dict)
    for f in sorted((ROOT / "data/interim/hmm_results").glob("*.npz")):
        psr, st, i0 = f.stem.rsplit("_", 2)
        d = np.load(f, allow_pickle=True)
        for j, b in enumerate(d["lnbf"]):
            res[(psr, st)][int(i0) + j] = np.array(b, float)

    rows, curves = [], {}
    for psr in sorted({r["psr"] for r in truth}):
        s, gen = regenerate(psr, dunn)
        tr = {(r["set"], int(r["sim"])): r for r in truth if r["psr"] == psr}
        for st in [f"s{i}" for i in range(9)]:
            assert np.allclose([float(tr[(st, k)]["epoch_mjd"]) for k in range(N_INJ)], gen[st][1]), \
                f"{psr} {st}: regenerated epochs differ from the stored truth"
            assert all(int(tr[(st, k)]["gap_index"]) == gen[st][2][k] for k in range(N_INJ))
        T = StepTest(s)
        thr = float(v2[psr]["threshold_z"])

        def pd_base(noise, ep, gap, size, valid=False):
            r, pre = fit_wrap_fit(s, noise + glitch_signal(s.bmjd, ep, np.full(len(ep), size)), return_prewrap=True)
            d = T.detect(r)
            z = T.z_at_gap(d["scores"], gap)
            pd = np.mean((np.nan_to_num(z, nan=-np.inf) > thr) & d["glitch_wins"])
            return (pd, np.mean(pre < 0.5)) if valid else pd

        sizes, pd_h, pd_b, n_h, f_val = [], [], [], [], []
        for i in range(9):
            size, ep, gap, noise = gen[f"s{i}"]
            got = res.get((psr, f"s{i}"), {})
            det_h = [got[k][gap[k]] > LNK_TH for k in range(N_INJ) if k in got]
            sizes.append(size)
            pd_h.append(np.mean(det_h) if det_h else np.nan)
            n_h.append(len(det_h))
            pb, fv = pd_base(noise, ep, gap, size, valid=True)
            pd_b.append(pb)
            f_val.append(fv)
        complete = all(n == N_INJ for n in n_h)
        lg = np.log10(sizes)
        # (b) baseline on a finer grid, same 900 noise realisations and epochs
        noise_all = np.vstack([gen[f"s{i}"][3] for i in range(9)])
        ep_all = np.concatenate([gen[f"s{i}"][1] for i in range(9)])
        gap_all = np.concatenate([gen[f"s{i}"][2] for i in range(9)])
        pd_fine = np.array([pd_base(noise_all, ep_all, gap_all, 10**x) for x in FINE])
        lb_fine = limit(FINE, pd_fine)
        lh = limit(lg, pd_h, N_INJ, rng) if complete else (np.nan, "", np.nan, np.nan)
        lb = limit(lg, pd_b)
        nulls = res.get((psr, "null"), {})
        k_fa = int(sum(np.nanmax(v) > LNK_TH for v in nulls.values()))
        n_fa = len(nulls)
        fa_hi = beta.ppf(0.975, k_fa + 1, n_fa - k_fa) if n_fa else np.nan
        within = bool(complete and lh[1] == "" and abs(lh[0] - np.log10(dunn[psr])) <= np.log10(3))
        rows.append({
            "psr": psr, "dunn_table6": dunn[psr],
            "hmm_limit": fmt(lh[0], lh[1]) if complete else "",
            "hmm_limit_16": 10**lh[2] if np.isfinite(lh[2]) else "", "hmm_limit_84": 10**lh[3] if np.isfinite(lh[3]) else "",
            "hmm_over_dunn": 10**lh[0] / dunn[psr] if complete and lh[1] == "" else "",
            "within_3x": within,
            "baseline_limit_9sizes": fmt(lb[0], lb[1]),
            "baseline_limit_fine": fmt(lb_fine[0], lb_fine[1]),
            "hmm_over_baseline": 10 ** (lh[0] - lb_fine[0]) if complete and lh[1] == "" and lb_fine[1] == "" else "",
            "hmm_null_false_alarms": k_fa, "n_null": n_fa, "hmm_null_fap_95hi": fa_hi,
            "pd_hmm": " ".join(f"{p:.2f}" for p in pd_h), "pd_baseline": " ".join(f"{p:.2f}" for p in pd_b),
            "frac_unwrapped": " ".join(f"{v:.2f}" for v in f_val),
            "complete": complete,
        })
        curves[psr] = (lg, pd_h, pd_b, pd_fine)
        print(psr, "done", flush=True)

    with open(ROOT / "results/phase2/hmm_vs_dunn.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    g = lambda x, f: format(x, f) if x != "" else "-"
    lines = ["Task 2.7b: Dunn et al.'s HMM (their Table 2 settings) on our simulations; detection = ln K > ln 10^0.5 at the injected gap",
             "pulsar        Table 6    HMM limit [16-84%]               HMM/T6  within 3x  baseline (same sims)  HMM/baseline  HMM null FA (95% upper)"]
    for r in rows:
        ci = f"[{g(r['hmm_limit_16'], '.2e')}-{g(r['hmm_limit_84'], '.2e')}]"
        lines.append(f"{r['psr']:12s}  {r['dunn_table6']:.2e}  {r['hmm_limit'] or '-':10s} {ci:21s}  {g(r['hmm_over_dunn'], '5.2f'):6s}  "
                     f"{str(r['within_3x']):9s}  {r['baseline_limit_fine']:20s}  {g(r['hmm_over_baseline'], '6.1f'):12s}  "
                     f"{r['hmm_null_false_alarms']}/{r['n_null']} ({g(r['hmm_null_fap_95hi'], '.2f')})")
    lines.append("Pd per size (0.1x..10x Table 6): HMM | baseline | fraction of datasets not wrapped by the fit (pre-wrap < 0.5 P)")
    lines += [f"  {r['psr']}: {r['pd_hmm']} | {r['pd_baseline']} | {r['frac_unwrapped']}" for r in rows]
    if all(r["complete"] for r in rows):
        lines.append(f"PASS RULE (every shared pulsar within 3x of Table 6): {'PASS' if all(r['within_3x'] for r in rows) else 'FAIL'}")
    else:
        lines.append(f"INCOMPLETE: {sum(r['complete'] for r in rows)}/{len(rows)} pulsars have all injection results; no verdict")
    (ROOT / "results/phase2/hmm_vs_dunn.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, axes = plt.subplots(1, len(curves), figsize=(3.1 * len(curves), 3.3), sharey=True)
    for ax, (psr, (lg, ph, pb, pf)) in zip(np.atleast_1d(axes), curves.items()):
        ax.plot(FINE, pf, "-", color=BLUE, lw=1.4, label="GLS baseline")
        ax.plot(lg, ph, "o-", color=ORANGE, ms=4, lw=1.4, label="HMM (Dunn et al. code)")
        ax.axvline(np.log10(dunn[psr]), color=TEXT2, ls="--", lw=0.8)
        ax.axhline(0.9, color=TEXT2, ls=":", lw=0.8)
        ax.set_xlim(min(FINE[0], lg[0]) + 1.0, lg[-1] + 0.2)
        ax.set_title(psr, fontsize=9)
        ax.set_xlabel(r"log$_{10}$ $\Delta\nu/\nu$")
        ax.spines[["top", "right"]].set_visible(False)
    np.atleast_1d(axes)[0].set_ylabel("Detection probability")
    np.atleast_1d(axes)[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.suptitle("Same simulated datasets (dashed: Dunn et al. 2022 Table 6 limit; dotted: 90%)", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(ROOT / "reports/figures/phase2_hmm_vs_baseline.png", dpi=160)


if __name__ == "__main__":
    main()
