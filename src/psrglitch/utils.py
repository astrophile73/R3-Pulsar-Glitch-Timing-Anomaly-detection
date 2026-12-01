"""Reproducibility helpers. Every entry point calls seed_everything first."""

import os
import random

import numpy as np


def seed_everything(seed: int) -> np.random.Generator:
    """Seed Python, NumPy and torch, make torch deterministic, and return a NumPy Generator.

    Code in src/ must draw random numbers from the returned Generator (or one
    derived from it), never from the global numpy.random state.
    """
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")  # must precede CUDA init
    random.seed(seed)
    np.random.seed(seed)  # guards third-party code that uses the global state
    try:
        import torch
    except ImportError:
        pass
    else:
        torch.manual_seed(seed)
        torch.backends.cudnn.benchmark = False
        torch.use_deterministic_algorithms(True)
    return np.random.default_rng(seed)
