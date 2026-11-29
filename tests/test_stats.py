"""Known-answer tests for the interval estimators and Holm correction."""

import numpy as np
import pytest

from baccarat_ceiling.stats import (
    bootstrap_quantile,
    holm,
    local_density,
    quantile_diff_bootstrap,
    quantile_se,
    wilson,
)


def test_wilson_interval_known_values():
    assert wilson(50, 100) == pytest.approx((0.403832, 0.596168), abs=1e-5)
    assert wilson(0, 100) == pytest.approx((0.0, 0.036993), abs=1e-5)
    assert wilson(5, 10000) == pytest.approx((0.000214, 0.001170), abs=1e-5)
    assert wilson(59, 4000) == pytest.approx((0.011453, 0.018979), abs=1e-5)


def test_holm_correction_known_values():
    assert holm([0.01, 0.02, 0.03]) == pytest.approx([0.03, 0.04, 0.04], abs=1e-12)
    assert holm([0.001, 0.04, 0.03]) == pytest.approx([0.003, 0.06, 0.06], abs=1e-12)


def test_bootstrap_deterministic():
    rng = np.random.default_rng(7)
    values = rng.normal(size=500)
    a = bootstrap_quantile(values, 0.99, B=50, seed=np.random.SeedSequence(1))
    b = bootstrap_quantile(values, 0.99, B=50, seed=np.random.SeedSequence(1))
    c = bootstrap_quantile(values, 0.99, B=50, seed=np.random.SeedSequence(2))
    assert a == b
    assert a != c


def test_quantile_diff_bootstrap_returns_a_bracket():
    rng = np.random.default_rng(11)
    a = rng.normal(loc=0.1, size=400)
    b = rng.normal(loc=-0.1, size=400)
    point, lo, hi = quantile_diff_bootstrap(a, b, 0.99, B=100, seed=np.random.SeedSequence(3))
    assert lo <= hi
    assert point > 0
    assert lo - 1e-12 <= point <= hi + 1e-12


def test_local_density_and_se_are_positive():
    rng = np.random.default_rng(13)
    values = rng.normal(size=2000)
    assert local_density(values, 0.99) > 0
    assert quantile_se(values, 0.99) > 0
