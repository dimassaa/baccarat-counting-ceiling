"""Kelly sizing for a bet with a push outcome.

For win probability ``P``, net win ``b`` per unit, loss probability ``L`` and
push probability ``T = 1 - P - L``::

    G(f) = P ln(1 + f b) + L ln(1 - f)
    f*   = (P b - L) / (b (P + L))

A push returns the stake and contributes zero growth. The estimation-error
analysis is second order in the error, which is why a small edge is fragile.
"""

from __future__ import annotations

import math


def kelly_fraction(P: float, b: float, L: float) -> float:
    """Growth-optimal fraction for a two-outcome bet with net odds ``b``."""
    if P < 0 or L < 0 or b <= 0:
        raise ValueError("P, L must be non-negative and b positive")
    denom = b * (P + L)
    if denom <= 0:
        return 0.0
    return (P * b - L) / denom


def kelly_fraction_push(P: float, b: float, T: float) -> float:
    """Push-corrected Kelly fraction; ``L = 1 - P - T``."""
    if T < 0 or P < 0 or P + T > 1 + 1e-15:
        raise ValueError("invalid (P, T)")
    return kelly_fraction(P, b, 1.0 - P - T)


def growth(f: float, P: float, b: float, L: float) -> float:
    """Expected log-growth per hand at fraction ``f``; a push contributes 0."""
    if f <= -1.0 / b or f >= 1.0:
        return -math.inf
    out = 0.0
    if P > 0:
        out += P * math.log1p(f * b)
    if L > 0:
        out += L * math.log1p(-f)
    return out


def growth_curvature(f: float, P: float, b: float, L: float) -> float:
    """``G''(f)`` at ``f``; negative at the maximum."""
    return -P * b * b / (1.0 + f * b) ** 2 - L / (1.0 - f) ** 2


def tie_edge(P_tie: float) -> float:
    """Tie edge per unit staked: ``9 P_T - 1``."""
    return 9.0 * P_tie - 1.0


def tie_kelly(P_tie: float) -> float:
    """Kelly fraction for the 8:1 Tie bet, ``(9 P_T - 1) / 8``."""
    return kelly_fraction(P_tie, 8.0, 1.0 - P_tie)


def tie_error_threshold(edge: float) -> float:
    """Probability error that doubles the Tie Kelly fraction: ``edge / 9``.

    Because ``E_t = 9 P_T - 1``, an edge ``e`` needs ``|P̂_T - P_T| < e/9``.
    """
    return edge / 9.0


def eps_zero_growth(P: float, b: float, L: float) -> float:
    """Error at which the estimated Kelly fraction reaches twice ``f*``.

    With ``P̂ = P + ε`` and ``L̂ = L - ε`` the fraction moves by
    ``ε (b+1) / (b (P+L))``; setting that to ``f*`` gives
    ``ε = (P b - L) / (b+1)``. For the Tie this is exactly ``e/9``.
    """
    edge = P * b - L
    if edge <= 0:
        return 0.0
    return edge / (b + 1.0)


def error_effect(P: float, b: float, L: float, eps: float) -> dict:
    """Exact growth at the perturbed Kelly fraction, plus the second-order loss."""
    f_star = kelly_fraction(P, b, L)
    g_star = growth(f_star, P, b, L)
    P_hat = P + eps
    L_hat = L - eps
    if P_hat < 0 or L_hat < 0:
        return {
            "f_star": f_star,
            "g_star": g_star,
            "f_hat": float("nan"),
            "g_hat": float("nan"),
            "loss": float("nan"),
            "loss_second_order": float("nan"),
        }
    f_hat = kelly_fraction(P_hat, b, L_hat)
    # The error is in the estimate, not in the game: growth is evaluated at the
    # misestimated fraction under the TRUE probabilities.
    g_hat = growth(f_hat, P, b, L)
    delta = f_hat - f_star
    second = 0.5 * abs(growth_curvature(f_star, P, b, L)) * delta * delta
    return {
        "f_star": f_star,
        "g_star": g_star,
        "f_hat": f_hat,
        "g_hat": g_hat,
        "loss": g_star - g_hat,
        "loss_second_order": second,
    }
