"""Measure the batch kernel throughput in microseconds per composition.

This is a reporting script, not a test: timings are machine-specific and are
recorded in docs/results.md, never asserted in CI.
"""

from __future__ import annotations

import argparse
import time

import numpy as np

from baccarat_ceiling.composition import caps
from baccarat_ceiling.ev import ev_batch


def _stub(decks: int, n_removed: int, size: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    cap = caps(decks)
    out = np.empty((size, 10), dtype=np.int64)
    for i in range(size):
        draws = rng.multivariate_hypergeometric(cap, n_removed)
        out[i] = cap - draws
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=5000)
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args()

    cases = [
        (1, 26, "1 deck, n=26"),
        (8, 374, "8 decks, n=374"),
    ]
    for decks, n_removed, label in cases:
        C = _stub(decks, n_removed, args.size, seed=20261129 + decks)
        N = int(C[0].sum())
        ev_batch(C[:10], N)  # warm-up
        best = float("inf")
        for _ in range(args.repeat):
            t0 = time.perf_counter()
            ev_batch(C, N)
            best = min(best, time.perf_counter() - t0)
        us = 1e6 * best / args.size
        print(f"{label:20s} M={args.size:6d}  {us:6.3f} us/composition")


if __name__ == "__main__":
    main()
