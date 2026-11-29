"""Kelly closed forms, push correction, growth maximisation, and error cost."""

import math

import pytest

from baccarat_ceiling.kelly import (
    eps_zero_growth,
    error_effect,
    growth,
    kelly_fraction,
    kelly_fraction_push,
    tie_edge,
    tie_error_threshold,
    tie_kelly,
)


def _numeric_argmax(P, b, L):
    lo, hi = 0.0, 0.999
    for _ in range(200):
        m1 = lo + (hi - lo) / 3.0
        m2 = hi - (hi - lo) / 3.0
        if growth(m1, P, b, L) < growth(m2, P, b, L):
            lo = m1
        else:
            hi = m2
    return 0.5 * (lo + hi)


def test_kelly_matches_closed_form():
    for P, b, L in ((0.51, 1.0, 0.49), (0.53, 0.95, 0.44), (0.40, 2.0, 0.55)):
        f_star = kelly_fraction(P, b, L)
        numeric = _numeric_argmax(P, b, L)
        assert f_star == pytest.approx(numeric, abs=1e-5)


def test_log_growth_maximised_at_f_star():
    for P, b, L in ((0.51, 1.0, 0.49), (0.53, 0.95, 0.44)):
        f_star = kelly_fraction(P, b, L)
        best = growth(f_star, P, b, L)
        for f in (0.0, 0.001, 0.01, 0.02, 0.05, 0.1, 0.2, 0.4):
            assert growth(f, P, b, L) <= best + 1e-12
    # A negative-edge bet is maximised at zero, not at a negative fraction.
    P, b, L = 0.45, 1.0, 0.55
    assert kelly_fraction(P, b, L) < 0
    for f in (0.0, 0.01, 0.05, 0.1):
        assert growth(f, P, b, L) <= growth(0.0, P, b, L) + 1e-15


def test_push_corrected_kelly():
    # T=0.1 means L=0.4; (0.5 - 0.4)/(1*0.9) = 1/9.
    assert kelly_fraction_push(0.5, 1.0, 0.1) == pytest.approx(1 / 9)
    assert kelly_fraction_push(0.5, 1.0, 0.0) == pytest.approx(0.0)
    assert kelly_fraction(0.5, 1.0, 0.5) == pytest.approx(0.0)


def test_tie_kelly_uses_edge_over_nine():
    P = 0.12
    edge = tie_edge(P)
    assert edge == pytest.approx(9 * P - 1)
    assert tie_kelly(P) == pytest.approx(edge / 8)
    assert tie_error_threshold(edge) == pytest.approx(edge / 9)
    # The error that doubles the fraction is exactly e/9 for the 8:1 Tie.
    assert eps_zero_growth(P, 8.0, 1 - P) == pytest.approx(edge / 9)
    # A fair tie has zero edge and zero fraction.
    assert tie_edge(1 / 9) == pytest.approx(0.0)
    assert tie_kelly(1 / 9) == pytest.approx(0.0)


def test_error_cost_is_second_order():
    P, b, L = 0.51, 1.0, 0.49
    result = error_effect(P, b, L, 0.001)
    assert result["loss"] > 0
    assert result["loss"] == pytest.approx(result["loss_second_order"], rel=0.2)
    # A tenfold smaller error costs about a hundredfold less growth.
    small = error_effect(P, b, L, 0.0001)
    assert small["loss"] < result["loss"] / 50
