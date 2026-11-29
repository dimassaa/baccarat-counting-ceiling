"""Reference exact expected value of one hand from a known composition.

This is the normative scalar DP of the specification (section 3.5). It is
deliberately unoptimised: the batch kernel is validated against it, so a
readability-first implementation is an asset, not a cost.
"""

from __future__ import annotations

from .tableau import COMMISSION, TABLEAU


def payoff_tensor(commission: float = COMMISSION):
    """Build the 10x10x3 payoff table ``PAY[pt][bt] = (banker, player, tie)``.

    Totals are modulo ten. Banker wins pay ``1 - commission``; ties push on the
    two main bets and pay 8:1 on the Tie ticket.
    """
    pay = []
    for pt in range(10):
        row = []
        for bt in range(10):
            if bt > pt:
                banker = 1.0 - commission
            elif bt < pt:
                banker = -1.0
            else:
                banker = 0.0
            if pt > bt:
                player = 1.0
            elif pt < bt:
                player = -1.0
            else:
                player = 0.0
            tie = 8.0 if pt == bt else -1.0
            row.append((banker, player, tie))
        pay.append(tuple(row))
    return tuple(pay)


def ev_reference(comp, commission: float = COMMISSION, tableau=TABLEAU):
    """Return ``(E_banker, E_player, E_tie)`` for a composition.

    ``comp`` is the ten-value count vector **at the moment of betting**, before
    any card of the current hand is dealt. The hand's four to six cards are
    integrated out here and must not be removed from ``comp`` first.

    The seven-stage draw tree is enumerated by two-card multisets. The function
    asserts that the terminal deal weights sum to one, which catches a missing
    branch.
    """
    C = [int(x) for x in comp]
    if len(C) != 10:
        raise ValueError("composition must have ten entries")
    if any(x < 0 for x in C):
        raise ValueError("composition counts must be non-negative")
    N = sum(C)
    if N < 6:
        raise ValueError(f"at least six cards are needed, got {N}")

    pay = payoff_tensor(commission)
    acc = [0.0, 0.0, 0.0]
    deal_weight = 0.0
    inv_first = 1.0 / (N * (N - 1))
    inv_second = 1.0 / ((N - 2) * (N - 3))

    for a in range(10):
        ca = C[a]
        if ca == 0:
            continue
        for b in range(a, 10):
            ways_p = ca * (ca - 1) if a == b else 2 * ca * C[b]
            if ways_p == 0:
                continue
            wp = ways_p * inv_first
            C2 = C.copy()
            C2[a] -= 1
            C2[b] -= 1
            pt = (a + b) % 10

            for c in range(10):
                if C2[c] == 0:
                    continue
                for d in range(c, 10):
                    ways_b = C2[c] * (C2[c] - 1) if c == d else 2 * C2[c] * C2[d]
                    if ways_b == 0:
                        continue
                    wb = ways_b * inv_second
                    C4 = C2.copy()
                    C4[c] -= 1
                    C4[d] -= 1
                    bt = (c + d) % 10
                    w = wp * wb

                    if pt >= 8 or bt >= 8:
                        p = pay[pt][bt]
                        acc[0] += w * p[0]
                        acc[1] += w * p[1]
                        acc[2] += w * p[2]
                        deal_weight += w
                        continue

                    if pt <= 5:
                        N4 = N - 4
                        for r in range(10):
                            cr = C4[r]
                            if cr == 0:
                                continue
                            pr = cr / N4
                            pt3 = (pt + r) % 10
                            C4[r] -= 1
                            if tableau[bt][r]:
                                N5 = N4 - 1
                                for s in range(10):
                                    cs = C4[s]
                                    if cs == 0:
                                        continue
                                    ps = cs / N5
                                    p = pay[pt3][(bt + s) % 10]
                                    ww = w * pr * ps
                                    acc[0] += ww * p[0]
                                    acc[1] += ww * p[1]
                                    acc[2] += ww * p[2]
                                    deal_weight += ww
                            else:
                                p = pay[pt3][bt]
                                ww = w * pr
                                acc[0] += ww * p[0]
                                acc[1] += ww * p[1]
                                acc[2] += ww * p[2]
                                deal_weight += ww
                            C4[r] += 1
                    else:  # player stands on 6,7
                        if bt <= 5:
                            N4 = N - 4
                            for s in range(10):
                                cs = C4[s]
                                if cs == 0:
                                    continue
                                p = pay[pt][(bt + s) % 10]
                                ww = w * (cs / N4)
                                acc[0] += ww * p[0]
                                acc[1] += ww * p[1]
                                acc[2] += ww * p[2]
                                deal_weight += ww
                        else:
                            p = pay[pt][bt]
                            acc[0] += w * p[0]
                            acc[1] += w * p[1]
                            acc[2] += w * p[2]
                            deal_weight += w

    if abs(deal_weight - 1.0) > 1e-9:
        raise AssertionError(f"deal weights sum to {deal_weight}, not 1")
    return acc[0], acc[1], acc[2]
