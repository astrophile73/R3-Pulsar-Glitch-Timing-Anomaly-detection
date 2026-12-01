import numpy as np
import torch

from psrglitch.utils import seed_everything


def test_same_seed_same_numbers():
    a = seed_everything(7).normal(size=5)
    ta = torch.randn(3)
    b = seed_everything(7).normal(size=5)
    tb = torch.randn(3)
    np.testing.assert_array_equal(a, b)
    assert torch.equal(ta, tb)


def test_different_seed_different_numbers():
    assert not np.array_equal(seed_everything(1).normal(size=5), seed_everything(2).normal(size=5))
