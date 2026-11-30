"""The four betting arms and the illustration simulation.

The proposition (docs/proposition.md) says a predictable stake sequence cannot
change expected value. The simulation is an illustration of the distributional
consequences — variance, ruin, terminal-bankroll quantiles — not a second test
of the proposition. Hands are dealt from a real finite shoe by the exact rules;
the oracle arm additionally pays for an exact DP at every hand.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from .composition import caps, total_cards
from .ev import ev_batch, ev_reference
from .kelly import kelly_fraction
from .tableau import (
    COMMISSION,
    banker_draws,
    banker_draws_when_player_stands,
    is_natural,
    player_draws,
)

BANKER, PLAYER, TIE = 0, 1, 2
BANKER_PAYOFF = {BANKER: 1.0 - COMMISSION, PLAYER: -1.0, TIE: 0.0}
PLAYER_PAYOFF = {BANKER: -1.0, PLAYER: 1.0, TIE: 0.0}
TIE_PAYOFF = {BANKER: -1.0, PLAYER: -1.0, TIE: 8.0}
STRATEGIES = ("flat_banker", "martingale_banker", "proportional", "oracle_half_kelly")


def _outcome(banker_total: int, player_total: int) -> int:
    if banker_total > player_total:
        return BANKER
    if player_total > banker_total:
        return PLAYER
    return TIE


def play_hand(draw):
    """Deal one hand using ``draw()``; return ``(outcome, card_values)``."""
    b1 = draw()
    p1 = draw()
    b2 = draw()
    p2 = draw()
    cards = [b1, p1, b2, p2]
    pt = (p1 + p2) % 10
    bt = (b1 + b2) % 10
    if is_natural(pt, bt):
        return _outcome(bt, pt), cards
    if player_draws(pt):
        r = draw()
        cards.append(r)
        pt = (pt + r) % 10
        if banker_draws(bt, r):
            s = draw()
            cards.append(s)
            bt = (bt + s) % 10
    else:
        if banker_draws_when_player_stands(bt):
            s = draw()
            cards.append(s)
            bt = (bt + s) % 10
    return _outcome(bt, pt), cards


class Shoe:
    """A shuffled finite shoe; reshuffles only when a hand cannot be completed."""

    def __init__(self, decks: int, rng):
        self.decks = decks
        self.rng = rng
        self.cards = np.repeat(np.arange(10, dtype=np.int64), caps(decks))
        self.rng.shuffle(self.cards)
        self.pos = 0

    def remaining(self) -> int:
        return int(self.cards.size - self.pos)

    def reshuffle(self) -> None:
        self.rng.shuffle(self.cards)
        self.pos = 0

    def draw(self) -> int:
        if self.pos >= self.cards.size:
            self.reshuffle()
        value = int(self.cards[self.pos])
        self.pos += 1
        return value


class CompositionShoe:
    """A count-vector shoe for the oracle arm.

    The oracle needs the exact composition at bet time and the cards that leave
    the shoe, so this draws directly from the counts and decrements them.
    """

    def __init__(self, decks: int, rng):
        self.decks = decks
        self.rng = rng
        self.full = caps(decks)
        self.C = self.full.copy()

    def remaining(self) -> int:
        return int(self.C.sum())

    def reset(self) -> None:
        self.C = self.full.copy()

    def composition(self) -> np.ndarray:
        return self.C

    def draw(self) -> int:
        total = int(self.C.sum())
        if total <= 0:
            raise RuntimeError("empty shoe")
        r = self.rng.random() * total
        acc = 0
        for v in range(10):
            acc += int(self.C[v])
            if r < acc:
                self.C[v] -= 1
                return v
        # Floating-point fallback: return the last non-empty class.
        for v in range(9, -1, -1):
            if self.C[v] > 0:
                self.C[v] -= 1
                return v
        raise RuntimeError("empty shoe")


@dataclass
class SimResult:
    strategy: str
    trials: int
    hands: int
    mean_ev: float
    terminal_mean: float
    terminal_p05: float
    terminal_p95: float
    H_ruin: float
    total_staked: float
    stake_cap_binds_at: float
    terminal: list[float] = field(default_factory=list)

    def row(self) -> dict:
        return {
            "strategy": self.strategy,
            "trials": self.trials,
            "hands": self.hands,
            "mean_ev": self.mean_ev,
            "terminal_mean": self.terminal_mean,
            "terminal_p05": self.terminal_p05,
            "terminal_p95": self.terminal_p95,
            "H_ruin": self.H_ruin,
            "total_staked": self.total_staked,
            "stake_cap_binds_at": self.stake_cap_binds_at,
        }


def _aggregate(strategy, terminals, ruined, cap_binds, hands, total_staked, total_profit) -> SimResult:
    terminals = np.asarray(terminals, dtype=np.float64)
    return SimResult(
        strategy=strategy,
        trials=int(terminals.size),
        hands=int(hands),
        mean_ev=float(total_profit / total_staked) if total_staked > 0 else 0.0,
        terminal_mean=float(terminals.mean()),
        terminal_p05=float(np.percentile(terminals, 5)),
        terminal_p95=float(np.percentile(terminals, 95)),
        H_ruin=float(np.mean(ruined)),
        total_staked=float(total_staked),
        stake_cap_binds_at=float(np.median(cap_binds)) if cap_binds else float("nan"),
        terminal=[float(x) for x in terminals],
    )


def _arm_block(args):
    """Play one independent block of a cheap Banker arm.

    Each block owns its seed key, so running blocks in any process and collecting
    them in order reproduces the sequential result bitwise.
    """
    strategy, decks, hands, sim_seed, strategy_index, block, initial_bankroll = args
    rng = np.random.default_rng(
        np.random.SeedSequence(sim_seed, spawn_key=(strategy_index, block))
    )
    shoe = Shoe(decks, rng)
    bankroll = initial_bankroll
    stake = 1.0
    cap_bind = None
    total_staked = 0.0
    total_profit = 0.0
    played = 0
    for hand in range(hands):
        if shoe.remaining() < 6:
            shoe.reshuffle()
        outcome, _ = play_hand(shoe.draw)
        if strategy == "flat_banker":
            stake = 1.0
        elif strategy == "proportional":
            stake = min(100.0, max(1.0, 0.01 * bankroll))
            stake = math.floor(stake * 100.0) / 100.0
        if stake >= 100.0 - 1e-12 and cap_bind is None:
            cap_bind = hand + 1
        payoff = stake * BANKER_PAYOFF[outcome]
        bankroll += payoff
        total_staked += stake
        total_profit += payoff
        played += 1
        if strategy == "martingale_banker":
            if outcome == PLAYER:
                stake = min(2.0 * stake, 100.0)
            else:
                stake = 1.0
        if bankroll < 1.0:
            return bankroll, True, cap_bind, played, total_staked, total_profit
    return bankroll, False, cap_bind, played, total_staked, total_profit


def simulate_arm(
    strategy: str,
    decks: int = 8,
    trials: int = 100,
    hands: int = 10_000,
    sim_seed: int = 20261130,
    strategy_index: int = 0,
    initial_bankroll: float = 1000.0,
    workers: int = 1,
) -> SimResult:
    """Simulate a non-oracle Banker arm on real shoe draws."""
    if strategy not in ("flat_banker", "martingale_banker", "proportional"):
        raise ValueError(f"not a cheap arm: {strategy}")
    tasks = [
        (strategy, decks, hands, sim_seed, strategy_index, block, initial_bankroll)
        for block in range(trials)
    ]
    if workers <= 1:
        parts = [_arm_block(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            parts = list(pool.map(_arm_block, tasks))
    terminals = [p[0] for p in parts]
    ruined = [p[1] for p in parts]
    cap_binds = [p[2] for p in parts if p[2] is not None]
    played = sum(p[3] for p in parts)
    total_staked = sum(p[4] for p in parts)
    total_profit = sum(p[5] for p in parts)
    return _aggregate(
        strategy, terminals, ruined, cap_binds, played, total_staked, total_profit
    )


def oracle_stake(ev, bankroll: float, half: float = 0.5) -> tuple[int | None, float]:
    """Return ``(side, stake)`` for the exact composition edge ``ev``."""
    eb, ep, et = (float(x) for x in ev)
    if max(eb, ep) <= 1e-12:
        return None, 0.0
    p_b = -(eb + ep) / 0.05
    p_p = ep + p_b
    p_t = (1.0 + et) / 9.0
    if eb >= ep:
        side, P, L, b = BANKER, p_b, p_p, 1.0 - COMMISSION
    else:
        side, P, L, b = PLAYER, p_p, p_b, 1.0
    f = kelly_fraction(P, b, L)
    stake = min(100.0, max(1.0, half * f * bankroll))
    return side, stake


def _oracle_block(args):
    decks, hands, sim_seed, block, initial_bankroll = args
    rng = np.random.default_rng(np.random.SeedSequence(sim_seed, spawn_key=(3, block)))
    shoe = CompositionShoe(decks, rng)
    bankroll = initial_bankroll
    cap_bind = None
    total_staked = 0.0
    total_profit = 0.0
    played = 0
    for hand in range(hands):
        if shoe.remaining() < 6:
            shoe.reset()
        comp = shoe.composition()
        # The scalar DP is far faster than the batch kernel at M=1: the batch
        # kernel's fixed per-pair overhead dominates a single composition.
        ev = ev_reference(comp)
        side, stake = oracle_stake(ev, bankroll)
        if stake >= 100.0 - 1e-12 and cap_bind is None:
            cap_bind = hand + 1
        outcome, _ = play_hand(shoe.draw)
        if side is not None and stake > 0:
            payoff = stake * (BANKER_PAYOFF if side == BANKER else PLAYER_PAYOFF)[outcome]
            bankroll += payoff
            total_staked += stake
            total_profit += payoff
        played += 1
        if bankroll < 1.0:
            return bankroll, True, cap_bind, played, total_staked, total_profit
    return bankroll, False, cap_bind, played, total_staked, total_profit


def simulate_oracle(
    decks: int = 8,
    trials: int = 10,
    hands: int = 10_000,
    sim_seed: int = 20261130,
    strategy_index: int = 3,
    initial_bankroll: float = 1000.0,
    workers: int = 1,
) -> SimResult:
    """Simulate the exact-composition half-Kelly arm.

    Blocks are independent and each has its own seed key, so they can run in
    parallel without changing the result.
    """
    tasks = [(decks, hands, sim_seed, block, initial_bankroll) for block in range(trials)]
    if workers <= 1:
        parts = [_oracle_block(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            parts = list(pool.map(_oracle_block, tasks))
    terminals = [p[0] for p in parts]
    ruined = [p[1] for p in parts]
    cap_binds = [p[2] for p in parts if p[2] is not None]
    played = sum(p[3] for p in parts)
    total_staked = sum(p[4] for p in parts)
    total_profit = sum(p[5] for p in parts)
    return _aggregate(
        "oracle_half_kelly", terminals, ruined, cap_binds, played, total_staked, total_profit
    )


def simulate_outcomes(
    decks: int = 8,
    hands: int = 1_000_000,
    seed=20261130,
    bank: str = "banker",
) -> np.ndarray:
    """Synthetic outcome sequence with the full-shoe probabilities (tests only)."""
    from .composition import full_shoe

    ev = ev_batch(full_shoe(decks)[None, :], total_cards(decks))[0]
    eb, ep, et = (float(x) for x in ev)
    p_b = -(eb + ep) / 0.05
    p_p = ep + p_b
    p_t = (1.0 + et) / 9.0
    rng = np.random.default_rng(seed)
    return rng.choice(3, size=hands, p=[p_b, p_p, p_t])


def banker_sequence_totals(strategy: str, outcomes, initial_bankroll: float = 1000.0):
    """Return ``(total_profit, total_staked, hands_played)`` for a Banker arm.

    Running both arms on the same outcome sequence makes the proposition test
    paired: the conditional expectation ``m * total_staked`` is the same target,
    and the difference is a martingale.
    """
    outcomes = np.asarray(outcomes, dtype=np.int64)
    bankroll = initial_bankroll
    stake = 1.0
    total_staked = 0.0
    total_profit = 0.0
    stake_squares = 0.0
    played = 0
    for outcome in outcomes:
        if strategy == "flat_banker":
            stake = 1.0
        payoff = stake * BANKER_PAYOFF[int(outcome)]
        bankroll += payoff
        total_staked += stake
        total_profit += payoff
        stake_squares += stake * stake
        played += 1
        if strategy == "martingale_banker":
            if outcome == PLAYER:
                stake = min(2.0 * stake, 100.0)
            else:
                stake = 1.0
        if bankroll < 1.0:
            break
    return total_profit, total_staked, played, stake_squares


def simulate_banker_sequence(
    strategy: str,
    outcomes,
    initial_bankroll: float = 1000.0,
) -> tuple[float, int]:
    """Run a Banker arm on an existing outcome sequence.

    Returns ``(mean payoff per unit staked, hands played)``. Used by the
    proposition test so flat and martingale see exactly the same draws.
    """
    profit, staked, played, _ = banker_sequence_totals(strategy, outcomes, initial_bankroll)
    return (profit / staked if staked else 0.0), played
