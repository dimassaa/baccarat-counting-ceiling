"""Exhaustive enumeration, exact hypergeometric weights, and weighted quantiles.

The census is exact: every composition at a depth is enumerated, and its weight
is the hypergeometric probability of the stub. Nothing here samples. The
weighted quantile convention is the smallest value whose cumulative weight
reaches ``q``; ties share one value, so the convention is visible and testable.
"""

from __future__ import annotations

import math

import numpy as np

from .composition import caps, total_cards


def count_at(decks: int, n_removed: int) -> int:
    """Number of compositions with ``52d - n`` cards under the per-value caps."""
    S = total_cards(decks) - n_removed
    if S < 0:
        raise ValueError("more cards removed than the shoe holds")
    cap = caps(decks)
    dp = [0] * (S + 1)
    dp[0] = 1
    for cap_v in cap:
        new = [0] * (S + 1)
        for j, ways in enumerate(dp):
            if ways:
                top = min(int(cap_v), S - j)
                for c in range(top + 1):
                    new[j + c] += ways
        dp = new
    return dp[S]


def enumerate_at(decks: int, n_removed: int) -> np.ndarray:
    """Return every composition at depth ``n_removed`` as an ``(M, 10)`` array.

    Rows are generated in lexicographic order by value class. The count is
    computed first so the array is allocated once; the recursion's bounds keep
    the remaining cards distributable, which is what makes 1.9 million rows
    practical in pure Python.
    """
    S = total_cards(decks) - n_removed
    if S < 0:
        raise ValueError("more cards removed than the shoe holds")
    cap = caps(decks)
    total = count_at(decks, n_removed)
    out = np.empty((total, 10), dtype=np.int64)
    suffix = [0] * 11
    for i in range(9, -1, -1):
        suffix[i] = suffix[i + 1] + int(cap[i])
    row = np.zeros(10, dtype=np.int64)
    idx = 0

    def rec(i: int, remaining: int) -> None:
        nonlocal idx
        if i == 9:
            if 0 <= remaining <= cap[9]:
                row[9] = remaining
                out[idx] = row
                idx += 1
            return
        lo = max(0, remaining - suffix[i + 1])
        hi = min(int(cap[i]), remaining)
        for c in range(lo, hi + 1):
            row[i] = c
            rec(i + 1, remaining - c)

    rec(0, S)
    if idx != total:
        raise AssertionError(f"enumerated {idx} rows, coefficient says {total}")
    return out


def log_weight(decks: int, n_removed: int, comp) -> float:
    """Log hypergeometric probability of the stub ``comp``.

    ``P(C) = prod_v binom(cap_v, c_v) / binom(52d, n)``. Lgamma keeps the
    binomial coefficients finite for eight-deck shoes.
    """
    cap = caps(decks)
    comp = np.asarray(comp, dtype=np.int64)
    if comp.shape != (10,):
        raise ValueError("composition must have ten entries")
    if np.any(comp < 0) or np.any(comp > cap):
        raise ValueError("composition outside the deck caps")
    if int(comp.sum()) != total_cards(decks) - n_removed:
        raise ValueError("composition sum does not match the depth")
    total = total_cards(decks)
    logw = -(
        math.lgamma(total + 1)
        - math.lgamma(n_removed + 1)
        - math.lgamma(total - n_removed + 1)
    )
    for c, cap_v in zip(comp, cap):
        logw += (
            math.lgamma(int(cap_v) + 1)
            - math.lgamma(int(c) + 1)
            - math.lgamma(int(cap_v) - int(c) + 1)
        )
    return logw


def weights_at(decks: int, n_removed: int, comps) -> np.ndarray:
    """Exact hypergeometric weights for an enumerated census.

    The binomial terms are table lookups on ``lgamma`` rather than one
    :func:`log_weight` call per composition. The census at one deck, n=26 has
    1.87 million rows, where the per-row validation and ``caps`` construction
    would cost more than the arithmetic.
    """
    cap = caps(decks)
    comps = np.asarray(comps, dtype=np.int64)
    if comps.ndim != 2 or comps.shape[1] != 10:
        raise ValueError("comps must have shape (M, 10)")
    if np.any(comps < 0) or np.any(comps > cap):
        raise ValueError("composition outside the deck caps")
    total = total_cards(decks)
    if np.any(comps.sum(axis=1) != total - n_removed):
        raise ValueError("composition sum does not match the depth")
    top = max(total, int(cap.max()))
    logfact = np.array([math.lgamma(k + 1) for k in range(top + 1)], dtype=np.float64)
    logden = logfact[total] - logfact[n_removed] - logfact[total - n_removed]
    lw = np.full(comps.shape[0], -logden, dtype=np.float64)
    for v in range(10):
        cv = comps[:, v]
        lw += logfact[int(cap[v])] - logfact[cv] - logfact[int(cap[v]) - cv]
    return np.exp(lw)


def weighted_quantiles(values, weights, qs) -> np.ndarray:
    """Smallest value whose cumulative normalized weight reaches each ``q``."""
    values = np.asarray(values, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    qs = np.atleast_1d(np.asarray(qs, dtype=np.float64))
    if values.shape != weights.shape or values.ndim != 1:
        raise ValueError("values and weights must be one-dimensional and equal length")
    if np.any(weights < 0):
        raise ValueError("weights must be non-negative")
    total = weights.sum()
    if total <= 0:
        raise ValueError("weights must have positive mass")
    if np.any((qs < 0) | (qs > 1)):
        raise ValueError("quantiles must lie in [0, 1]")
    order = np.argsort(values, kind="stable")
    v = values[order]
    w = weights[order] / total
    cumulative = np.cumsum(w)
    out = np.empty(qs.shape[0], dtype=np.float64)
    for i, q in enumerate(qs):
        if q <= 0:
            out[i] = v[0]
            continue
        j = int(np.searchsorted(cumulative, q, side="left"))
        if j >= v.shape[0]:
            j = v.shape[0] - 1
        out[i] = v[j]
    return out
