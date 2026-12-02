"""The frozen split obeys its rules (task 1.8)."""

import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPLIT = ROOT / "data" / "processed" / "splits"
pytestmark = pytest.mark.skipif(not (SPLIT / "assignments.csv").exists(), reason="no split yet")


def rows():
    return list(csv.DictReader(open(SPLIT / "assignments.csv")))


def test_test_list_matches_assignments():
    listed = set((SPLIT / "test_pulsars.txt").read_text().split())
    assert listed == {r["psr"] for r in rows() if r["set"] == "test"}


def test_no_dev_only_pulsar_in_test():
    assert not [r["psr"] for r in rows() if r["set"] == "test" and r["dev_only_reason"]]


def test_every_pulsar_assigned_once_and_folds_balanced():
    r = rows()
    assert len({x["psr"] for x in r}) == len(r)
    sizes = [sum(x["set"] == f"fold{i}" for x in r) for i in range(5)]
    assert max(sizes) - min(sizes) <= 1
    assert round(0.2 * len(r)) == sum(x["set"] == "test" for x in r)


def test_known_glitch_pulsars_never_in_test():
    known = {"J0835-4510", "J1257-1027", "J1452-6036", "J1703-4851", "J1709-4429", "J1731-4744", "J1740-3015"}
    assert not known & set((SPLIT / "test_pulsars.txt").read_text().split())
