"""Ceiling cells, the weighted curve, crossings, and tie summaries.

A cell is one ``(deck, penetration)`` pair. The one-deck cells are exhaustive
censuses; every other cell is a hypergeometric sample. The distinction is
carried in ``method`` and ``coverage`` and never hidden: the one-deck exact
claim covers four named depths only.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from .census import count_at, enumerate_at, log_weight, weights_at, weighted_quantiles
from .composition import caps, total_cards
from .ev import ev_batch
from .sampling import sample_compositions
from .stats import bootstrap_quantile, wilson
from .tableau import COMMISSION, TABLEAU

DECKS = (1, 2, 4, 6, 8)
PENETRATIONS = (0.25, 0.5, 0.75, 0.9)
MASTER_SEED = 20261129


def depth(decks: int, p: float, penetration_mode: str = "nominal") -> int:
    """Return the cards removed at nominal penetration ``p``.

    ``n = min(round(p*52d), 52d-6)``. The cap exists because a hand may need six
    cards. ``penetration_mode="hands"`` rounds down to a whole number of mean
    hands (5.09 cards) for robustness check 4.
    """
    if decks < 1:
        raise ValueError("decks must be positive")
    total = total_cards(decks)
    if not 0.0 <= p <= 1.0:
        raise ValueError("penetration must lie in [0, 1]")
    if penetration_mode == "nominal":
        n = int(round(p * total))
    elif penetration_mode == "hands":
        n = int(math.floor((p * total) / 5.09) * 5.09)
    else:
        raise ValueError(f"unknown penetration mode: {penetration_mode}")
    return max(0, min(n, total - 6))


@dataclass
class CellSummary:
    deck: int
    penetration_nominal: float
    penetration_achieved: float
    n_removed: int
    method: str
    coverage: int
    mean_best: float
    sd_best: float
    p50: float
    p90: float
    p99: float
    p999: float
    atom_zero: float
    pi_positive: float
    pi_lo: float
    pi_hi: float
    max_best: float
    max_best_weight: float
    max_best_at_M_half: float
    p99_lo: float
    p99_hi: float


@dataclass
class CellResult:
    summary: CellSummary
    comps: np.ndarray
    ev: np.ndarray
    weights: np.ndarray
    best: np.ndarray
    tie: np.ndarray
    extremes: list[dict] = field(default_factory=list)


def _mc_task(args):
    decks, n_removed, size, seed, commission, tableau = args
    comps = sample_compositions(decks, n_removed, size, seed)
    ev = ev_batch(comps, total_cards(decks) - n_removed, commission, tableau)
    return comps, ev


def _census_task(args):
    comps, remaining, commission, tableau = args
    return ev_batch(comps, remaining, commission, tableau)


def _run(tasks, fn, workers: int):
    if workers <= 1:
        return [fn(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, tasks))


def _d_index(decks: int) -> int:
    return DECKS.index(decks)


def _p_index(p: float) -> int:
    if p in PENETRATIONS:
        return PENETRATIONS.index(p)
    # Off-grid penetrations (bisection, tests) still need a deterministic key.
    return 100 + int(round(p * 1000))


def _cell_data(
    decks: int,
    p: float,
    mode: str,
    M: int | None,
    master_seed: int,
    chunk_size: int,
    workers: int,
    commission: float,
    tableau,
    penetration_mode: str,
    seed_key,
):
    n = depth(decks, p, penetration_mode)
    remaining = total_cards(decks) - n
    if mode == "census":
        comps = enumerate_at(decks, n)
        w = weights_at(decks, n, comps)
        tasks = [
            (comps[start : start + chunk_size], remaining, commission, tableau)
            for start in range(0, comps.shape[0], chunk_size)
        ]
        parts = _run(tasks, _census_task, workers)
        ev = parts[0] if len(parts) == 1 else np.concatenate(parts, axis=0)
        return comps, ev, w, n, "census", comps.shape[0]

    if mode != "mc":
        raise ValueError(f"unknown mode: {mode}")
    if M is None or M <= 0:
        raise ValueError("MC mode requires a positive M")
    key_prefix = seed_key if seed_key is not None else (_d_index(decks), _p_index(p))
    tasks = []
    for ci, start in enumerate(range(0, M, chunk_size)):
        size = min(chunk_size, M - start)
        seed = np.random.SeedSequence(master_seed, spawn_key=tuple(key_prefix) + (ci,))
        tasks.append((decks, n, size, seed, commission, tableau))
    parts = _run(tasks, _mc_task, workers)
    comps = np.concatenate([part[0] for part in parts], axis=0)
    ev = np.concatenate([part[1] for part in parts], axis=0)
    w = np.full(comps.shape[0], 1.0 / comps.shape[0], dtype=np.float64)
    return comps, ev, w, n, "mc", comps.shape[0]


def cell(
    decks: int,
    p: float,
    M: int | None = None,
    mode: str = "auto",
    master_seed: int = MASTER_SEED,
    chunk_size: int = 5000,
    workers: int = 1,
    commission: float = COMMISSION,
    tableau=TABLEAU,
    penetration_mode: str = "nominal",
    seed_key=None,
    bootstrap_B: int = 2000,
) -> CellResult:
    """Compute one ceiling cell.

    ``mode="census"`` enumerates the full support at the depth; ``mode="mc"``
    draws ``M`` hypergeometric stubs in fixed chunks. ``mode="auto"`` uses the
    census for one deck and sampling otherwise.
    """
    if mode == "auto":
        mode = "census" if decks == 1 else "mc"
    comps, ev, w, n, method, coverage = _cell_data(
        decks,
        p,
        mode,
        M,
        master_seed,
        chunk_size,
        workers,
        commission,
        tableau,
        penetration_mode,
        seed_key,
    )

    best_raw = np.maximum(ev[:, 0], ev[:, 1])
    if method == "mc" and best_raw.size >= 2:
        # K at M/2 uses the first half of the draw in chunk order, before the
        # lexical sort; sorting first would bias the half sample toward low cards.
        half_max = float(np.max(best_raw[: best_raw.size // 2]))
    else:
        half_max = float(best_raw.max())

    order = np.lexsort(comps.T[::-1])
    comps = comps[order]
    ev = ev[order]
    w = w[order]
    best = np.maximum(ev[:, 0], ev[:, 1])
    tie = ev[:, 2]

    mean_best = float(np.sum(w * best))
    sd_best = float(math.sqrt(np.sum(w * (best - mean_best) ** 2)))
    qs = (0.5, 0.9, 0.99, 0.999)
    if method == "census":
        quantiles = weighted_quantiles(best, w, qs)
        pi = float(np.sum(w[best > 1e-12]))
        atom = float(np.sum(w[np.abs(best) <= 1e-12]))
        pi_lo = pi_hi = pi
        p99_lo = p99_hi = float(quantiles[2])
    else:
        quantiles = np.quantile(best, qs, method="inverted_cdf")
        positive = best > 1e-12
        k = int(np.sum(positive))
        pi = k / best.size
        atom = float(np.sum(np.abs(best) <= 1e-12) / best.size)
        pi_lo, pi_hi = wilson(k, best.size)
        key = seed_key if seed_key is not None else (_d_index(decks), _p_index(p))
        p99_lo, p99_hi = bootstrap_quantile(
            best,
            0.99,
            B=bootstrap_B,
            seed=np.random.SeedSequence(master_seed, spawn_key=tuple(key) + (999,)),
        )

    argmax = int(np.argmax(best))
    if method == "census":
        max_weight = float(w[argmax])
    else:
        max_weight = float(math.exp(log_weight(decks, n, comps[argmax])))
    summary = CellSummary(
        deck=decks,
        penetration_nominal=p,
        penetration_achieved=n / total_cards(decks),
        n_removed=n,
        method=method,
        coverage=coverage,
        mean_best=mean_best,
        sd_best=sd_best,
        p50=float(quantiles[0]),
        p90=float(quantiles[1]),
        p99=float(quantiles[2]),
        p999=float(quantiles[3]),
        atom_zero=atom,
        pi_positive=pi,
        pi_lo=float(pi_lo),
        pi_hi=float(pi_hi),
        max_best=float(best[argmax]),
        max_best_weight=max_weight,
        max_best_at_M_half=half_max,
        p99_lo=float(p99_lo),
        p99_hi=float(p99_hi),
    )

    top = np.argsort(-best, kind="stable")[:20]
    extremes = []
    for idx in top:
        comp = comps[int(idx)]
        if method == "census":
            weight = float(w[int(idx)])
        else:
            weight = float(math.exp(log_weight(decks, n, comp)))
        extremes.append(
            {
                "comp": [int(x) for x in comp],
                "ev_banker": float(ev[int(idx), 0]),
                "ev_player": float(ev[int(idx), 1]),
                "ev_tie": float(ev[int(idx), 2]),
                "best": float(best[int(idx)]),
                "weight": weight,
                "occurrences_per_shoe": (1.0 / weight) if weight > 0 else float("inf"),
            }
        )

    return CellResult(
        summary=summary,
        comps=comps,
        ev=ev,
        weights=w,
        best=best,
        tie=tie,
        extremes=extremes,
    )


def curve_row(result: CellResult) -> dict:
    s = result.summary
    if s.method == "census":
        label = "exact census"
    else:
        at_depth = count_at(s.deck, s.n_removed)
        coverage = s.coverage / at_depth
        label = f"sample max, a lower bound at M={s.coverage}, coverage {coverage:.3g}"
    return {
        "deck": s.deck,
        "n_removed": s.n_removed,
        "penetration_achieved": s.penetration_achieved,
        "Q_p50": s.p50,
        "Q_p90": s.p90,
        "Q_p99": s.p99,
        "Q_p999": s.p999,
        "atom_zero": s.atom_zero,
        "pi_positive": s.pi_positive,
        "pi_lo": s.pi_lo,
        "pi_hi": s.pi_hi,
        "K_support_max": s.max_best,
        "K_weight": s.max_best_weight,
        "label": label,
        "Q_p99_lo": s.p99_lo,
        "Q_p99_hi": s.p99_hi,
    }


def tie_row(result: CellResult) -> dict:
    s = result.summary
    tie = result.tie
    w = result.weights
    if s.method == "census":
        quantiles = weighted_quantiles(tie, w, (0.5, 0.9, 0.99, 0.999))
        pi = float(np.sum(w[tie > 1e-12]))
        pi_lo = pi_hi = pi
        argmax = int(np.argmax(tie))
        max_weight = float(w[argmax])
    else:
        quantiles = np.quantile(tie, (0.5, 0.9, 0.99, 0.999), method="inverted_cdf")
        k = int(np.sum(tie > 1e-12))
        pi = k / tie.size
        pi_lo, pi_hi = wilson(k, tie.size)
        argmax = int(np.argmax(tie))
        max_weight = float(math.exp(log_weight(s.deck, s.n_removed, result.comps[argmax])))
    remaining = total_cards(s.deck) - s.n_removed
    if remaining <= 16 * s.deck:
        stub = np.zeros(10, dtype=np.int64)
        stub[0] = remaining
        stub_weight = float(math.exp(log_weight(s.deck, s.n_removed, stub)))
    else:
        stub_weight = 0.0
    return {
        "deck": s.deck,
        "penetration_achieved": s.penetration_achieved,
        "n_removed": s.n_removed,
        "method": s.method,
        "mean_tie": float(np.sum(w * tie)),
        "p50": float(quantiles[0]),
        "p90": float(quantiles[1]),
        "p99": float(quantiles[2]),
        "p999": float(quantiles[3]),
        "pi_tie_positive": pi,
        "pi_tie_lo": float(pi_lo),
        "pi_tie_hi": float(pi_hi),
        "max_tie": float(tie[argmax]),
        "max_tie_weight": max_weight,
        "max_tie_bound": (
            "exact census"
            if s.method == "census"
            else f"sample max, lower bound at M={s.coverage}"
        ),
        "degenerate_stub_E": 8.0,
        "degenerate_stub_weight": stub_weight,
    }


def quantile_function(result: CellResult, points: int = 1001) -> list[dict]:
    """Exact weighted quantile function on a dense probability grid."""
    qs = np.linspace(0.0, 1.0, points)
    values = weighted_quantiles(result.best, result.weights, qs)
    s = result.summary
    return [
        {
            "n_removed": s.n_removed,
            "penetration_achieved": s.penetration_achieved,
            "q": float(q),
            "quantile": float(v),
            "method": s.method,
        }
        for q, v in zip(qs, values)
    ]


def crossing_from_points(points, q_label: str = "0.99", method: str = "census_grid") -> dict:
    """First penetration at which a quantile is strictly positive.

    ``points`` is an iterable of ``(p, value, n)`` sorted or sortable by ``p``.
    Returns the crossing, the bracket, and whether it exists.
    """
    pts = sorted(points, key=lambda t: t[0])
    for i, (p, value, n) in enumerate(pts):
        if value > 0:
            lo = pts[i - 1][0] if i > 0 else 0.0
            return {
                "q": q_label,
                "p_star": float(p),
                "p_star_lo": float(lo),
                "p_star_hi": float(p),
                "n_star": int(n),
                "method": method,
                "exists": True,
            }
    return {
        "q": q_label,
        "p_star": float("nan"),
        "p_star_lo": float("nan"),
        "p_star_hi": float("nan"),
        "n_star": -1,
        "method": method,
        "exists": False,
    }


def bisection_crossing(
    decks: int,
    q: float,
    evaluate,
    lo_p: float = 0.25,
    hi_p: float = 0.9,
    tol: float = 0.01,
    max_steps: int = 7,
) -> dict:
    """Bisect the crossing of a monotone quantile, to ``tol`` in penetration.

    ``evaluate(p)`` returns ``(q_value, n_removed)``. The bracket is the
    returned interval; it is a deterministic bracket, not a bootstrap interval.
    """
    lo_val, lo_n = evaluate(lo_p)
    if lo_val > 0:
        return {
            "q": str(q),
            "p_star": float(lo_p),
            "p_star_lo": 0.0,
            "p_star_hi": float(lo_p),
            "n_star": int(lo_n),
            "method": "bisection",
            "exists": True,
        }
    hi_val, hi_n = evaluate(hi_p)
    if hi_val <= 0:
        return {
            "q": str(q),
            "p_star": float("nan"),
            "p_star_lo": float("nan"),
            "p_star_hi": float("nan"),
            "n_star": -1,
            "method": "bisection",
            "exists": False,
        }
    for _ in range(max_steps):
        if hi_p - lo_p <= tol:
            break
        mid = 0.5 * (lo_p + hi_p)
        mid_val, mid_n = evaluate(mid)
        if mid_val > 0:
            hi_p, hi_n = mid, mid_n
        else:
            lo_p, lo_n = mid, mid_n
    return {
        "q": str(q),
        "p_star": float(hi_p),
        "p_star_lo": float(lo_p),
        "p_star_hi": float(hi_p),
        "n_star": int(hi_n),
        "method": "bisection",
        "exists": True,
    }
