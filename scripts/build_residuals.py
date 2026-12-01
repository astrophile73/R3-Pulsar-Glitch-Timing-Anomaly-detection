"""Task 1.4: load and fit every UTMOST pulsar; write residuals and the G1 summary.

    python scripts/build_residuals.py [--workers 8]

Outputs
- data/interim/residuals/<source>/<PSR>.npz : mjd, resid_s (post-fit), err_s, pub_resid_s
- results/phase1/residual_summary.csv       : one row per pulsar (committed; the G1 evidence)
- results/phase1/g1.txt                     : the G1 numbers

The G1 check compares the weighted RMS of the published model's residuals (no refit) with
TRES. This tests loading: TCB conversion, clock, ephemeris and pulse numbering.
"""

import argparse
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
UTMOST = ROOT / "data" / "raw" / "utmost"
OUT_NPZ = ROOT / "data" / "interim" / "residuals"
OUT_RES = ROOT / "results" / "phase1"

COLUMNS = ["psr", "source", "binary", "tcb", "n_glitch_par", "ntoa", "ntoa_par", "span_d",
           "median_gap_d", "max_gap_d", "median_err_us", "tres_us", "pub_rms_us", "pub_ratio",
           "pub_chi2r", "chi2r_par", "fit_rms_us", "fit_chi2r", "nfree", "converged",
           "red_amp", "red_gam", "efac", "equad_log10", "pulse_numbers", "error"]


def process(par: Path, tim: Path, source: str) -> dict:
    import warnings
    warnings.filterwarnings("ignore")
    from pint.residuals import Residuals

    from psrglitch.io import fit_residuals, load_pulsar, published_rms, read_par_info

    row = {"psr": par.stem, "source": source}
    info = read_par_info(par)
    row.update(binary=info.binary or "", tcb=not info.has_units_line, n_glitch_par=info.n_glitches,
               ntoa_par=info.ntoa_par, tres_us=info.tres_us, chi2r_par=info.chi2r_par,
               red_amp=info.red_amp, red_gam=info.red_gam, efac=info.efac,
               equad_log10=info.equad_log10, error="")
    try:
        model, toas, linfo = load_pulsar(par, tim)
        row["pulse_numbers"] = linfo.extra.get("pulse_numbers", "")
        pub_rms, pub_chi2r = published_rms(model, toas)
        pub_resid = Residuals(toas, model, track_mode="use_pulse_numbers").time_resids.to_value("s")
        fit = fit_residuals(model, toas)
    except Exception as exc:  # record and continue: one bad file must not stop the sample
        row["error"] = f"{type(exc).__name__}: {str(exc)[:150]}"
        return row
    gaps = np.diff(fit.mjd)
    row.update(ntoa=len(fit.mjd), span_d=float(fit.mjd[-1] - fit.mjd[0]),
               median_gap_d=float(np.median(gaps)), max_gap_d=float(gaps.max()),
               median_err_us=float(np.median(fit.err_s) * 1e6), pub_rms_us=pub_rms,
               pub_ratio=pub_rms / info.tres_us if info.tres_us else None, pub_chi2r=pub_chi2r,
               fit_rms_us=fit.rms_us, fit_chi2r=fit.chi2r, nfree=fit.nfree, converged=fit.converged)
    out = OUT_NPZ / source
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / f"{par.stem}.npz", mjd=fit.mjd, resid_s=fit.resid_s, err_s=fit.err_s,
             pub_resid_s=pub_resid)
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    tol = yaml.safe_load((ROOT / "configs" / "data.yaml").read_text())["validation"]

    jobs = [(p, p.with_suffix(".tim"), src) for src in ("pulsars", "extended_pulsars")
            for p in sorted((UTMOST / src).glob("*/*.par"))]
    t0, rows = time.time(), []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(process, *j) for j in jobs]
        for k, f in enumerate(as_completed(futs), 1):
            rows.append(f.result())
            if k % 25 == 0:
                print(f"  {k}/{len(jobs)} done ({time.time() - t0:.0f}s)", flush=True)
    rows.sort(key=lambda r: (r["source"], r["psr"]))

    OUT_RES.mkdir(parents=True, exist_ok=True)
    with open(OUT_RES / "residual_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLUMNS})

    main_rows = [r for r in rows if r["source"] == "pulsars"]
    loaded = [r for r in main_rows if not r["error"]]
    iso = [r for r in loaded if not r["binary"]]
    ok = [r for r in iso if r["pub_ratio"] is not None and abs(r["pub_ratio"] - 1) <= tol["tres_tolerance"]]
    frac = len(ok) / len(iso)
    lines = [
        f"pulsars/: {len(main_rows)} files, {len(loaded)} loaded, {len(main_rows) - len(loaded)} failed",
        f"isolated (no BINARY): {len(iso)}; binaries: {len(loaded) - len(iso)}",
        f"G1: published-model RMS within {tol['tres_tolerance']:.0%} of TRES for {len(ok)}/{len(iso)} "
        f"isolated pulsars = {frac:.1%} (target >= {tol['tres_pass_fraction']:.0%}): "
        f"{'PASS' if frac >= tol['tres_pass_fraction'] else 'FAIL'}",
        "outside tolerance: " + ", ".join(f"{r['psr']} ({r['pub_ratio']:.3f})" for r in iso if r not in ok),
        "failed to load: " + ", ".join(f"{r['psr']} [{r['error']}]" for r in main_rows if r["error"]),
        f"runtime {time.time() - t0:.0f}s",
    ]
    (OUT_RES / "g1.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
