"""Pulsar properties from the ATNF catalogue (psrcat.db). Never used as a timing model.

psrcat.db: one "KEY value [uncertainty] [ref]" line per parameter, records separated by
lines starting with "@"; lines starting with "#" are comments. Some entries give P0/P1,
others F0/F1; both are converted to spin frequency nu and its derivative nudot.
"""

import math
from pathlib import Path

SEC_PER_YR = 365.25 * 86400


def read_psrcat(path: str | Path) -> dict[str, dict]:
    """{JNAME: {'nu': Hz, 'nudot': Hz/s, 'age_yr': characteristic age, 'binary': bool}}."""
    out, rec = {}, {}

    def flush():
        if "PSRJ" not in rec:
            return
        nu = rec.get("F0") or (1 / rec["P0"] if rec.get("P0") else None)
        nudot = rec.get("F1")
        if nudot is None and rec.get("P1") is not None and rec.get("P0"):
            nudot = -rec["P1"] / rec["P0"] ** 2
        age = -nu / (2 * nudot) / SEC_PER_YR if nu and nudot and nudot < 0 else None
        out[rec["PSRJ"]] = {"nu": nu, "nudot": nudot, "age_yr": age, "binary": "BINARY" in rec}

    for line in Path(path).read_text().splitlines():
        if line.startswith("@"):
            flush()
            rec = {}
            continue
        tok = line.split()
        if len(tok) < 2 or line.startswith("#"):
            continue
        key = tok[0]
        if key == "PSRJ":
            rec["PSRJ"] = tok[1]
        elif key == "BINARY":
            rec["BINARY"] = tok[1]
        elif key in ("F0", "F1", "P0", "P1"):
            try:
                rec[key] = float(tok[1].replace("D", "E"))
            except ValueError:
                pass
    flush()
    return out


def log10_or_nan(x):
    return math.log10(x) if x and x > 0 else math.nan
