"""The exact punto banco rule set: tableau, draw rules, and payoff values.

The three payoff vectors are the whole interface the expected-value engine needs.
Keeping them here, next to the drawing rules, makes a rule change a one-file edit
and keeps the engine free of magic constants.
"""

from __future__ import annotations

COMMISSION = 0.05
DRAW = True
STAND = False

#: Banker's third-card policy. Rows are Banker two-card totals 0..7; the columns
#: are the Player's third-card value 0..9. Totals 8 and 9 never reach this table:
#: a natural ends the hand first (see :func:`is_natural`).
TABLEAU: tuple[tuple[bool, ...], ...] = (
    tuple(True for _ in range(10)),                       # 0
    tuple(True for _ in range(10)),                       # 1
    tuple(True for _ in range(10)),                       # 2
    tuple(True if t != 8 else False for t in range(10)),   # 3
    tuple(False if t in (0, 1, 8, 9) else True for t in range(10)),  # 4
    tuple(True if 4 <= t <= 7 else False for t in range(10)),        # 5
    tuple(True if t in (6, 7) else False for t in range(10)),        # 6
    tuple(False for _ in range(10)),                      # 7
)

BANKER = "banker"
PLAYER = "player"
TIE = "tie"
BETS = (BANKER, PLAYER, TIE)


def banker_draws(banker_total: int, player_third: int) -> bool:
    """Return whether the Banker draws after the Player's third card ``player_third``.

    Only Banker two-card totals 0..7 are legal arguments; 8 and 9 are naturals and
    never consult the tableau. The function raises for out-of-range totals so a
    caller cannot silently index a non-existent rule.
    """
    if not 0 <= banker_total <= 9:
        raise ValueError(f"banker total out of range: {banker_total}")
    if not 0 <= player_third <= 9:
        raise ValueError(f"player third card out of range: {player_third}")
    if banker_total >= 8:
        return STAND
    return TABLEAU[banker_total][player_third]


def is_natural(player_total: int, banker_total: int) -> bool:
    """A two-card total of 8 or 9 on either side ends the hand immediately."""
    return player_total >= 8 or banker_total >= 8


def player_draws(player_total: int) -> bool:
    """The Player draws on 0..5 and stands on 6,7 (8,9 are natural and excluded)."""
    return player_total <= 5


def banker_draws_when_player_stands(banker_total: int) -> bool:
    """Rule 4 is not the tableau: after a Player stand the Banker draws on 0..5.

    For Banker totals 3, 4 and 5 this differs from the tableau, which is why the
    two rules must stay separate functions.
    """
    return banker_total <= 5


def pays(bet: str, player_total: int, banker_total: int) -> float:
    """Return the profit per unit staked on ``bet`` for the two final totals.

    ``player_total`` and ``banker_total`` are totals modulo ten after the last
    card. Ties push on Banker and Player; the Tie ticket pays 8:1.
    """
    if bet == BANKER:
        if banker_total > player_total:
            return 1.0 - COMMISSION
        if banker_total < player_total:
            return -1.0
        return 0.0
    if bet == PLAYER:
        if player_total > banker_total:
            return 1.0
        if player_total < banker_total:
            return -1.0
        return 0.0
    if bet == TIE:
        return 8.0 if player_total == banker_total else -1.0
    raise ValueError(f"unknown bet: {bet!r}")
