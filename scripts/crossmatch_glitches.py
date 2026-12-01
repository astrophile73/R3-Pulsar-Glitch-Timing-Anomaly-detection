"""Task 1.7: catalogued (ATNF) glitches that fall inside each UTMOST pulsar's data span.

    python scripts/crossmatch_glitches.py

For every isolated pulsar that loaded (results/phase1/residual_summary.csv), and for both the
pulsars/ and extended_pulsars/ versions where both exist, list each ATNF glitch with
first TOA <= epoch <= last TOA, together with the two TOAs that bracket it (the gap the glitch
is in) and whether the release .par models it (a GLEP within 30 d).

Writes results/phase1/glitches_in_span.csv.
"""

import csv
from pathlib import Path

import numpy as np

from psrglitch.labels import read_glitch_db

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / "data" / "interim" / "residuals"
UTMOST = ROOT / "data" / "raw" / "utmost"


def par_glitch_epochs(par: Path) -> list[float]:
    return [float(l.split()[1]) for l in par.read_text().splitlines()
            if l.split() and l.split()[0].upper().startswith("GLEP_")]


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "results/phase1/residual_summary.csv"))
            if not r["error"] and not r["binary"]]
    gl = read_glitch_db(ROOT / "data/raw/atnf/glitch.db")
    by_psr: dict[str, list] = {}
    for g in gl:
        by_psr.setdefault(g.jname, []).append(g)

    out = []
    for r in rows:
        mjd = np.load(NPZ / r["source"] / f"{r['psr']}.npz")["mjd"]
        par_ep = par_glitch_epochs(UTMOST / r["source"] / r["psr"] / f"{r['psr']}.par")
        for g in by_psr.get(r["psr"], []):
            if not (mjd[0] <= g.epoch <= mjd[-1]):
                continue
            k = int(np.searchsorted(mjd, g.epoch))
            before, after = mjd[k - 1], mjd[k]
            out.append({
                "psr": r["psr"], "source": r["source"], "epoch_mjd": g.epoch,
                "epoch_err_d": "" if np.isnan(g.epoch_err) else g.epoch_err,
                "dfof_1e9": "" if np.isnan(g.dfof_1e9) else g.dfof_1e9, "ref": g.ref,
                "flags": ",".join(sorted(g.flags)),
                "toa_before": round(float(before), 3), "toa_after": round(float(after), 3),
                "gap_d": round(float(after - before), 2),
                "in_par": any(abs(e - g.epoch) <= 30 for e in par_ep),
                "pub_ratio": round(float(r["pub_ratio"]), 3),
            })
    out.sort(key=lambda x: (x["psr"], x["epoch_mjd"], x["source"]))
    path = ROOT / "results/phase1/glitches_in_span.csv"
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    for x in out:
        print(f"{x['psr']:12s} {x['source'][:8]:8s} MJD {x['epoch_mjd']:9.1f}  dF/F {str(x['dfof_1e9']):>8s}e-9  "
              f"gap {x['toa_before']:.1f}-{x['toa_after']:.1f} ({x['gap_d']:5.1f} d)  in .par: {x['in_par']!s:5}  "
              f"{x['ref']} {x['flags']}")
    main_only = [x for x in out if x["source"] == "pulsars"]
    print(f"\n{len(main_only)} catalogued glitches inside pulsars/ spans, in "
          f"{len({x['psr'] for x in main_only})} pulsars; {len(out) - len(main_only)} rows from extended_pulsars/")


if __name__ == "__main__":
    main()
