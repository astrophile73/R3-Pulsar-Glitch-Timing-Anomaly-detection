"""Glitch labels from the ATNF catalogue (glitch.db), Phase 1 task 1.7.

glitch.db rows have 8 columns: name, J2000 name, epoch (MJD), dF/F (1e-9), dF1/F1 (1e-3),
Q, T_d (days), reference. Values use the tempo convention "553.7(6)" = 553.7 +/- 0.6.
Quirks handled explicitly (see docs/data_provenance.md):
- absolute uncertainties such as "51285.7(8.6)" (a dot inside the brackets);
- "[s]" after the epoch marks a slow glitch (B1822-09, B1907+10): flagged, never pooled;
- "*" for a size: value unknown -> NaN, flagged;
- unclosed brackets such as "43.2(1": value kept, uncertainty dropped, flagged;
- the same event can be catalogued twice from different papers (e.g. J1801-2451 at MJD 54661):
  every row is kept. Rows of the same pulsar within 30 d of each other AND from different
  references are flagged "near" (possible double entry). Same-reference pairs are distinct
  glitches reported together (e.g. J0537-6910) and are not flagged.
"""

import math
import re
from dataclasses import dataclass
from pathlib import Path

_VAL = re.compile(r"^(?P<v>[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)(?:\((?P<e>[\d.]+)(?P<close>\)?))?(?P<tag>\[s\])?$")


def parse_value(token: str) -> tuple[float, float, set[str]]:
    """'553.7(6)' -> (553.7, 0.6, set()); '-' -> (nan, nan, set()); flags explain quirks."""
    flags: set[str] = set()
    if token in ("-", ""):
        return math.nan, math.nan, flags
    if token == "*":
        return math.nan, math.nan, {"star"}
    m = _VAL.match(token)
    if not m:
        return math.nan, math.nan, {"unparsed"}
    value = float(m["v"])
    if m["tag"]:
        flags.add("slow")
    err = math.nan
    if m["e"] is not None:
        if not m["close"]:
            flags.add("unclosed")
        elif "." in m["e"]:
            err = float(m["e"])                       # absolute uncertainty
        else:
            mantissa = m["v"].split("e")[0].split("E")[0]
            decimals = len(mantissa.split(".")[1]) if "." in mantissa else 0
            err = int(m["e"]) * 10.0 ** (-decimals)   # in units of the last digit
            if "e" in m["v"].lower():
                err *= 10.0 ** int(m["v"].lower().split("e")[1])
    return value, err, flags


@dataclass
class Glitch:
    jname: str
    epoch: float
    epoch_err: float
    dfof_1e9: float
    dfof_err_1e9: float
    df1of1_1e3: float
    ref: str
    flags: frozenset


def read_glitch_db(path: str | Path, near_days: float = 30.0) -> list[Glitch]:
    rows = []
    for line in Path(path).read_text().splitlines():
        tok = line.split()
        if len(tok) != 8 or not re.match(r"^[JB]\d", tok[0]):
            continue
        epoch, eerr, f1 = parse_value(tok[2])
        dfof, dferr, f2 = parse_value(tok[3])
        df1, _, f3 = parse_value(tok[4])
        rows.append(Glitch(tok[1], epoch, eerr, dfof, dferr, df1, tok[7], frozenset(f1 | f2 | f3)))
    rows.sort(key=lambda g: (g.jname, g.epoch))
    for i, g in enumerate(rows):   # flag possible double entries of one event
        if any(h.jname == g.jname and abs(h.epoch - g.epoch) <= near_days and h.ref != g.ref
               for h in rows[max(0, i - 3): i + 4] if h is not g):
            rows[i] = Glitch(**{**g.__dict__, "flags": g.flags | {"near"}})
    return rows
