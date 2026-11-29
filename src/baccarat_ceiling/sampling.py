"""Unbiased sampling from the multivariate hypergeometric law of the stub.

Drawing ``n`` cards uniformly without replacement is exactly the law a real shoe
follows, so the sampled compositions are weighted correctly for the estimand.
This is deliberately **not** a uniform sample of the support: a uniform law
would over-weight compositions a player never meets. The uniform law is run only
as a robustness check, with importance weights.
"""

from __future__ import annotations

import numpy as np

from .census import log_weight
from .composition import caps, total_cards


def sample_compositions(decks: int, n_removed: int, size: int, seed) -> np.ndarray:
    """Draw ``size`` remaining compositions from the hypergeometric stub law.

    ``seed`` may be an int, a ``SeedSequence``, or a ``Generator``. The caller
    owns the key: chunk ``(d_index, p_index, chunk_index)`` spawns its own, so
    the result cannot depend on worker count or scheduling.
    """
    if size < 0:
        raise ValueError("size must be non-negative")
    total = total_cards(decks)
    if not 0 <= n_removed <= total - 6:
        raise ValueError("n_removed must leave at least six cards")
    rng = seed if isinstance(seed, np.random.Generator) else np.random.default_rng(seed)
    drawn = rng.multivariate_hypergeometric(caps(decks), n_removed, size=size)
    return caps(decks) - drawn


def uniform_support_weights(decks: int, n_removed: int, comps) -> np.ndarray:
    """Importance weights that turn hypergeometric draws into the uniform law.

    The hypergeometric proposal has mass proportional to ``prod binom(cap_v,c_v)``;
    the uniform-over-support target has equal mass. The self-normalized
    importance weight is therefore ``1 / prod binom(cap_v,c_v)``, which is exact
    for the target up to Monte Carlo error and needs no rejection loop.
    """
    comps = np.asarray(comps, dtype=np.int64)
    out = np.empty(comps.shape[0], dtype=np.float64)
    for i, comp in enumerate(comps):
        # log_weight includes the constant denominator; it cancels on normalization.
        out[i] = np.exp(-log_weight(decks, n_removed, comp))
    return out
