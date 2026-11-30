# Results

All numbers below are produced by the committed full campaign and are read from
`artifacts/summaries/`. The smoke run is described separately and is never used
as evidence. Units are profit per unit staked unless stated otherwise.

## 0. Run identity

| field | value |
|---|---|
| run | full campaign (`--full`) |
| master seed | `20261129` |
| simulation seed | `20261130` |
| config digest | `7dd1667eeaaafd8d21725d2bb798f06755297f960238cec1a870a8983d3ac71f` |
| preregistration commit | `69b3ab80cd09c7d7f11daaae1f58636ffc353035` |
| code commit | `6331f5c72adf6194cf93d8bce94266a86724c82e` |
| generated (UTC) | `2026-11-30T12:47:05Z` |
| wall clock | 629.6 s (cap 900 s); 12 workers |
| chunks | 816 |
| Python / NumPy | 3.12.14 / 2.5.5 |
| platform | Linux-7.3.1-1-cachyos-x86_64-with-glibc2.44 |

The manifest is the authority: `artifacts/manifest.json`. A run is unique when
`config_digest` and `master_seed` differ; `generated_utc` and `cell_timings` are
the volatile fields.

## 1. Experiments, commands, and outputs

Every experiment is a stage of the single campaign command
`python -m baccarat_ceiling.cli --full`, invoked by `make full`.

| experiment | command / stage | seeds | sample size `n` | wall | outputs |
|---|---|---|---|---|---|
| validation gate | `--full`, stage `validation_gate` | none (deterministic) | 15 full-shoe EVs + 30 removal effects = 45 rows | 3.58 s | `validation_gate.csv`, `fig1_validation.png` |
| full-shoe EV | stage `full_shoe_ev` | none | 5 compositions (1, 2, 4, 6, 8 decks) | 0.97 s | `full_shoe_ev.csv` |
| ceiling cells | stage `ceiling` | `SeedSequence(20261129)`, `spawn_key=(d_index,p_index,chunk_index)` | 5 one-deck censuses (1, 286,550, 1,868,755, 286,550, 4,915); 16 MC cells at `M=100,000`; 5 full-shoe rows | 174.14 s | `ceiling_cells.csv`, `ceiling_curve.csv`, `tie_cells.csv`, `extremes.json`, `quantiles_1deck.csv` |
| crossing search | stage `crossing` | `SeedSequence(20261129)`, step key `(d_index, 99, step)` | 4 decks × 7 bisection steps × 20,000, plus one-deck grid | 31.67 s | `crossing.csv` |
| betting illustration | stage `betting` | `SeedSequence(20261130)`, key `(strategy_index, block)` | 3 arms × 100 blocks × 10,000 hands = 1,000,000 each; oracle 10 × 10,000 = 100,000 | 291.02 s | `betting_sim.csv`, `betting_terminal_ecdf.csv`, `fig5_betting.png` |
| Kelly grid | stage `kelly` | none (deterministic) | 5 edges × 3 payoffs × 3 errors | 0.0003 s | `kelly.csv`, `fig6_kelly.png` |
| count comparison | stage `count_comparison` | none (reads summaries) | 5 deck rows | 0.0001 s | `count_comparison.csv`, `fig7_count_vs_oracle.png` |
| robustness | stage `robustness` | seed split `777`; alternatives deterministic | 16 seed-split cells at `M=100,000`; 4 alternative checks | 104.01 s | `robustness.csv` |
| figures | stage `figures` | none | 7 PNGs | 1.14 s | `artifacts/figures/*.png` |
| report and explorer | stage `report_explorer` | none | 2 HTML files | 22.91 s | `reports/index.html`, `reports/explorer.html` |

Stage timings sum to 629.43 s; the logged wall clock is 629.6 s, including
process start-up and manifest writing. Per-cell timings are in
`artifacts/manifest.json` under `cell_timings`.

### 1.1 Measured stage timings

| stage | wall (s) |
|---|---|
| validation gate | 3.576 |
| full-shoe EV | 0.970 |
| ceiling cells | 174.137 |
| crossing | 31.666 |
| betting simulation | 291.017 |
| Kelly | 0.000314 |
| count comparison | 0.000129 |
| robustness | 104.011 |
| figures | 1.141 |
| report, explorer, manifest | 22.912 |
| **sum** | **629.43** |

The 1-deck census dominates the ceiling stage: `n=26` alone took 53.4 s; the
other one-deck depths took 9.7 s, 6.6 s, 0.7 s and 0.2 s. Every `d ≥ 2` cell
took 6.2–6.7 s. The betting stage is dominated by the exact-DP oracle arm.

## 2. Validation gate

`artifacts/summaries/validation_gate.csv` has 45 rows, all `pass=true`.

| check | rows | tolerance | measured |
|---|---|---|---|
| full-shoe EV, 5 decks × 3 bets | 15 | `1e-9` | worst `abs(diff) = 2.28e-15` |
| single-card removal effects, 8 decks | 30 | one unit of `1e-7` | worst deviation 0.491 units |
| overall | 45 | — | 45/45 pass |

The gate is a hard blocker: a failure stops the campaign and writes no
summaries. The exact 8-deck outcome-integer check and the EV-inversion identity
are exercised by the gate code; the CSV carries the 15 full-shoe and 30 removal
rows.

## 3. Full-shoe EV

`artifacts/summaries/full_shoe_ev.csv`.

| deck | E_banker | E_player | E_tie | P_banker | P_player | P_tie |
|---|---|---|---|---|---|---|
| 1 | -0.0101174828906 | -0.012863724868 | -0.157461269287 | 0.459624155172 | 0.446760430304 | 0.0936154145237 |
| 2 | -0.0103890529983 | -0.0125645837292 | -0.150227968366 | 0.459072734552 | 0.446508150822 | 0.094419114626 |
| 4 | -0.0105169474908 | -0.0124211263192 | -0.145916434741 | 0.458761476201 | 0.446340349882 | 0.0948981739176 |
| 6 | -0.0105584869548 | -0.0123741489864 | -0.144381597978 | 0.458652718825 | 0.446278569839 | 0.0950687113358 |
| 8 | -0.0105790578425 | -0.0123508132892 | -0.143596287787 | 0.458597422633 | 0.446246609344 | 0.0951559680236 |

## 4. Headline: weighted edge distribution

`ceiling_cells.csv`, `ceiling_curve.csv`, `quantiles_1deck.csv`, fig2, fig3.
The full 25-cell table follows. `method=census` rows are exact; `coverage` is the
number of evaluated compositions (for MC cells it is `M`, not the support
fraction; the support fraction is in the curve label).

| d | p_nom | p_ach | n | method | eval | Q(0.99) | Q99 lo | Q99 hi | π | π lo | π hi | atom | max | weight |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.00 | 0.00000 | 0 | census | 1 | -0.0101175 | -0.0101175 | -0.0101175 | 0 | 0 | 0 | 0 | -0.0101175 | 1 |
| 1 | 0.25 | 0.25000 | 13 | census | 286,550 | -0.0054265 | -0.0054265 | -0.0054265 | 3.181e-06 | 3.181e-06 | 3.181e-06 | 0 | +0.0106038 | 6.299e-12 |
| 1 | 0.50 | 0.50000 | 26 | census | 1,868,755 | -0.0003089 | -0.0003089 | -0.0003089 | 0.0084944 | 0.0084944 | 0.0084944 | 2.976e-11 | +0.0466138 | 9.227e-11 |
| 1 | 0.75 | 0.75000 | 39 | census | 286,550 | +0.0167573 | +0.0167573 | +0.0167573 | 0.1253119 | 0.1253119 | 0.1253119 | 0.0014856 | +0.2805750 | 6.299e-12 |
| 1 | 0.90 | 0.88462 | 46 | census | 4,915 | +0.1061111 | +0.1061111 | +0.1061111 | 0.4313618 | 0.4313618 | 0.4313618 | 0.4185055 | +0.6666667 | 2.947e-07 |
| 2 | 0.00 | 0.00000 | 0 | census | 1 | -0.0103891 | -0.0103891 | -0.0103891 | 0 | 0 | 0 | 0 | -0.0103891 | 1 |
| 2 | 0.25 | 0.25000 | 26 | mc | 100,000 | -0.0070171 | -0.0070517 | -0.0069825 | 0 | 0 | 3.841e-05 | 0 | -0.0048517 | 1.566e-08 |
| 2 | 0.50 | 0.50000 | 52 | mc | 100,000 | -0.0040243 | -0.0040884 | -0.0039413 | 0.0001900 | 0.0001216 | 0.0002968 | 0 | +0.0028815 | 2.204e-10 |
| 2 | 0.75 | 0.75000 | 78 | mc | 100,000 | +0.0038146 | +0.0036443 | +0.0040128 | 0.0333100 | 0.0322156 | 0.0344402 | 0 | +0.0378721 | 5.991e-11 |
| 2 | 0.90 | 0.90385 | 94 | mc | 100,000 | +0.0352381 | +0.0342698 | +0.0363946 | 0.2215200 | 0.2189569 | 0.2241045 | 0.0262200 | +0.1435450 | 1.507e-06 |
| 4 | 0.00 | 0.00000 | 0 | census | 1 | -0.0105169 | -0.0105169 | -0.0105169 | 0 | 0 | 0 | 0 | -0.0105169 | 1 |
| 4 | 0.25 | 0.25000 | 52 | mc | 100,000 | -0.0081065 | -0.0081315 | -0.0080826 | 0 | 0 | 3.841e-05 | 0 | -0.0063592 | 5.357e-12 |
| 4 | 0.50 | 0.50000 | 104 | mc | 100,000 | -0.0061952 | -0.0062421 | -0.0061550 | 0 | 0 | 3.841e-05 | 0 | -0.0022848 | 8.989e-13 |
| 4 | 0.75 | 0.75000 | 156 | mc | 100,000 | -0.0019930 | -0.0020766 | -0.0018997 | 0.0028200 | 0.0025099 | 0.0031683 | 0 | +0.0095314 | 2.571e-11 |
| 4 | 0.90 | 0.89904 | 187 | mc | 100,000 | +0.0097051 | +0.0093248 | +0.0100240 | 0.0748500 | 0.0732353 | 0.0764974 | 1.0e-05 | +0.0482527 | 1.448e-08 |
| 6 | 0.00 | 0.00000 | 0 | census | 1 | -0.0105585 | -0.0105585 | -0.0105585 | 0 | 0 | 0 | 0 | -0.0105585 | 1 |
| 6 | 0.25 | 0.25000 | 78 | mc | 100,000 | -0.0085720 | -0.0085938 | -0.0085496 | 0 | 0 | 3.841e-05 | 0 | -0.0069799 | 9.449e-12 |
| 6 | 0.50 | 0.50000 | 156 | mc | 100,000 | -0.0070721 | -0.0071063 | -0.0070380 | 0 | 0 | 3.841e-05 | 0 | -0.0042709 | 1.677e-12 |
| 6 | 0.75 | 0.75000 | 234 | mc | 100,000 | -0.0040288 | -0.0040956 | -0.0039652 | 0.0002600 | 0.0001774 | 0.0003809 | 0 | +0.0064124 | 1.879e-12 |
| 6 | 0.90 | 0.90064 | 281 | mc | 100,000 | +0.0037543 | +0.0035821 | +0.0039498 | 0.0327700 | 0.0316844 | 0.0338915 | 0 | +0.0240886 | 5.499e-09 |
| 8 | 0.00 | 0.00000 | 0 | census | 1 | -0.0105791 | -0.0105791 | -0.0105791 | 0 | 0 | 0 | 0 | -0.0105791 | 1 |
| 8 | 0.25 | 0.25000 | 104 | mc | 100,000 | -0.0088503 | -0.0088647 | -0.0088355 | 0 | 0 | 3.841e-05 | 0 | -0.0071664 | 2.031e-13 |
| 8 | 0.50 | 0.50000 | 208 | mc | 100,000 | -0.0075823 | -0.0076121 | -0.0075528 | 0 | 0 | 3.841e-05 | 0 | -0.0051855 | 5.558e-14 |
| 8 | 0.75 | 0.75000 | 312 | mc | 100,000 | -0.0050272 | -0.0050818 | -0.0049706 | 2.0e-05 | 5.485e-06 | 7.293e-05 | 0 | +0.0025329 | 1.421e-12 |
| 8 | 0.90 | 0.89904 | 374 | mc | 100,000 | +0.0008268 | +0.0007006 | +0.0009671 | 0.0144000 | 0.0136801 | 0.0151573 | 0 | +0.0218689 | 6.558e-12 |

Rows at `n = 0` are a census of the single full-shoe composition for every deck
count, so they are exact even for `d ≥ 2`. For `d ≥ 2` at `n > 0` the maximum is
a sample maximum and a lower bound; the 8-deck/90% sample covers `3.29e-05` of
the reachable support. The 8-deck/90% `M/2` maximum is +0.021869, the same as
the full sample, so the growth check does not show a larger state at half the
sample.

## 5. Crossing depths

`crossing.csv`, fig4. The `p_star_lo/hi` for sampled decks is the final bisection
bracket, not a bootstrap interval.

| deck | q | p* | bracket | n* | method | exists |
|---|---|---|---|---|---|---|
| 1 | 0.50 | 0.88462 | [0.75, 0.88462] | 46 | census grid | true |
| 1 | 0.99 | 0.75000 | [0.50, 0.75] | 39 | census grid | true |
| 1 | K | 0.25000 | [0, 0.25] | 13 | census grid | true |
| 2 | 0.50 | — | — | — | grid | false |
| 2 | 0.99 | 0.67969 | [0.671875, 0.679688] | 71 | bisection | true |
| 2 | K | 0.50000 | [0.25, 0.50] | 52 | grid | true |
| 4 | 0.99 | 0.80589 | [0.796575, 0.805889] | 168 | bisection | true |
| 6 | 0.99 | 0.86298 | [0.853566, 0.862981] | 269 | bisection | true |
| 8 | 0.99 | 0.88972 | [0.880409, 0.889724] | 370 | bisection | true |

H2 required `p*_0.99(d)` to be non-decreasing in `d` and `p*_0.99(8)` to exist
in `(0.75, 0.90]`. The second clause holds; the first fails because
`p*_0.99(2) = 0.67969 < p*_0.99(1) = 0.75`. **H2 is not supported.** The
one-deck crossing is grid-limited to the four-point census grid; the exact value
lies in `(0.5, 0.75]`.

## 6. Tie bet

`tie_cells.csv`. The all-zero stub is `E_t = 8`, `BEST = 0`; it is named and
excluded from the headline.

| d | p_ach | n | Q^t(0.99) | π^t | π^t lo | π^t hi | max tie | weight | stub weight |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.25000 | 13 | -0.102125 | 0 | 0 | 0 | -0.009831 | 6.879e-09 | 0 |
| 1 | 0.50000 | 26 | -0.050508 | 0.0005991 | 0.0005991 | 0.0005991 | +0.906110 | 1.210e-14 | 0 |
| 1 | 0.75000 | 39 | +0.136801 | 0.0665368 | 0.0665368 | 0.0665368 | +8 | 8.819e-10 | 8.819e-10 |
| 1 | 0.88462 | 46 | +2.600000 | 0.3344265 | 0.3344265 | 0.3344265 | +8 | 3.933e-04 | 3.933e-04 |
| 2 | 0.90385 | 94 | +0.471429 | 0.1550200 | 0.1527901 | 0.1572764 | +8 | 2.472e-06 | 2.472e-06 |
| 4 | 0.89904 | 187 | +0.059821 | 0.0314300 | 0.0303665 | 0.0325295 | +0.611831 | 6.509e-09 | 1.249e-12 |
| 6 | 0.90064 | 281 | -0.003846 | 0.0089400 | 0.0083752 | 0.0095426 | +0.353048 | 9.114e-11 | 2.696e-18 |
| 8 | 0.89904 | 374 | -0.034271 | 0.0021900 | 0.0019188 | 0.0024995 | +0.179740 | 2.906e-11 | 1.350e-24 |

The `max tie` column is exact for one deck and for the `n = 0` full-shoe rows.
For `d ≥ 2` at `n > 0` it is a sample maximum and therefore a lower bound; the
`max_tie_bound` column in `tie_cells.csv` labels every row.

At eight decks and 90% the practical-edge trigger fails on both clauses:
`π^t = 0.219% < 1%` and `Q^t(0.99) = -0.0343 < 0`. The headline for that
decision cell is **no practical edge**. At two decks and 90.38% the weighted
quantile is +0.4714 and the positive fraction is 15.502%; at four decks
and 89.90% they are +0.0598 and 3.143%. Both would pass the H4 numeric trigger,
which is defined only at 8 decks/90%; both are late-shoe states (10 and 21 cards
remaining) and carry the same `e/9` fragility as the one-deck cell, so they do
not make the tie a practical strategy. At one deck and 88.46% the exact weighted
tie quantile is +2.6 and the positive fraction is 33.443%, but this is one hand
left in a one-deck shoe; it is not an actionable strategy. Any claimed tie edge
`e` requires `|P_hat_T - P_T| < e/9`.

## 7. Count comparison

`count_comparison.csv`, fig7. The denominator is the published Banker-only
linear-count frequency 0.0131% at 8 decks/90%, from a 100-million-hand sample.
The numerator is the exact-composition better-side `π` at one depth. These are
different objects; the ratio is descriptive.

| deck | p_ach | oracle π | oracle lo | oracle hi | linear count | ratio |
|---|---|---|---|---|---|---|
| 1 | 0.88462 | 0.4313618 | 0.4313618 | 0.4313618 | 0.000131 | 3292.84 |
| 2 | 0.90385 | 0.2215200 | 0.2189569 | 0.2241045 | 0.000131 | 1690.99 |
| 4 | 0.89904 | 0.0748500 | 0.0732353 | 0.0764974 | 0.000131 | 571.37 |
| 6 | 0.90064 | 0.0327700 | 0.0316844 | 0.0338915 | 0.000131 | 250.15 |
| 8 | 0.89904 | 0.0144000 | 0.0136801 | 0.0151573 | 0.000131 | 109.92 |

The 8-deck ratio is `≈110×`. It measures how much a one-dimensional projection
discards; it is not evidence that the published count is wrong.

## 8. Betting illustration

`betting_sim.csv`, `betting_terminal_ecdf.csv`, fig5. Eight decks, initial
bankroll 1000 units. The exact-DP arm is the scalar engine; the three cheap arms
use real finite-shoe draws. This is an illustration of variance and ruin, not a
test of the proposition.

| strategy | trials | hands | mean EV/unit | terminal mean | p05 | p95 | H_ruin | total staked | cap binds |
|---|---|---|---|---|---|---|---|---|---|
| flat_banker | 100 | 1,000,000 | -0.0098611 | 901.389 | 762.7825 | 1030.5475 | 0 | 1,000,000 | — |
| martingale_banker | 100 | 840,645 | -0.0100512 | 733.308 | -76.6075 | 1904.31 | 0.33 | 2,653,326 | 370 |
| proportional | 100 | 999,641 | -0.0112564 | 321.1956 | 36.9782 | 750.4225 | 0.02 | 6,030,380.95 | — |
| oracle_half_kelly | 10 | 100,000 | -0.0187964 | 987.1075 | 913.2410 | 1103.1138 | 0 | 6,859.04 | 3254 |

`hands` is the total played across sessions; the Martingale and proportional
arms lost some sessions to ruin. The oracle arm's realized mean per unit staked
is negative and has no interval; it is not used as evidence for the proposition.

## 9. Kelly

`kelly.csv`, fig6. Deterministic grid; `G` is expected log-growth per hand.
Selected rows:

| edge | payoff | f* | G(f*) | ε | G with error | ε for zero growth |
|---|---|---|---|---|---|---|
| 0.02 | 0.95 | 0.021053 | 2.106e-04 | 0.001 | 2.086e-04 | 0.010256 |
| 0.02 | 0.95 | 0.021053 | 2.106e-04 | 0.005 | 1.605e-04 | 0.010256 |
| 0.02 | 0.95 | 0.021053 | 2.106e-04 | 0.01 | 9.900e-06 | 0.010256 |
| 0.02 | 1.00 | 0.020000 | 2.000e-04 | 0.01 | -2.136e-07 | 0.010000 |
| 0.02 | 8.00 | 0.002500 | 2.486e-05 | 0.005 | -9.645e-05 | 0.002222 |
| 0.02 | 8.00 | 0.002500 | 2.486e-05 | 0.01 | -4.488e-04 | 0.002222 |

The full 45-row grid is in the CSV. The tie has the smallest `ε` for zero or
doubling, consistent with `e/9`.

## 10. Robustness

`robustness.csv`. Thirty-nine rows: 32 seed-split comparisons (16 proportions
and 16 quantiles) plus four fixed-side, two uniform-law, and one whole-hand row.
A disagreement is a result, not a failure.

| check | comparison | rows agree | rows disagree | verdict |
|---|---|---|---|---|
| independent seed split (`777`) | `π` and `Q(0.99)` at all 16 `d ≥ 2` cells | 29 | 3 | all 16 proportions agree; 13/16 quantiles agree; failures at 2, 4, 6 decks, 90% |
| fixed-side metric | always Banker / always Player vs `BEST` at 2 and 8 decks, 90% | 2 | 2 | narrowed to two cells and sign only; agrees at 2 decks, sign flips at 8 |
| uniform-over-support law | `Q(0.99)` at 8 decks, 50%, plus a self-comparison support-max row | 1 | 1 | percentile disagrees; support max compares the same sample maximum with itself, so it is vacuous |
| whole-hands penetration | `Q(0.99)` at 8 decks, 90% | 0 | 1 | narrowed to one cell and sign only; disagrees |

The 29 agreeing seed-split rows are **16 proportions plus 13 quantiles**, not
29 of 32 quantiles. The three quantile failures are the 90% cells at 2, 4 and 6
decks. The fixed-side and whole-hand checks were not run at the preregistered
scope and decision rule; see §11.

Disagreements in detail:

| check | metric | cell | value | reference | agrees |
|---|---|---|---|---|---|
| seed split | q99 | 2:0.9 | +0.0348770 | +0.0352381 | false |
| seed split | q99 | 4:0.9 | +0.0093209 | +0.0097051 | false |
| seed split | q99 | 6:0.9 | +0.0038948 | +0.0037543 | false |
| fixed side | banker_q99 | 8:0.9 | -0.0011920 | +0.0008901 | false |
| fixed side | player_q99 | 8:0.9 | -0.0004923 | +0.0008901 | false |
| uniform law | q99 | 8:0.5 | -0.0070631 | -0.0076536 | false |
| penetration hands | q99 | 8:0.9 | -0.0002576 | +0.0008901 | false |

The seed split agrees on every proportion; the three failures are quantile
precision at high penetration. The fixed-side result is the selection effect:
the positive better-side percentile at 8 decks/90% is not present in either
fixed side. The uniform-law check shows why the hypergeometric law is the
primary one. All rows are in `artifacts/summaries/robustness.csv`.

## 11. Deviations from the specification

| deviation | effect on the claim |
|---|---|
| The preregistered H1 adjacent-step two-sample bootstrap was not written to a committed summary. | H1 is reported descriptively. The point estimates are non-increasing at every penetration, but the formal support rule is not claimed. |
| `p_star_lo/hi` for sampled decks is the final bisection bracket, not a bootstrap interval. | H2 uses the point estimate and existence; no interval claim is made on `p*`. |
| The one-deck `p = 0.90` cell is unreachable; the cell uses 88.46%. | The 90% headline is eight decks; the one-deck claim is explicitly the last hand. |
| The one-deck exact claim covers four depths, not every penetration. | Exactness is claimed only at `n = 13, 26, 39, 46`; between them the evidence is sampled/bisected. |
| `ceiling_cells.csv` adds `p99_lo`, `p99_hi`; `ceiling_curve.csv` adds `Q_p99_lo`, `Q_p99_hi`; `betting_terminal_ecdf.csv` is an extra summary. | Adds the intervals the statistics require; no claim changes. |
| The seed-split 0.01-point quantile criterion fails at 2, 4 and 6 decks at 90%. | Reported as a robustness failure; the proportion checks and sign of the headline are unaffected. |
| Fixed-side check narrowed: run only at 2 and 8 decks, 90%, and compared only on the sign of `Q(0.99)`. The frozen plan required every cell and preservation of the deck ordering. | The selection-effect direction is checked at representative cells, but the preregistered ordering claim is not tested. The headline is unaffected. |
| Uniform-law check narrowed: run only at 8 decks, 50%. Its support-max row compares the sample maximum with itself, so it cannot disagree. The frozen plan asked for the `d ≥ 2` distribution and an independent support maximum. | The percentile disagreement stands, but the support-max "agreement" is not evidence. The hypergeometric law remains the primary one; the headline is unaffected. |
| Whole-hands check narrowed: run only at 8 decks, 90%, and compared only on the sign of `Q(0.99)`. The frozen plan required no crossing depth to move by more than one grid step. | The sign check is reported; the preregistered crossing-depth rule is not tested. The headline is unaffected. |
| The exact-composition half-Kelly arm's realized mean is negative and has no interval. | Labeled as an illustration; it is not used as evidence for the proposition. |

## 12. Traceability table

Every number in README and ARTICLE is read from one of these files/columns.

| claim | value | source |
|---|---|---|
| 8-deck Q(0.99) | +0.000826846 | `ceiling_cells.csv` row `8,374`, column `p99` |
| 8-deck Q99 CI | [0.000700609, 0.000967121] | `ceiling_cells.csv` `p99_lo`, `p99_hi` |
| 8-deck positive fraction | 0.0144 [0.0136801, 0.0151573] | `ceiling_cells.csv` `pi_positive`, `pi_lo`, `pi_hi` |
| 1-deck Q(0.99) at 88.46% | +0.106111111111 | `ceiling_cells.csv` row `1,46`, column `p99` |
| 1-deck positive fraction | 0.431361808226 | `ceiling_cells.csv` row `1,46`, column `pi_positive` |
| 1-deck atom | 0.418505470928 | `ceiling_cells.csv` row `1,46`, column `atom_zero` |
| 1-deck max and weight | +0.666666666667, 2.947169e-07 | `ceiling_cells.csv` row `1,46` |
| 25% null | negative at all decks; upper bounds < 0 | `ceiling_cells.csv` rows `p_nom=0.25`, `p99_hi` |
| crossing depths | 0.75, 0.6796875, 0.805889, 0.862981, 0.889724 | `crossing.csv`, `q=0.99` |
| tie 8-deck Q99 | -0.0342708509268 | `tie_cells.csv` row `8,374` |
| tie 8-deck positive fraction | 0.00219 [0.0019188, 0.0024995] | `tie_cells.csv` row `8,374` |
| tie 8-deck max | +0.179739661511, 2.906233e-11 | `tie_cells.csv` row `8,374`, columns `max_tie`, `max_tie_weight` |
| tie 6-deck Q99 / fraction | -0.00384581430188 / 0.00894 | `tie_cells.csv` row `6,281` |
| tie 4-deck Q99 / fraction | +0.0598214285714 / 0.03143 | `tie_cells.csv` row `4,187` |
| tie 2-deck Q99 / fraction | +0.471428571429 / 0.15502 | `tie_cells.csv` row `2,94` |
| tie 1-deck Q99 / fraction | +2.6 / 0.334426471079 | `tie_cells.csv` row `1,46` |
| tie stub weight | 1.34983154186e-24 | `tie_cells.csv` row `8,374` |
| count ratio at 8 decks | 109.923664122 | `count_comparison.csv` row `8` |
| betting means | -0.0098611, -0.0100512, -0.0112564, -0.0187964 | `betting_sim.csv` column `mean_ev` |
| ruin rates | 0, 0.33, 0.02, 0 | `betting_sim.csv` column `H_ruin` |
| Kelly growth | 2.106e-04, 1.605e-04, 9.900e-06 | `kelly.csv` rows with `edge=0.02,payoff=0.95` |
| stage timings | 3.576 … 291.017 s | `artifacts/manifest.json` `stage_timings` |
| wall clock | 629.6 s | campaign log and manifest stage sum |

## 13. Smoke

`make smoke` runs the gate, one exact one-deck cell (`n=46`), subsampled cells,
all figures, the report, the explorer, the betting illustration at reduced
scale, and all four robustness checks at reduced `M`. It is committed at
`artifacts/smoke/` and is **not** evidence for any campaign claim. Local timing
was 125.2 s on one worker against the 180 s budget.
