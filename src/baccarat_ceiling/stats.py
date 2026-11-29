"""Interval estimators and multiplicity correction.

Everything here is deterministic given a seed: bootstrap resamples take an
explicit ``SeedSequence``/``Generator`` and never touch global RNG state.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np


def wilson(k: int, n: int, level: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion.

    ``k`` successes in ``n`` trials. The lower end is clamped at zero and the
    upper at one, which is what the published test values expect.
    """
    if n <= 0:
        return 0.0, 1.0
    if not 0 <= k <= n:
        raise ValueError("k must lie in [0, n]")
    z = NormalDist().inv_cdf(1.0 - (1.0 - level) / 2.0)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def bootstrap_quantile(
    values,
    q: float,
    B: int = 2000,
    seed=None,
    block: int = 100,
) -> tuple[float, float]:
    """Percentile bootstrap 95% interval for the ``q``-quantile.

    Resamples are processed in fixed-size blocks so memory stays bounded for
    ``M = 100,000``. ``method="inverted_cdf"`` matches the census convention:
    the smallest value whose empirical CDF reaches the probability.
    """
    values = np.asarray(values, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("values must be a non-empty 1-D array")
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must lie in [0, 1]")
    rng = np.random.default_rng(seed)
    M = values.size
    draws = np.empty(B, dtype=np.float64)
    for start in range(0, B, block):
        size = min(block, B - start)
        idx = rng.integers(0, M, size=(size, M))
        draws[start : start + size] = np.quantile(
            values[idx], q, axis=1, method="inverted_cdf"
        )
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return float(lo), float(hi)


def quantile_diff_bootstrap(
    a,
    b,
    q: float,
    B: int = 2000,
    seed=None,
    block: int = 50,
) -> tuple[float, float, float]:
    """Unpaired two-sample bootstrap of ``Q_a(q) - Q_b(q)``.

    The same random draw cannot serve two deck counts, so the resampling is
    independent on each side. Returns ``(point, lo, hi)``.
    """
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.ndim != 1 or b.ndim != 1 or a.size == 0 or b.size == 0:
        raise ValueError("both samples must be non-empty 1-D arrays")
    rng = np.random.default_rng(seed)
    draws = np.empty(B, dtype=np.float64)
    for start in range(0, B, block):
        size = min(block, B - start)
        ia = rng.integers(0, a.size, size=(size, a.size))
        ib = rng.integers(0, b.size, size=(size, b.size))
        draws[start : start + size] = np.quantile(
            a[ia], q, axis=1, method="inverted_cdf"
        ) - np.quantile(b[ib], q, axis=1, method="inverted_cdf")
    point = float(
        np.quantile(a, q, method="inverted_cdf")
        - np.quantile(b, q, method="inverted_cdf")
    )
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return point, float(lo), float(hi)


def local_density(values, q: float, band: float = 0.005) -> float:
    """Empirical density at the ``q``-quantile from a narrow quantile band.

    ``f ≈ Δq / ΔQ``. The band is a modelling choice; 0.005 gives a stable
    estimate on the 4,915-row census and is reported with the MDE.
    """
    values = np.asarray(values, dtype=np.float64)
    lo = max(0.0, q - band)
    hi = min(1.0, q + band)
    q_lo, q_hi = np.quantile(values, [lo, hi], method="inverted_cdf")
    if q_hi <= q_lo:
        return math.inf
    return float((hi - lo) / (q_hi - q_lo))


def quantile_se(values, q: float) -> float:
    """Order-statistic standard error ``sqrt(q(1-q)/M) / f``."""
    values = np.asarray(values, dtype=np.float64)
    f = local_density(values, q)
    if not math.isfinite(f) or f <= 0:
        return math.inf
    return float(math.sqrt(q * (1.0 - q) / values.size) / f)


def mde_two_sample(values, q: float, power_z: float = 2.80) -> float:
    """Two-sample MDE for a quantile at α=0.05, power 0.8."""
    return float(power_z * math.sqrt(2.0) * quantile_se(values, q))


def holm(pvalues) -> np.ndarray:
    """Holm–Bonferroni adjusted p-values with the monotonicity step."""
    p = np.asarray(pvalues, dtype=np.float64)
    if p.ndim != 1:
        raise ValueError("pvalues must be one-dimensional")
    m = p.size
    order = np.argsort(p)
    adjusted = np.empty(m, dtype=np.float64)
    running = 0.0
    for rank, idx in enumerate(order):
        value = (m - rank) * p[idx]
        running = max(running, value)
        adjusted[idx] = min(1.0, running)
    return adjusted
