# baccarat-counting-ceiling

Exact reachability-weighted ceiling of the baccarat composition edge: 99th percentiles,
positive fractions, and crossing depths for one to eight decks.

## Question

What edge can exact knowledge of the remaining shoe composition give in punto banco, as a
function of deck count `d ∈ {1, 2, 4, 6, 8}` and penetration, and how much of that edge is
actually reachable at each depth?

## Headline

At eight decks and 90% penetration the reachability-weighted 99th percentile of the better
main bet is **+0.00083 per unit** (95% CI **+0.00070 to +0.00097**; **n = 100,000** sampled
compositions), and the edge is positive in **1.44%** of bet opportunities (95% CI
**1.368%–1.5157%**). At one deck and 88.46% penetration — the last hand — the exact weighted
99th percentile is **+0.10611 per unit** over all **4,915** reachable compositions, with a
positive edge in **43.136%** of bet opportunities.

| deck | achieved p | method | n evaluated | Q(0.99) [95% CI] | positive fraction [95% CI] | max (weight) |
|---|---|---|---|---|---|---|
| 1 | 88.46% | census | 4,915 | +0.106111 (exact) | 43.136% (exact) | +0.666667 (2.947e-07) |
| 2 | 90.38% | MC | 100,000 | +0.035238 [0.034270, 0.036395] | 22.152% [21.896%, 22.410%] | +0.143545 (1.507e-06) |
| 4 | 89.90% | MC | 100,000 | +0.009705 [0.009325, 0.010024] | 7.485% [7.324%, 7.650%] | +0.048253 (1.448e-08) |
| 6 | 90.06% | MC | 100,000 | +0.003754 [0.003582, 0.003950] | 3.277% [3.168%, 3.389%] | +0.024089 (5.499e-09) |
| 8 | 89.90% | MC | 100,000 | +0.000827 [0.000701, 0.000967] | 1.440% [1.368%, 1.516%] | +0.021869 (6.558e-12) |

The maximum column is an **oracle bound only**. For one deck it is the exact support maximum;
for `d ≥ 2` it is a sample maximum and a lower bound on the support maximum. It is always
reported with the probability of the state that attains it. The state behind the eight-deck
maximum occurs with probability `6.558e-12`, about once in `1.52e11` shoes. The `n = 0` rows
(one composition, the full shoe) are exact for every deck count; the lower-bound label applies
only to `d ≥ 2` at `n > 0`.

## What this is / what it is not

This is a computational study of a well-defined information set: the exact ten-value
composition at the moment of betting, under the standard punto banco tableau, 5% Banker
commission, ties pushing on Banker and Player, and a finite shoe. One deck is an exhaustive
census at four depths; larger shoes are unbiased multivariate-hypergeometric samples. It is
**not** a study of human counting accuracy, a betting system, a side-bet analysis, or a
continuous-shuffling-machine analysis. The one thing a reader must not infer: a positive
weighted percentile or a support maximum is **not** a strategy a player can execute. The
maximum assumes error-free exact composition knowledge and optimal selection at every hand,
and the tie result does not imply an actionable tie bet.

## Reproduce

```sh
make setup      # uv venv --python 3.12 --allow-existing; install numpy + dev deps
make test       # pytest; about 134 s measured at commit 6331f5c
make smoke      # <= 3 min on one core; writes artifacts/smoke/
make full       # the campaign; 629.6 s on 12 workers, cap 900 s
make verify     # recompute the headline from committed summaries
make report     # regenerate figures and HTML from committed summaries
make explorer   # rebuild the explorer and check its size/time budget
```

Runtime dependency is `numpy` only. No network is used at runtime. The two HTML pages are
self-contained and work from `file://`. The full campaign is not run by CI.

## Results

The primary estimand is the weighted 99th percentile of `BEST = max(E_banker, E_player)` at
the deepest grid cell of each deck count; intervals are exact for the one-deck census, Wilson
for proportions, and percentile bootstrap (`B = 2,000`) for sampled quantiles.

| quantity | result |
|---|---|
| 25% penetration null (H3) | weighted `Q(0.99)` negative for all five deck counts; upper bounds range from -0.00543 to -0.00884 |
| crossing `p*_0.99` | 0.75 (1 deck, grid), 0.6797 (2), 0.8059 (4), 0.8630 (6), 0.8897 (8) |
| H2 monotonicity | **fails**: `p*_0.99(2) = 0.6797 < p*_0.99(1) = 0.75` |
| tie at 8 decks / 90% | `Q^t(0.99) = -0.0343`, positive fraction 0.219% [0.1919%, 0.2499%]: **no practical edge** |
| count comparison | 1.44% oracle vs the published Banker-only 0.0131% linear-count frequency; ratio 109.9×, different objects |
| betting illustration | all three fixed-stake Banker arms lose about 1% per unit staked; Martingale ruins 33% of sessions |
| robustness | seed split agrees on all 16 proportions and 13 of 16 quantile comparisons (failures: 2, 4, 6 decks at 90%); fixed-side sign flips at 8 decks / 90%; uniform-law and whole-hand penetration checks disagree as expected |

The betting-system section is a proposition with assumptions plus an illustration, not an
experiment that establishes the theorem. The 1.44% versus 0.0131% gap is an object mismatch:
a ten-value composition oracle over both main bets at one depth is not a one-dimensional
linear count betting Banker only across all hands.

## Limitations

1. **`d ≥ 2` maxima are lower bounds.** The eight-deck 90% sample covers `3.29e-05` of the
   reachable support, so the true support maximum is at least the reported value and almost
   certainly larger.
2. **The one-deck exact claim covers four depths.** It does not cover every penetration.
   For `d ≥ 2` the curve is sampled or bisected; the one-deck census has no coverage
   between the four named depths. The deepest reachable state is 88.46%, the last
   hand, not 90%.
3. **The oracle assumes error-free exact counts and optimal selection.** Execution error,
   table limits aside from the illustration, and the opportunity cost of tracking are outside
   the model. The tie's positive eight-deck fraction is 0.219% and its weighted 99th
   percentile is negative; no sentence here implies a practical tie strategy.

The preregistered H1 adjacent-step bootstrap intervals were not written to a committed
summary, so H1 is reported descriptively. This is recorded in `docs/results.md`.

## Links

- [ARTICLE.md](ARTICLE.md) — the mini-paper
- [docs/preregistration.md](docs/preregistration.md) — frozen hypotheses and decision rules
- [docs/results.md](docs/results.md) — every experiment, timing, and traceability table
- [docs/method.md](docs/method.md) — model choices and their cost if wrong
- [docs/references.md](docs/references.md) — verified sources with fetch dates
- [reports/index.html](reports/index.html) — static report
- [reports/explorer.html](reports/explorer.html) — shoe-state explorer
- [LICENSE](LICENSE) — MIT, DimAss, 2026
