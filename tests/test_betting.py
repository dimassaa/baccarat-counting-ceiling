"""Rules conservation, the four arms, and the proposition as an empirical check.

The martingale test is deliberately not a test of a ratio: dividing by a random
stake total biases the ratio. It checks ``profit - m * staked``, which is the
martingale difference the proposition predicts has mean zero.
"""

import math

import numpy as np
import pytest

from baccarat_ceiling.betting import (
    BANKER,
    PLAYER,
    CompositionShoe,
    Shoe,
    banker_sequence_totals,
    oracle_stake,
    play_hand,
    simulate_arm,
    simulate_banker_sequence,
    simulate_oracle,
    simulate_outcomes,
)
from baccarat_ceiling.composition import caps, full_shoe
from baccarat_ceiling.ev import ev_batch


def _full_shoe_banker_moments():
    ev = ev_batch(full_shoe(8)[None, :], 416)[0]
    eb, ep, et = (float(x) for x in ev)
    p_b = -(eb + ep) / 0.05
    p_p = ep + p_b
    m = 0.95 * p_b - p_p
    var = 0.95**2 * p_b + 1.0**2 * p_p - m * m
    return m, var


def test_shoe_conservation():
    rng = np.random.default_rng(1)
    shoe = Shoe(8, rng)
    drawn = np.zeros(10, dtype=np.int64)
    hands = 0
    while shoe.remaining() >= 6:
        outcome, cards = play_hand(shoe.draw)
        assert outcome in (0, 1, 2)
        assert 4 <= len(cards) <= 6
        for card in cards:
            assert 0 <= card <= 9
            drawn[card] += 1
        hands += 1
    assert hands > 0
    assert int(drawn.sum()) + shoe.remaining() == 416

    comp_shoe = CompositionShoe(8, rng)
    start = comp_shoe.composition().copy()
    drawn2 = np.zeros(10, dtype=np.int64)
    for _ in range(200):
        drawn2[comp_shoe.draw()] += 1
    assert np.array_equal(start, comp_shoe.composition() + drawn2)
    comp_shoe.reset()
    assert np.array_equal(comp_shoe.composition(), caps(8))


def test_flat_arm_close_to_full_shoe():
    m, var = _full_shoe_banker_moments()
    result = simulate_arm("flat_banker", trials=10, hands=20_000, sim_seed=11)
    sd = math.sqrt(var / result.hands)
    assert abs(result.mean_ev - m) <= 4 * sd
    assert result.trials == 10
    assert result.hands == 200_000


def test_martingale_ev_equals_flat_ev():
    m, var = _full_shoe_banker_moments()
    outcomes = simulate_outcomes(8, 1_000_000, seed=20261130)
    # A large bankroll keeps the horizon bounded at 1e6 for both arms; ruin
    # stopping would depend on outcomes and violate the proposition's (A3).
    bank = 100_000.0
    profit_f, staked_f, hands_f, sumsq_f = banker_sequence_totals(
        "flat_banker", outcomes, bank
    )
    profit_m, staked_m, hands_m, sumsq_m = banker_sequence_totals(
        "martingale_banker", outcomes, bank
    )
    # Both arms see the same draws; each total is checked against its own
    # conditional expectation m * staked, with a four-sigma bound.
    assert abs(profit_f - m * staked_f) <= 4 * math.sqrt(var * sumsq_f)
    assert abs(profit_m - m * staked_m) <= 4 * math.sqrt(var * sumsq_m)
    assert hands_f == outcomes.size
    assert hands_m <= outcomes.size


def test_proposition_holds_on_random_predictable_stakes():
    m, var = _full_shoe_banker_moments()
    outcomes = simulate_outcomes(8, 200_000, seed=99)
    stakes = np.ones(outcomes.size, dtype=np.float64)
    for i in range(1, outcomes.size):
        stakes[i] = 1.0 + 2.0 * (outcomes[i - 1] == PLAYER)
    payoff = np.where(
        outcomes == 0, 0.95, np.where(outcomes == 1, -1.0, 0.0)
    )
    profit = float(np.sum(stakes * payoff))
    staked = float(np.sum(stakes))
    sd = math.sqrt(var * float(np.sum(stakes * stakes)))
    assert abs(profit - m * staked) <= 4 * sd


def test_oracle_stake_uses_the_better_side():
    side, stake = oracle_stake(np.array([0.075, -0.10, -0.10]), 1000.0)
    assert side == BANKER
    assert 1.0 <= stake <= 100.0
    side, stake = oracle_stake(np.array([-0.0125, -0.010, -0.010]), 1000.0)
    assert side is None
    assert stake == 0.0


def test_oracle_arm_reports_structure():
    result = simulate_oracle(trials=1, hands=100, sim_seed=3, workers=1)
    assert result.trials == 1
    assert result.hands == 100
    assert len(result.terminal) == 1
    assert 0.0 <= result.H_ruin <= 1.0
    assert math.isfinite(result.mean_ev)
    assert result.total_staked >= 0.0
