"""Hand-checkable fixtures for the scalar expected-value DP.

Fixtures 1-4 are exact rationals from the specification; fixture 5 is the
published full-shoe value. The brute-force test enumerates every ordered card
sequence on a small stub and is independent of the pairwise aggregation.
"""

import random

import pytest

from baccarat_ceiling.composition import caps, full_shoe
from baccarat_ceiling.ev import ev_reference
from baccarat_ceiling.tableau import (
    banker_draws,
    banker_draws_when_player_stands,
    is_natural,
    player_draws,
)

TOL = 1e-12


def fixture_full_shoe_one_deck():
    return full_shoe(1)


def test_fixture_certain_tie():
    ev = ev_reference([6, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    assert ev == pytest.approx((0.0, 0.0, 8.0), abs=TOL)


def test_fixture_forces_third_cards():
    ev = ev_reference([0, 0, 0, 3, 3, 0, 0, 0, 0, 0])
    assert ev[0] == pytest.approx(-3 / 200, abs=TOL)
    assert ev[1] == pytest.approx(0.0, abs=TOL)
    assert ev[2] == pytest.approx(13 / 5, abs=TOL)


def test_fixture_largest_banker_edge():
    ev = ev_reference([0, 0, 0, 0, 0, 0, 0, 3, 3, 0])
    assert ev[0] == pytest.approx(14 / 25, abs=TOL)
    assert ev[1] == pytest.approx(-3 / 5, abs=TOL)
    assert ev[2] == pytest.approx(-1.0, abs=TOL)


def test_fixture_largest_best():
    ev = ev_reference([0, 0, 4, 2, 0, 0, 0, 0, 0, 0])
    assert ev[1] == pytest.approx(2 / 3, abs=TOL)
    assert max(ev[0], ev[1]) == pytest.approx(2 / 3, abs=TOL)
    assert ev[0] <= ev[1] + TOL


def test_fixture_full_shoe_one_deck():
    ev = ev_reference(fixture_full_shoe_one_deck())
    assert ev[0] == pytest.approx(-0.010117482890592, abs=TOL)
    assert ev[1] == pytest.approx(-0.012863724868016, abs=TOL)
    assert ev[2] == pytest.approx(-0.157461269286765, abs=TOL)


def _bruteforce_ev(comp):
    """Enumerate every ordered draw sequence with its exact probability.

    The deal order is fixed: Banker, Player, Banker, Player, then the Player's
    third card (if drawn), then the Banker's third card (if drawn). Terminal
    payoffs are weighted by the product of draw probabilities. This is a direct
    simulation of the rules, not a re-use of the pair aggregation.
    """
    C = [int(x) for x in comp]
    total = [0.0, 0.0, 0.0]

    def terminal(prob, pt, bt):
        if bt > pt:
            total[0] += prob * (1.0 - 0.05)
            total[1] += prob * -1.0
        elif pt > bt:
            total[0] += prob * -1.0
            total[1] += prob * 1.0
        # ties push on the main bets
        total[2] += prob * (8.0 if pt == bt else -1.0)

    def rec(n_remaining, cards, prob):
        if len(cards) == 4:
            pt = (cards[1] + cards[3]) % 10
            bt = (cards[0] + cards[2]) % 10
            if is_natural(pt, bt):
                terminal(prob, pt, bt)
                return
            if player_draws(pt):
                for r in range(10):
                    if C[r] == 0:
                        continue
                    pr = C[r] / n_remaining
                    C[r] -= 1
                    pt3 = (pt + r) % 10
                    if banker_draws(bt, r):
                        for s in range(10):
                            if C[s] == 0:
                                continue
                            ps = C[s] / (n_remaining - 1)
                            C[s] -= 1
                            terminal(prob * pr * ps, pt3, (bt + s) % 10)
                            C[s] += 1
                    else:
                        terminal(prob * pr, pt3, bt)
                    C[r] += 1
            else:
                if banker_draws_when_player_stands(bt):
                    for s in range(10):
                        if C[s] == 0:
                            continue
                        ps = C[s] / n_remaining
                        C[s] -= 1
                        terminal(prob * ps, pt, (bt + s) % 10)
                        C[s] += 1
                else:
                    terminal(prob, pt, bt)
            return

        # deal the next of the first four cards
        for v in range(10):
            if C[v] == 0:
                continue
            p = C[v] / n_remaining
            C[v] -= 1
            rec(n_remaining - 1, cards + [v], prob * p)
            C[v] += 1

    rec(sum(C), [], 1.0)
    return tuple(total)


def _small_stubs(count=20, max_cards=9):
    rng = random.Random(20261129)
    cap = caps(1)
    stubs = []
    while len(stubs) < count:
        comp = [0] * 10
        remaining = rng.randint(6, max_cards)
        for _ in range(remaining):
            choices = [v for v in range(10) if comp[v] < cap[v]]
            comp[rng.choice(choices)] += 1
        stubs.append(comp)
    return stubs


def test_bruteforce_agrees_on_small_stubs():
    for comp in _small_stubs():
        fast = ev_reference(comp)
        slow = _bruteforce_ev(comp)
        for a, b in zip(fast, slow):
            assert a == pytest.approx(b, abs=1e-12), comp


def test_probability_identities_hold():
    for comp in _small_stubs(count=5):
        eb, ep, et = ev_reference(comp)
        p_b = -(eb + ep) / 0.05
        p_p = ep + p_b
        p_t = (1 + et) / 9
        assert -1e-12 <= p_b <= 1 + 1e-12
        assert -1e-12 <= p_p <= 1 + 1e-12
        assert -1e-12 <= p_t <= 1 + 1e-12
        assert abs(p_b + p_p + p_t - 1.0) <= 1e-12
