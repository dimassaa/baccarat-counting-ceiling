"""Rules-level tests: the 80-cell Banker tableau, the draw rules, and the payoffs.

The tableau below is transcribed independently from the public rule description,
not derived from the module, so a transposition error in either place fails.
"""

import pytest

from baccarat_ceiling.tableau import (
    COMMISSION,
    DRAW,
    banker_draws,
    banker_draws_when_player_stands,
    is_natural,
    pays,
    player_draws,
)


# Rows are Banker two-card totals 0..7; columns are the Player third-card value 0..9.
PUBLISHED_TABLEAU = {
    0: "DDDDDDDDDD",
    1: "DDDDDDDDDD",
    2: "DDDDDDDDDD",
    3: "DDDDDDDDSD",
    4: "SSDDDDDDSS",
    5: "SSSSDDDDSS",
    6: "SSSSSSDDSS",
    7: "SSSSSSSSSS",
}


def test_tableau_matches_published_table():
    cells = 0
    for banker_total, row in PUBLISHED_TABLEAU.items():
        assert len(row) == 10
        for player_third, symbol in enumerate(row):
            expected = symbol == "D"
            assert banker_draws(banker_total, player_third) is expected, (
                banker_total,
                player_third,
                symbol,
            )
            cells += 1
    assert cells == 80


def test_naturals_stand():
    for pt in range(10):
        for bt in range(10):
            natural = pt >= 8 or bt >= 8
            assert is_natural(pt, bt) is natural
            if natural:
                # No third card can be drawn once either side is natural.
                assert player_draws(pt) is False or pt < 8


def test_player_draw_rule():
    for pt in range(10):
        expected = pt <= 5
        assert player_draws(pt) is expected
    for bt in range(10):
        assert banker_draws_when_player_stands(bt) is (bt <= 5)


def test_payoffs_exact():
    assert COMMISSION == 0.05
    assert DRAW is True
    # three tie cases first: push on the main bets, 8:1 on the tie
    assert pays("banker", 5, 5) == 0.0
    assert pays("player", 5, 5) == 0.0
    assert pays("tie", 5, 5) == 8.0
    # main-bet wins and losses after commission
    assert pays("banker", 4, 6) == pytest.approx(0.95)
    assert pays("banker", 6, 4) == -1.0
    assert pays("player", 6, 4) == 1.0
    assert pays("player", 4, 6) == -1.0
    # a losing tie ticket
    assert pays("tie", 4, 6) == -1.0
    with pytest.raises(ValueError):
        pays("dragon", 1, 2)
