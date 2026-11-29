# Method

This document records every modelling choice, the estimator conventions, the
validation gate, and the cost of each simplification if it is wrong. The
specification is `specs/baccarat-counting-ceiling/SPEC.md`; the preregistration
is `docs/preregistration.md`.

## 1. Rules and model

Punto banco, standard rules, no burn card and no cut card. Penetration is `n`
cards already dealt and out of play. Ace = 1, 2–9 = pip, 10/J/Q/K = 0. A
composition is `C = (c_0, …, c_9)`, `sum C = 52d − n`, with caps `c_0 ≤ 16d` and
`c_v ≤ 4d` for `v = 1..9`. Suits are irrelevant to every payoff and are never
modelled; two compositions with the same value counts have identical
conditional EV.

Dealing order is Banker, Player, Banker, Player, then the Player's third card if
drawn, then the Banker's third card if drawn. A natural (two-card total 8 or 9)
ends the hand. The Player draws on 0–5 and stands on 6,7. If the Player stands,
the Banker draws on 0–5, which is **not** the tableau for Banker totals 3–5.
If the Player draws, the Banker follows the 80-cell tableau in
`src/baccarat_ceiling/tableau.py`.

Payoffs: Banker win `+0.95`, loss `−1`, tie push `0`; Player win `+1`, loss
`−1`, tie push `0`; Tie win `+8`, loss `−1`. With outcome probabilities
`P_B, P_P, P_T`, `E_b = 0.95 P_B − P_P`, `E_p = P_P − P_B`, `E_t = 9 P_T − 1`.
The identity `E_b + E_p = −0.05 P_B ≤ 0` is a test: the two main bets can never
both be positive, so `BEST = max(E_b, E_p) > 0` iff exactly one is positive.

## 2. Exact EV

`ev_reference` is the normative scalar DP: it sums over the seven-stage draw
tree, enumerating two-card hands as multisets (55 classes, so 3,025 four-card
classes rather than 10,000 ordered tuples). It asserts that terminal deal
weights sum to one, which catches a missing branch.

`ev_batch` is the vectorised kernel. It follows the specification's shape
contract: `pt` and `bt` are scalars from the pair loop, so `PAY[pt, bt]` is one
`(3,)` row lifted by `[None, :]` and broadcast against `(M, 1)`. In the
Banker-draw branch the single-card correction is `G[r]`, not `C4[:, r] * G[r]`:
`C5 = C4 − e_r` removes one copy, not `C4[r]` copies. The count-weighted form is
wrong by up to O(32) and is rejected with a numeric counter-example test. The
two stand branches are vectorised separately: the Banker-stand branch divides by
`N4` and needs no correction; the Player-stands branch draws from `C4`.

The elementwise contraction is used instead of a BLAS matmul so that a fixed row
computes the same bits regardless of the batch size. That is what makes
`--workers 1` and `--workers 4` byte-identical.

## 3. Information at bet time

The engine is called with the composition **at the moment of betting**, before
any card of the current hand is dealt. The hand's four to six cards are
integrated out by the DP and are never subtracted from `C` first. Subtracting
the hand and recomputing on the shorter stub computes the next hand from a stub
that produced the removed cards and manufactures fake edges. `n` (depth at bet
time) and the hand's cards (internal to the DP) are kept separate.

## 4. Estimands

- `Q_{d,n}(q)`: smallest `x` with cumulative weight `Σ_{BEST ≤ x} w ≥ q`.
- `π_{d,n} = P(BEST > 0)` weighted; `a_{d,n} = P(BEST = 0)` weighted.
- `K_{d,n}`: support maximum, always reported with `w(C*)` and, for `d ≥ 2`,
  labelled a sample-max lower bound at `M` with the coverage `M / support(n)`.
- `p*_q(d)`: smallest penetration with `Q(q) > 0`.
- `R(·)`: full-shoe EV (validation target).
- `G(f)`: expected log-growth per hand of a Kelly-fraction bet.

Strict `>` defines a positive edge: a zero-EV bet returns the stake and produces
no profit. The atom is large enough to matter (at one deck, `n = 46`, it is
about 42% of the weighted mass), so every table prints `π`, `a`, and
`P(BEST ≥ 0)`.

## 5. Design and coverage

`d ∈ {1,2,4,6,8}`; nominal `p ∈ {0, 0.25, 0.5, 0.75, 0.9}`;
`n = min(round(p·52d), 52d−6)`. The cap exists because a hand may need six cards.
Achieved penetration `n/(52d)` is printed everywhere. One deck's largest
reachable depth is 46 (88.46%), so `p = 0.90` is unreachable for one deck.

One deck: exhaustive census at `n ∈ {13, 26, 39, 46}`; `n = 0` is the single full
shoe. Every composition is enumerated and weighted by its exact hypergeometric
probability. The exact claim is narrowed to those four named depths; between
them there is no census.

`d ≥ 2`: unbiased sampling from the multivariate hypergeometric law of the stub,
`M = 100,000` per cell, 16 cells. This is not a uniform sample of the support. The
uniform-over-support law is run only as robustness check 3, with self-normalized
importance weights `1 / prod binom(cap_v, c_v)` on the same hypergeometric draw;
it is exact for the target up to Monte Carlo error and needs no rejection loop.

## 6. Randomisation and chunking

Seeds flow from `SeedSequence(master_seed=20261129)` with one key per chunk,
`spawn_key = (d_index, p_index, chunk_index)`. The simulation uses
`SeedSequence(20261130)` with one key per `(strategy, replication_block)`. H2
bisection step seeds are `(d_index, 99, step)`. The global RNG is never used.

The parallel unit is a chunk, not a cell: each cell is split into contiguous
lexicographic blocks of, at most, 5,000 compositions. Results are concatenated
in task order and then sorted lexicographically before summing, so worker count
cannot change a bit. The manifest records `chunk_count` and per-cell timings.

## 7. Statistics

- One-deck census: exact. Weighted quantiles use the cumulative-weight rule and
  are tested against a brute-force cumulative sum on the 4,915-row `n = 46`
  fixture.
- `d ≥ 2` proportions: Wilson score interval, 95%.
- `d ≥ 2` quantiles: percentile bootstrap over the `M` compositions, `B = 2,000`,
  seeded from the cell `SeedSequence`, `method="inverted_cdf"` to match the
  census convention.
- Deck-count comparisons (H1): unpaired two-sample bootstrap of the quantile
  difference, `B = 2,000`.
- H2: `p*` from a bisection on `n` to 0.01 in penetration, `M = 20,000` per step.
  The reported `p_star_lo/hi` is the final bisection bracket, a deterministic
  bracket, not a bootstrap interval.
- Multiplicity: Holm–Bonferroni over `{H1, H2, H4}`, α = 0.05 family-wise.
- MDE: `π` uses the Wilson half-width and the two-sample formula
  `2.80·√(2·π(1−π)/M)`; `Q(0.99)` uses `SE = √(q(1−q)/M)/f` with `f` measured
  per cell from a narrow quantile band. The H1 decision requires the observed
  difference to exceed the cell's MDE.

## 8. Validation gate

Hard blocker. The gate compares the engine against:

1. 15 full-shoe EVs (five deck counts × three bets) at `1e-9`.
2. 30 single-card removal effects in an 8-deck shoe, in units of `1e-7`, with a
   tolerance of one unit.
3. The exact 8-deck outcome integers (banker, player, tie) from an integer DP
   over ordered six-card deals, and the total `(416)_6`.
4. The EV inversion `P_B = −(E_b+E_p)/0.05`, `P_P = E_p+P_B`, `P_T = (1+E_t)/9`
   must give probabilities in `[0,1]` summing to one.
5. Two five-decimal spot checks from the basics page: 1-deck Banker and 6-deck
   Tie.

The specification's section 9.3 row labels the 8-deck tie value
`-0.143596287787236` as "6-deck". The basics page prints `-0.144382` for six
decks and `-0.143596` for eight. The spot check uses `-0.144382`; the 8-deck
value is already covered by the 15-digit rows. This is reported to the
controller and recorded in the preregistration.

## 9. Betting simulation

Four arms, eight decks, initial bankroll 1000 units (a presentation parameter,
not a result):

- `flat_banker`: 1 unit on Banker every hand.
- `martingale_banker`: Banker; double after a loss, reset after a win or push,
  cap at 100; a capped bet is placed at the cap and the progression continues.
- `proportional`: `clamp(0.01·B, 1, 100)`, floored to 0.01.
- `oracle_half_kelly`: if `BEST(C) > 0`, bet the better side at
  `0.5·f*(P̂)` of bankroll, else no bet; `clamp(·, 1, 100)`.

Hands are dealt from a real finite shoe by the exact rules; the oracle maintains
the exact composition and calls the scalar DP at every hand. Ruin (`B < 1`) ends
a session and is counted in `H_ruin`. `stake_cap_binds_at` is the median first
hand at which a stake reaches 100, or NaN if it never does. The simulation is an
illustration of distributional consequences, not a test of the proposition.

## 10. Kelly

For win probability `P`, net win `b`, loss `L`, push `T = 1−P−L`:
`G(f) = P ln(1+fb) + L ln(1−f)`, `f* = (Pb−L)/(b(P+L))`. The error analysis uses
the true probabilities at the misestimated fraction; the loss is second order in
`ε`. The error that doubles the fraction is `ε = (Pb−L)/(b+1)`, which is `e/9`
for the Tie's 8:1 payoff. Table limits are computed from the actual `f*`, not
asserted.

## 11. Modelling choices and the cost if wrong

| choice | why it is safe / cost if wrong |
|---|---|
| Suits and ranks collapsed to ten value classes | Exact for EV and every reported quantity; no cost. |
| No burn card, no cut card | The burn card only relabels `n`; achieved `n` is printed. If the burn rule is imposed, achieved penetration shifts by at most `10/(52d)`. |
| Third card by the tableau, not by choice | The tableau is mandatory; a free-choice variant could only raise the ceiling, so these values are a lower bound there. |
| Ties push on Banker/Player | The published gate uses the push rule; a tie-loses variant shifts `E_b, E_p` by about `−0.0952` each. Out of scope. |
| Dealer draws from a finite shoe | Replacing draws with replacement moves 8-deck `E_b` by about 0.6 bp; the gate catches it. |
| Only the exact composition is known to the bettor | This is the treatment, not a simplification: a linear counter sees a projection of `C`. |
| The all-zero stub is included in the tie tables | It is a certain tie (`E_t = 8`, `BEST = 0`); it is named and excluded from the headline, not silently dropped. |
| 1-deck exact claim covers four depths only | Between them the smoke uses samples; the article must not read the exact claim as covering all penetrations. |
| Uniform-over-support robustness uses importance weights | It is exact for the target law up to Monte Carlo error; it is a robustness check, not the primary law. |
| H2 interval is a bisection bracket | It is a deterministic bracket, not a bootstrap interval; the H2 decision uses the point estimate and existence. |
| Betting simulation initial bankroll 1000 | It is a presentation parameter; the proposition is independent of it. A different bankroll changes the ECDF and ruin rate, not the mean-EV claim. |
| Oracle DP uses the scalar engine | It is exact but about 18 ms per hand on this machine, so the 100k-hand arm is parallelised over 10 blocks. |

## 12. Smoke reductions and deviations from the specification's smoke path

`make smoke` runs the gate, a 20,000-composition subsample at one deck `n = 13`,
the exact `n = 46` census, 3,000-composition subsamples at `n = 26` and `n = 39`,
eight 2,000-composition cells at two and eight decks, two 2,000-composition cells
at four and six decks, the simulation at roughly 1/100 scale, all four robustness
checks at reduced `M`, all seven figures, the report, the explorer, and the
manifest. The crossing search is a grid scan in smoke mode; the full run uses
bisection for `q = 0.99`.

Additional committed columns, required by the statistics the specification asks
for but absent from its column list: `p99_lo`, `p99_hi` in `ceiling_cells.csv`
and `Q_p99_lo`, `Q_p99_hi` in `ceiling_curve.csv` (the H1 quantile interval);
and `betting_terminal_ecdf.csv`, which is the data fig5 needs beyond the summary
columns. Both are recorded in `IMPROVEMENTS.md`.

## 13. Reproducibility

`make smoke` and `make full` write a manifest with the config digest, master
seed, prereg commit, package versions, commands, chunk count, cell timings, and
artifact hashes. `generated_utc` and `cell_timings` are the only volatile fields.
A test runs one census cell and one eight-deck cell at one and four workers and
compares the summaries; another runs the fast smoke twice and compares every
artifact byte for byte.
