"""Card-value composition and the per-deck caps.

Suits are irrelevant to every payoff, so a shoe state is a vector of ten counts
(value 0 has 16 cards per deck, values 1-9 have 4 each). The caps are the only
place the deck count enters the support.
"""

from __future__ import annotations

import numpy as np

N_VALUES = 10
CARDS_PER_DECK = 52
ZERO_CARDS_PER_DECK = 16
OTHER_CARDS_PER_DECK = 4


def caps(decks: int) -> np.ndarray:
    """Return the per-value card counts of a full ``decks``-deck shoe."""
    if decks < 1:
        raise ValueError(f"decks must be positive, got {decks}")
    return np.array(
        [ZERO_CARDS_PER_DECK * decks]
        + [OTHER_CARDS_PER_DECK * decks] * (N_VALUES - 1),
        dtype=np.int64,
    )


def full_shoe(decks: int) -> np.ndarray:
    """Alias kept separate from :func:`caps` for call sites that mean the shoe."""
    return caps(decks)


def total_cards(decks: int) -> int:
    return CARDS_PER_DECK * decks


def validate_composition(comp, decks: int | None = None) -> np.ndarray:
    """Return ``comp`` as an int64 vector, raising on a malformed state.

    ``decks`` is optional: when absent only the ten-class shape and non-negativity
    are checked. This is the boundary guard for every public engine entry point.
    """
    arr = np.asarray(comp, dtype=np.int64)
    if arr.shape != (N_VALUES,):
        raise ValueError(f"composition must have shape (10,), got {arr.shape}")
    if np.any(arr < 0):
        raise ValueError("composition counts must be non-negative")
    if decks is not None:
        cap = caps(decks)
        if np.any(arr > cap):
            raise ValueError(f"composition exceeds {decks}-deck caps: {arr.tolist()}")
    return arr
