"""Reference exact expected value of one hand from a known composition.

This is the normative scalar DP of the specification (section 3.5). It is
deliberately unoptimised: the batch kernel is validated against it, so a
readability-first implementation is an asset, not a cost.
"""

from __future__ import annotations

import numpy as np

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


_PAIRS = tuple((a, b) for a in range(10) for b in range(a, 10))
_MASKS = []
for _a, _b in _PAIRS:
    _m = np.zeros(10, dtype=np.int64)
    _m[_a] += 1
    _m[_b] += 1
    _MASKS.append(_m)
_MASKS = np.stack(_MASKS)


def _payoff_array(commission: float) -> np.ndarray:
    """Numpy form of :func:`payoff_tensor` with shape (10, 10, 3)."""
    pay = np.empty((10, 10, 3), dtype=np.float64)
    for pt in range(10):
        for bt in range(10):
            if bt > pt:
                pay[pt, bt, 0] = 1.0 - commission
            elif bt < pt:
                pay[pt, bt, 0] = -1.0
            else:
                pay[pt, bt, 0] = 0.0
            if pt > bt:
                pay[pt, bt, 1] = 1.0
            elif pt < bt:
                pay[pt, bt, 1] = -1.0
            else:
                pay[pt, bt, 1] = 0.0
            pay[pt, bt, 2] = 8.0 if pt == bt else -1.0
    return pay


def _tableau_array(tableau) -> np.ndarray:
    """Return the 8x10 Banker policy as a boolean array."""
    arr = np.asarray(tableau, dtype=bool)
    if arr.shape == (10, 10):
        arr = arr[:8]
    if arr.shape != (8, 10):
        raise ValueError(f"tableau must be 8x10 or 10x10, got {arr.shape}")
    return arr


def _ways(C: np.ndarray, a: int, b: int) -> np.ndarray:
    if a == b:
        return C[:, a] * (C[:, a] - 1)
    return 2 * C[:, a] * C[:, b]


def ev_batch(
    C,
    n_remaining: int | None = None,
    commission: float = COMMISSION,
    tableau=TABLEAU,
) -> np.ndarray:
    """Vectorised exact EV for a batch of compositions.

    ``C`` has shape ``(M, 10)`` and every row must sum to the same
    ``n_remaining``. Returns ``(M, 3)`` columns ``(E_banker, E_player, E_tie)``.
    The single-card correction in the Banker-draw branch is ``G[r]``, not
    ``C4[:, r] * G[r]``: ``C5 = C4 - e_r`` removes one copy, not ``C4[r]`` copies.
    """
    C = np.asarray(C, dtype=np.int64)
    if C.ndim == 1:
        C = C[None, :]
    if C.ndim != 2 or C.shape[1] != 10:
        raise ValueError(f"C must have shape (M, 10), got {C.shape}")
    M = C.shape[0]
    N = int(C[0].sum()) if n_remaining is None else int(n_remaining)
    if N < 6:
        raise ValueError(f"at least six cards are needed, got {N}")
    if not np.all(C.sum(axis=1) == N):
        raise ValueError("every composition must sum to n_remaining")

    pay = _payoff_array(commission)
    table = _tableau_array(tableau)

    draw_cache: dict[tuple[int, int, int], np.ndarray] = {}
    stand_cache: dict[tuple[int, int], np.ndarray] = {}

    def g_draw(pt: int, bt: int, r: int) -> np.ndarray:
        key = (pt, bt, r)
        g = draw_cache.get(key)
        if g is None:
            g = np.empty((10, 3), dtype=np.float64)
            for s in range(10):
                g[s, :] = pay[(pt + r) % 10, (bt + s) % 10, :]
            draw_cache[key] = g
        return g

    def g_stand(pt: int, bt: int) -> np.ndarray:
        key = (pt, bt)
        g = stand_cache.get(key)
        if g is None:
            g = np.empty((10, 3), dtype=np.float64)
            for s in range(10):
                g[s, :] = pay[pt, (bt + s) % 10, :]
            stand_cache[key] = g
        return g

    def contract(counts: np.ndarray, g: np.ndarray) -> np.ndarray:
        # Explicit fixed-order sum instead of C4 @ g. A BLAS matmul may sum in a
        # different order for a different number of rows, which would break the
        # bitwise chunk-size invariance; ten elementwise adds cannot.
        out = np.zeros((counts.shape[0], 3), dtype=np.float64)
        for s in range(10):
            out += counts[:, s, None] * g[s]
        return out

    acc = np.zeros((M, 3), dtype=np.float64)
    inv_first = 1.0 / (N * (N - 1))
    inv_second = 1.0 / ((N - 2) * (N - 3))
    N4 = N - 4
    N5 = N - 5

    for ip, (a, b) in enumerate(_PAIRS):
        wp = _ways(C, a, b) * inv_first
        if not np.any(wp):
            continue
        C2 = C - _MASKS[ip]
        pt = (a + b) % 10

        for jp, (c, d) in enumerate(_PAIRS):
            wb = _ways(C2, c, d) * inv_second
            w = wp * wb
            if not np.any(w):
                continue
            C4 = C2 - _MASKS[jp]
            bt = (c + d) % 10

            if pt >= 8 or bt >= 8:
                acc += w[:, None] * pay[pt, bt][None, :]
                continue

            if pt <= 5:
                for r in range(10):
                    pr = C4[:, r] / N4
                    if not np.any(pr):
                        continue
                    if table[bt, r]:
                        g = g_draw(pt, bt, r)
                        inner = (contract(C4, g) - g[r]) / N5
                    else:
                        inner = pay[(pt + r) % 10, bt][None, :]
                    acc += (w * pr)[:, None] * inner
            else:  # player stands on 6,7
                if bt <= 5:
                    g = g_stand(pt, bt)
                    acc += w[:, None] * contract(C4, g) / N4
                else:
                    acc += w[:, None] * pay[pt, bt][None, :]

    return acc


def ev_batch_chunked(
    C,
    n_remaining: int | None = None,
    chunk: int = 10_000,
    commission: float = COMMISSION,
    tableau=TABLEAU,
) -> np.ndarray:
    """Compute :func:`ev_batch` in fixed-size contiguous chunks.

    Rows are independent, so the chunk size cannot change the result bitwise.
    Fixed chunking is what lets one worker and many workers agree byte for byte.
    """
    C = np.asarray(C, dtype=np.int64)
    if C.ndim == 1:
        C = C[None, :]
    if chunk < 1:
        raise ValueError("chunk must be positive")
    if C.shape[0] <= chunk:
        return ev_batch(C, n_remaining, commission, tableau)
    out = np.empty((C.shape[0], 3), dtype=np.float64)
    for start in range(0, C.shape[0], chunk):
        stop = min(start + chunk, C.shape[0])
        out[start:stop] = ev_batch(C[start:stop], n_remaining, commission, tableau)
    return out
