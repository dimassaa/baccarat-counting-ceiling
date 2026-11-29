"""The validation gate: published numbers the engine must reproduce.

The gate is a hard blocker. It compares the engine against three independent
published objects: 15-digit full-shoe expected values, exact 8-deck outcome
integers, and the 8-deck single-card removal effects. A failure means the
engine is wrong, not that the published value is wrong, so the campaign must
stop.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .composition import caps
from .ev import ev_batch
from .tableau import TABLEAU

FULL_SHOE_PUBLISHED = {
    1: {"player": -0.012863724868016, "banker": -0.010117482890592, "tie": -0.157461269286765},
    2: {"player": -0.012564583729237, "banker": -0.010389052998346, "tie": -0.150227968366401},
    4: {"player": -0.012421126319243, "banker": -0.010516947490797, "tie": -0.145916434741219},
    6: {"player": -0.012374148986447, "banker": -0.010558486954819, "tie": -0.144381597977809},
    8: {"player": -0.012350813289166, "banker": -0.010579057842472, "tie": -0.143596287787236},
}

OUTCOME_COUNTS_PUBLISHED = {
    "banker": 2_292_252_566_437_888,
    "player": 2_230_518_282_592_256,
    "tie": 475_627_426_473_216,
}

# Effect of removing one card from an 8-deck shoe, in units of 1e-7 of EV.
# Row v is the removed value (0 is the ten-value card). Source: appendix 2's
# count-adjustment table.
REMOVAL_EFFECTS = {
    0: {"banker": 188, "player": -178, "tie": 5129},
    1: {"banker": 440, "player": -448, "tie": 1293},
    2: {"banker": 522, "player": -543, "tie": -2392},
    3: {"banker": 649, "player": -672, "tie": -2141},
    4: {"banker": 1157, "player": -1195, "tie": -2924},
    5: {"banker": -827, "player": 841, "tie": -2644},
    6: {"banker": -1132, "player": 1128, "tie": -11595},
    7: {"banker": -827, "player": 817, "tie": -10914},
    8: {"banker": -502, "player": 533, "tie": 6543},
    9: {"banker": -231, "player": 249, "tie": 4260},
}

BASICS_SPOT = {
    "1_deck_banker": -0.010117,
    # The specification's section 9.3 row labels the 8-deck tie value
    # (-0.143596287787236) as "6-deck". The basics page prints -0.144382 for six
    # decks and -0.143596 for eight; this check uses the six-deck value and the
    # 15-digit gate above already covers eight decks. Reported to the controller.
    "6_deck_tie": -0.144382,
}

BET_INDEX = {"banker": 0, "player": 1, "tie": 2}
COLUMNS = ["deck", "bet", "source", "engine_ev", "published_ev", "abs_diff", "tolerance", "pass"]


@dataclass
class GateRow:
    deck: int
    bet: str
    source: str
    engine_ev: float
    published_ev: float
    abs_diff: float
    tolerance: float
    passed: bool


@dataclass
class GateCheck:
    name: str
    passed: bool
    detail: str


@dataclass
class GateReport:
    rows: list[GateRow] = field(default_factory=list)
    checks: list[GateCheck] = field(default_factory=list)
    outcome_counts: dict = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.rows) and all(c.passed for c in self.checks)


def _falling_factorial(n: int, k: int) -> int:
    out = 1
    for i in range(k):
        out *= n - i
    return out


def outcome_counts(comp) -> dict[str, int]:
    """Exact number of ordered 6-card deals producing each outcome.

    Every ordered six-card sequence from the shoe has probability ``1/(N)_6``,
    so the outcome probability is the count over ``(N)_6``. The pair loops count
    ordered two-card groups, and the branch factors count the remaining ordered
    choices. This is integer arithmetic: the result is exact, not rounded.
    """
    C = [int(x) for x in comp]
    N = sum(C)
    if N < 6:
        raise ValueError("at least six cards are needed")
    counts = {"banker": 0, "player": 0, "tie": 0}

    def classify(pt, bt):
        if bt > pt:
            return "banker"
        if pt > bt:
            return "player"
        return "tie"

    def add(outcome, n):
        counts[outcome] += n

    for a in range(10):
        for b in range(a, 10):
            ways_p = C[a] * (C[a] - 1) if a == b else 2 * C[a] * C[b]
            if not ways_p:
                continue
            C2 = C.copy()
            C2[a] -= 1
            C2[b] -= 1
            pt = (a + b) % 10
            for c in range(10):
                for d in range(c, 10):
                    ways_b = C2[c] * (C2[c] - 1) if c == d else 2 * C2[c] * C2[d]
                    if not ways_b:
                        continue
                    W4 = ways_p * ways_b
                    C4 = C2.copy()
                    C4[c] -= 1
                    C4[d] -= 1
                    bt = (c + d) % 10

                    if pt >= 8 or bt >= 8:
                        add(classify(pt, bt), W4 * (N - 4) * (N - 5))
                        continue

                    if pt <= 5:
                        for r in range(10):
                            cr = C4[r]
                            if not cr:
                                continue
                            C4[r] -= 1
                            pt3 = (pt + r) % 10
                            if TABLEAU[bt][r]:
                                for s in range(10):
                                    cs = C4[s]
                                    if cs:
                                        add(classify(pt3, (bt + s) % 10), W4 * cr * cs)
                            else:
                                add(classify(pt3, bt), W4 * cr * (N - 5))
                            C4[r] += 1
                    else:  # player stands on 6,7
                        if bt <= 5:
                            for s in range(10):
                                cs = C4[s]
                                if cs:
                                    add(classify(pt, (bt + s) % 10), W4 * cs * (N - 5))
                        else:
                            add(classify(pt, bt), W4 * (N - 4) * (N - 5))
    return counts


def run_gate(published: dict | None = None) -> GateReport:
    """Run every hard validation check and return the report.

    ``published`` may override the module constants; tests use that to prove the
    gate can fail. A campaign never passes an override.
    """
    pub = published or {}
    full = pub.get("full_shoe", FULL_SHOE_PUBLISHED)
    removal = pub.get("removal", REMOVAL_EFFECTS)
    counts_pub = pub.get("outcome_counts", OUTCOME_COUNTS_PUBLISHED)
    basics = pub.get("basics", BASICS_SPOT)

    report = GateReport()

    for decks in (1, 2, 4, 6, 8):
        comp = caps(decks)[None, :]
        ev = ev_batch(comp, 52 * decks)[0]
        for bet, idx in BET_INDEX.items():
            engine = float(ev[idx])
            target = float(full[decks][bet])
            diff = abs(engine - target)
            report.rows.append(
                GateRow(decks, bet, "woo_1to12", engine, target, diff, 1e-9, diff <= 1e-9)
            )

    full8 = ev_batch(caps(8)[None, :], 416)[0]
    for value in range(10):
        comp = caps(8)
        comp[value] -= 1
        ev = ev_batch(comp[None, :], 415)[0]
        effect = (ev - full8) * 1e7
        for bet, idx in BET_INDEX.items():
            engine = float(effect[idx])
            target = float(removal[value][bet])
            diff = abs(engine - target)
            report.rows.append(
                GateRow(
                    8,
                    bet,
                    "appendix2_effect_x1e7",
                    engine,
                    target,
                    diff,
                    1.0,
                    diff <= 1.0,
                )
            )

    exact = outcome_counts(caps(8))
    report.outcome_counts = exact
    total_published = 4_998_398_275_503_360
    total_engine = _falling_factorial(416, 6)
    for bet in ("banker", "player", "tie"):
        report.checks.append(
            GateCheck(
                f"outcome_count_{bet}",
                exact[bet] == counts_pub[bet],
                f"engine {exact[bet]} vs published {counts_pub[bet]}",
            )
        )
    report.checks.append(
        GateCheck(
            "outcome_count_total",
            total_engine == total_published,
            f"(416)_6 = {total_engine} vs published {total_published}",
        )
    )
    report.checks.append(
        GateCheck(
            "outcome_count_sum",
            sum(exact.values()) == total_engine,
            f"sum of outcomes {sum(exact.values())} vs (416)_6 {total_engine}",
        )
    )

    # The EV inversion is the independent sign check: a commission applied to the
    # wrong side survives an EV gate but fails this identity.
    eb, ep, et = (float(x) for x in full8)
    p_b = -(eb + ep) / 0.05
    p_p = ep + p_b
    p_t = (1 + et) / 9
    report.checks.append(
        GateCheck(
            "ev_inversion_probabilities",
            abs(p_b + p_p + p_t - 1.0) <= 1e-12
            and min(p_b, p_p, p_t) >= -1e-12
            and max(p_b, p_p, p_t) <= 1 + 1e-12,
            f"P_B={p_b!r}, P_P={p_p!r}, P_T={p_t!r}",
        )
    )

    for key, decks, bet in (("1_deck_banker", 1, "banker"), ("6_deck_tie", 6, "tie")):
        ev = ev_batch(caps(decks)[None, :], 52 * decks)[0]
        engine = float(ev[BET_INDEX[bet]])
        target = float(basics[key])
        diff = abs(engine - target)
        report.checks.append(
            GateCheck(
                key,
                diff <= 5e-7,
                f"engine {engine} vs printed 5-decimal {target} (diff {diff})",
            )
        )

    return report


def report_rows(report: GateReport) -> list[dict]:
    return [
        {
            "deck": r.deck,
            "bet": r.bet,
            "source": r.source,
            "engine_ev": r.engine_ev,
            "published_ev": r.published_ev,
            "abs_diff": r.abs_diff,
            "tolerance": r.tolerance,
            "pass": r.passed,
        }
        for r in report.rows
    ]
