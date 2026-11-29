"""The vectorised kernel must reproduce the scalar DP and be chunk-invariant.

The two stand branches and the single-card removal correction are the places a
plausible-looking optimisation goes wrong, so each has a targeted test rather
than only a random agreement check.
"""

import random

import numpy as np
import pytest

from baccarat_ceiling.composition import caps, full_shoe
from baccarat_ceiling.ev import (
    _PAIRS,
    _payoff_array,
    ev_batch,
    ev_batch_chunked,
    ev_reference,
)
from baccarat_ceiling.tableau import TABLEAU

TOL = 1e-12


def _random_compositions(count=200, decks=8, seed=20261129, target_n=None):
    """Hypergeometric-ish stubs: random removals from a full shoe.

    All rows in a batch must have the same number of remaining cards, so the
    target total is fixed per call. Large stubs are used on purpose: they
    exercise every branch with positive weight, including the Banker-draw branch
    with several copies of the removed card.
    """
    rng = random.Random(seed)
    cap = caps(decks)
    if target_n is None:
        target_n = int(cap.sum()) - 20
    n_remove = int(cap.sum()) - target_n
    out = []
    for _ in range(count):
        comp = [int(x) for x in cap]
        for _ in range(n_remove):
            choices = [v for v in range(10) if comp[v] > 0]
            comp[rng.choice(choices)] -= 1
        out.append(comp)
    return out


def _branch_signature(comp):
    """Which of the four third-card branches occur with positive weight."""
    C = [int(x) for x in comp]
    seen = set()
    pairs = []
    for a in range(10):
        for b in range(a, 10):
            w = C[a] * (C[a] - 1) if a == b else 2 * C[a] * C[b]
            if w:
                pairs.append((a, b))
    for a, b in pairs:
        C2 = C.copy()
        C2[a] -= 1
        C2[b] -= 1
        pt = (a + b) % 10
        pairs2 = []
        for c in range(10):
            for d in range(c, 10):
                w = C2[c] * (C2[c] - 1) if c == d else 2 * C2[c] * C2[d]
                if w:
                    pairs2.append((c, d))
        for c, d in pairs2:
            C4 = C2.copy()
            C4[c] -= 1
            C4[d] -= 1
            bt = (c + d) % 10
            if pt >= 8 or bt >= 8:
                continue
            if pt <= 5:
                for r in range(10):
                    if C4[r] == 0:
                        continue
                    if TABLEAU[bt][r]:
                        if any(C4[s] > 0 for s in range(10) if s != r):
                            seen.add("banker_draws_after_third")
                    else:
                        seen.add("banker_stands_after_third")
            else:
                if bt <= 5 and any(C4[s] > 0 for s in range(10)):
                    seen.add("player_stands_banker_draws")
                elif bt >= 6:
                    seen.add("player_stands_banker_stands")
    return seen


def test_batch_matches_scalar_reference():
    comps = _random_compositions(200, decks=4, target_n=200)
    C = np.array(comps, dtype=np.int64)
    N = 200
    fast = ev_batch(C, N)
    assert fast.shape == (200, 3)
    for row, comp in zip(fast, comps):
        slow = ev_reference(comp)
        assert np.max(np.abs(row - np.array(slow))) <= TOL


def test_batch_chunk_size_invariance():
    comps = _random_compositions(20, decks=1, target_n=40)
    C = np.array(comps, dtype=np.int64)
    N = 40
    full = ev_batch(C, N)
    a = ev_batch_chunked(C, N, chunk=1)
    b = ev_batch_chunked(C, N, chunk=97)
    c = ev_batch_chunked(C, N, chunk=10_000)
    assert np.array_equal(full, a)
    assert np.array_equal(full, b)
    assert np.array_equal(full, c)


def test_stand_branches_are_vectorised():
    comps = _random_compositions(200, decks=8, seed=7, target_n=400)
    C = np.array(comps, dtype=np.int64)
    N = 400
    fast = ev_batch(C, N)
    seen = set()
    for row, comp in zip(fast, comps):
        seen |= _branch_signature(comp)
        slow = ev_reference(comp)
        assert np.max(np.abs(row - np.array(slow))) <= TOL
    required = {
        "banker_draws_after_third",
        "banker_stands_after_third",
        "player_stands_banker_draws",
        "player_stands_banker_stands",
    }
    assert required <= seen, f"missing branches: {required - seen}"


def test_removal_correction_is_single_card():
    """The correction is G[r], not C4[r]*G[r]; the wrong form is far off."""
    comp = [int(x) for x in full_shoe(8)]
    C = np.array(comp, dtype=np.int64)
    N = int(C.sum())
    pay = _payoff_array(0.05)
    # take the (0,0) player pair and (0,0) banker pair, then r=0:
    # C4[0] = 124, G[0] = PAY[0,0] = (0,0,8), so the two corrections differ hugely.
    a = b = c = d = r = 0
    C2 = C.copy()
    C2[a] -= 1
    C2[b] -= 1
    C4 = C2.copy()
    C4[c] -= 1
    C4[d] -= 1
    assert C4[r] >= 2
    pt = (a + b) % 10
    bt = (c + d) % 10
    assert TABLEAU[bt][r]
    G = np.empty((10, 3))
    for s in range(10):
        G[s, :] = pay[(pt + r) % 10, (bt + s) % 10, :]
    assert G[r, 2] != 0
    N5 = N - 5
    explicit = np.zeros(3)
    for s in range(10):
        copies = C4[s] - (1 if s == r else 0)
        explicit += copies * G[s] / N5
    correct = (C4 @ G - G[r]) / N5
    wrong = (C4 @ G - C4[r] * G[r]) / N5
    assert np.max(np.abs(correct - explicit)) <= TOL
    assert np.max(np.abs(wrong - explicit)) > 0.1
