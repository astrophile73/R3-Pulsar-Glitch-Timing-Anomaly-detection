"""Task 2.6: the limit-finding helper behaves as specified."""

import importlib.util
from pathlib import Path

import numpy as np

_spec = importlib.util.spec_from_file_location(
    "cb", Path(__file__).resolve().parents[1] / "scripts" / "completeness_baseline.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)


def test_crossing_interpolates_first_upward_crossing():
    x = np.array([-11.0, -10.0, -9.0, -8.0, -7.0])
    pd = np.array([0.0, 0.5, 1.0, 1.0, 0.2])           # falls again at large sizes
    assert np.isclose(cb.crossing(x, pd, 0.9), -9.2)   # between (-10, 0.5) and (-9, 1.0)
    assert np.isclose(cb.crossing(x, pd, 0.5), -10.0)
    assert np.isnan(cb.crossing(x, np.zeros(5), 0.9))
