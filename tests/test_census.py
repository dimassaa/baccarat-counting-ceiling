"""Exact census counts, weights, the tower identity, and the quantile convention."""

import numpy as np
import pytest

from baccarat_ceiling.census import (
    count_at,
    enumerate_at,
    log_weight,
    weights_at,
    weighted_quantiles,
)
from baccarat_ceiling.composition import full_shoe
from baccarat_ceiling.ev import ev_batch
from baccarat_ceiling.sampling import sample_compositions


def test_enumeration_counts_match_coefficients():
    assert count_at(1, 0) == 1
    assert count_at(1, 13) == 286_550
    assert count_at(1, 26) == 1_868_755
    assert count_at(1, 39) == 286_550
    assert count_at(1, 46) == 4_915
    assert len(enumerate_at(1, 46)) == 4_915


def test_weights_sum_to_one():
    for n in (46, 39):
        comps = enumerate_at(1, n)
        w = weights_at(1, n, comps)
        assert abs(w.sum() - 1.0) <= 1e-12, (n, w.sum())
        assert np.all(w > 0)


def test_tower_property_one_deck_n46():
    comps = enumerate_at(1, 46)
    w = weights_at(1, 46, comps)
    ev = ev_batch(comps, 6)
    full = ev_batch(full_shoe(1)[None, :], 52)[0]
    mean = w @ ev
    assert np.max(np.abs(mean - full)) <= 1e-12


def test_census_has_no_duplicates():
    comps = enumerate_at(1, 46)
    assert len(np.unique(comps, axis=0)) == len(comps) == 4_915


def test_sampler_mean_matches_full_shoe():
    decks, n = 8, 104
    comps = sample_compositions(decks, n, 4_000, np.random.SeedSequence(20261129))
    assert np.all(comps.sum(axis=1) == 52 * decks - n)
    ev = ev_batch(comps, 52 * decks - n)
    full = ev_batch(full_shoe(decks)[None, :], 52 * decks)[0]
    sd = ev.std(axis=0, ddof=1)
    se = sd / np.sqrt(comps.shape[0])
    diff = np.abs(ev.mean(axis=0) - full)
    assert np.all(diff <= 4 * se), (diff, se)


def test_sampler_reproducible_under_seed():
    a = sample_compositions(8, 104, 200, np.random.SeedSequence(20261129, spawn_key=(7, 0, 0)))
    b = sample_compositions(8, 104, 200, np.random.SeedSequence(20261129, spawn_key=(7, 0, 0)))
    c = sample_compositions(8, 104, 200, np.random.SeedSequence(20261129, spawn_key=(7, 0, 1)))
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_quantile_convention_matches_bruteforce():
    comps = enumerate_at(1, 46)
    w = weights_at(1, 46, comps)
    ev = ev_batch(comps, 6)
    best = np.maximum(ev[:, 0], ev[:, 1])
    got = weighted_quantiles(best, w, [0.5, 0.99])
    order = np.argsort(best, kind="stable")
    v = best[order]
    cw = np.cumsum(w[order] / w.sum())
    for i, q in enumerate((0.5, 0.99)):
        j = 0
        while cw[j] < q:
            j += 1
        assert got[i] == v[j]


def test_log_weight_rejects_bad_states():
    with pytest.raises(ValueError):
        log_weight(1, 46, [7, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    with pytest.raises(ValueError):
        log_weight(1, 46, [6, 0, 0, 0, 0, 0, 0, 0, 0, 1])
