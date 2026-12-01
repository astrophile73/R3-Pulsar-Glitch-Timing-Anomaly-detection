import math
from pathlib import Path

import pytest

from psrglitch.labels import parse_value, read_glitch_db


@pytest.mark.parametrize("tok, v, e, flags", [
    ("553.7(6)", 553.7, 0.6, set()),
    ("53682(15)", 53682, 15, set()),
    ("51285.7(8.6)", 51285.7, 8.6, set()),     # absolute uncertainty
    ("0.001980(18)", 0.00198, 0.000018, set()),
    ("49857[s]", 49857, math.nan, {"slow"}),
    ("43.2(1", 43.2, math.nan, {"unclosed"}),
    ("-0.21(5)", -0.21, 0.05, set()),
])
def test_parse_value(tok, v, e, flags):
    val, err, fl = parse_value(tok)
    assert val == pytest.approx(v)
    assert (math.isnan(err) and math.isnan(e)) or err == pytest.approx(e)
    assert fl == flags


def test_star_and_dash():
    assert parse_value("*")[2] == {"star"} and math.isnan(parse_value("-")[0])


DB = Path(__file__).resolve().parents[1] / "data" / "raw" / "atnf" / "glitch.db"


@pytest.mark.skipif(not DB.exists(), reason="run scripts/fetch_utmost.py first")
def test_glitch_db_counts_match_independent_parse():
    gl = read_glitch_db(DB)
    # 626 glitches in 211 pulsars: the answer key's independent parser, 2026-11-16
    assert len(gl) == 626
    assert len({g.jname for g in gl}) == 211
    assert sum("slow" in g.flags for g in gl) == 6
    assert sum("near" in g.flags for g in gl) == 10   # five pairs, as recorded 2026-11-16
