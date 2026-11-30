# The reachable ceiling: a weighted composition edge in punto banco

## Abstract

Exact dynamic programming over the standard baccarat tableau gives the
reachability-weighted distribution of the composition edge in punto banco for
one to eight decks. At eight decks and 90% penetration the weighted 99th
percentile of the better main bet is **+0.00083 per unit** (95% CI **+0.00070 to
+0.00097**; **n = 100,000** sampled compositions), and the edge is positive in
**1.44%** of bet opportunities (95% CI **1.368%–1.5157%**). At one deck the
deepest reachable state is the last hand at 88.46%; the exact census of all 4,915
compositions gives a weighted 99th percentile of **+0.10611 per unit** and a
positive fraction of **43.136%**. At 25% penetration the weighted 99th percentile
is negative for every deck count, from -0.00543 to -0.00885. The raw eight-deck maximum,
+0.02187, is an oracle bound at probability 6.558e-12. The
main limitation is that eight-deck percentiles are sampled, and the tie's
positive tail is not a practical strategy.

## 1. Introduction

A linear count projects the shoe's ten-value composition onto one number. This study asks what the exact
composition is worth at a depth, how that worth is distributed across the shoes
a player meets, and how the distribution changes with deck count.

A support maximum answers "what is the best state that exists"; a player asks
"what edge do I meet, and how often". At one deck and 25% penetration the largest
better-side edge over all 286,550 reachable compositions is +0.01060 per unit,
attained with probability 6.299e-12. The weighted 99th percentile there is
-0.00543. The tie follows the same rule: its all-zero stub is a certain tie worth
+8 per unit but carries probability 3.933e-04 at one deck and one hand left, and
1.350e-24 at eight decks and 90%.

The contribution is an exact engine, an exhaustive one-deck census, hypergeometric
sampling with intervals, the weighted distribution and its 99th percentile, the
crossing depths, and the tie distribution with its degenerate stub named. The betting material is a proposition plus an illustration, not an
experiment that establishes the theorem.

## 2. Related work

Thorp and Walden (1973) prove the fundamental theorem of card counting and apply
it to baccarat and trente-et-quarante [1]. Ethier and Levin (2005) state it
modernly for trente et quarante, not baccarat [2]. Kelly (1956) gives the growth-optimal fraction [3].

The rules, the 80-cell tableau, and the published full-shoe returns come from
Shackleford's basics page and one-to-twelve-decks table [4, 5]. The same source's
appendix gives the removal effects and the frequency with which one fixed linear
count passes break-even in an eight-deck shoe: 0.0131% for Banker at 90%
penetration, from a 100-million-hand sample [6]. The counting-systems page
describes gains of a few basis points and concludes that baccarat is not
countable for practical purposes [7].

Those sources ask which count to use and what it is worth. This study asks for
the weighted law of the exact composition edge and its decay in deck count. We
found no peer-reviewed computation of that object here. The comparison with
0.0131% is descriptive and is explained as an object mismatch in Section 5.6.

## 3. Rules and model

A shoe of `d` decks contains 16 cards of value 0 and four of each value 1–9 per
deck. Suits are irrelevant to every payoff and are never modelled: two
compositions with the same ten value counts have identical conditional EV.

A hand deals Banker, Player, Banker, Player. A two-card total of 8 or 9 is a
natural and both sides stand. Otherwise the Player draws on 0–5 and stands on
6–7. If the Player stands, the Banker draws on 0–5; that branch is not the
tableau for Banker totals 3–5. If the Player draws, the Banker follows the
published 80-cell tableau. Banker pays +0.95 on a win, -1 on a loss, and pushes
on a tie; Player pays +1, loses -1, and pushes on a tie; Tie pays +8, loses -1,
and wins on a tie. With outcome probabilities `P_B`, `P_P`, `P_T`, the edges per
unit staked are `E_b = 0.95 P_B - P_P`, `E_p = P_P - P_B`, and `E_t = 9 P_T - 1`.
The identity `E_b + E_p = -0.05 P_B` is a test: the two main bets can never both
be positive, so `BEST = max(E_b, E_p)` is positive exactly when one side is.

The engine sums over the seven-stage draw tree, enumerating two-card hands as
multisets (55 classes rather than 100 ordered pairs; 3,025 four-card classes
rather than 10,000 tuples). The hand's four to six cards are integrated out
inside the dynamic program and are never subtracted from the composition first.
That conditioning invariant separates the edge available at bet time from a
manufactured after-the-fact edge. Penetration is `n`, the cards already out of
play; there is no burn or cut card. The grid is `d ∈ {1, 2, 4, 6, 8}` and
nominal penetration `{0, 0.25, 0.5, 0.75, 0.9}`, with `n = min(round(p · 52d),
52d - 6)`. The cap exists because a hand may need six cards. Achieved penetration
is printed everywhere. One deck's largest reachable depth is 46 cards, or 88.46%,
so 90% is unreachable and the last cell is the last hand.

## 4. Method

The unit is one bet opportunity: a pair `(d, n)` plus one reachable composition
`C`, with outcome `EV(C)`. The primary estimand is the weighted 99th percentile
`Q(0.99)` of `BEST` under the hypergeometric law of the stub, `w(C) = prod_v
binom(cap_v, c_v) / binom(52d, n)`. The positive fraction `pi = P(BEST > 0)`, the
atom `a = P(BEST = 0)`, and the weighted mean are secondary; the support maximum
`K` is descriptive only.

One deck is an exhaustive census at `n ∈ {13, 26, 39, 46}`: 286,550, 1,868,755,
286,550 and 4,915 compositions, 2,446,770 in total, each weighted exactly. There
is no sampling error there and no coverage between those depths. The `n = 0`
point is one composition in every deck count, so those rows are exact censuses
even for two to eight decks. The exact claim covers the four named one-deck penetrations.

For `d ≥ 2` the design draws `n` cards uniformly without replacement and
evaluates the exact composition. That makes `C` multivariate-hypergeometric with
the law a real shoe follows; it is not a uniform sample of the support. Each of
the 16 sampled cells has `M = 100,000`. Seeds flow from
`SeedSequence(master_seed = 20261129)` with one key per chunk; the parallel unit
is a contiguous chunk of at most 5,000 compositions, and results are accumulated
in lexicographic order so worker count cannot change a bit. The simulation uses
`SeedSequence(20261130)`.

Proportions carry Wilson 95% intervals; sampled quantiles carry percentile
bootstrap intervals with `B = 2,000`. The weighted quantile is the smallest `x`
with cumulative weight at least `q`, tested against a brute-force sum on the
4,915-row fixture. Strict `>` defines a positive edge. The atom is material
(0.418505 at one deck and 46 removed).

The power arithmetic was fixed before the campaign: the two-sample MDE is 0.152
percentage points for `pi`, and 0.35 points for `Q(0.99)` at one deck from a
measured density. The confirmatory family is `{H1, H2, H4}` with Holm correction. The preregistration was committed as `69b3ab8` before the campaign.
The campaign command is `python -m baccarat_ceiling.cli --full`; it completed in
629.6 s on 12 workers against a 900 s cap.

## 5. Results

### 5.1 The engine reproduces the published values

The gate passes all 45 rows: 15 full-shoe values at `1e-9` (worst difference
2.28e-15) and 30 removal effects at one unit of `1e-7` (worst 0.491). The
eight-deck full shoe gives `E_b = -0.0105790578425`, `E_p = -0.0123508132892`,
and `E_t = -0.143596287787`.

### 5.2 The weighted distribution and its 99th percentile

The weighted 99th percentile falls monotonically with deck count: +0.106111 at
one deck and 88.46%, +0.035238 at two decks and 90.38%, +0.009705 at four,
+0.003754 at six, and +0.000827 at eight. The positive fraction falls from
43.136% exact at one deck to 1.440% at eight, with a Wilson interval of 1.368% to
1.5157%.

| deck | achieved p | n evaluated | Q(0.99) [95% CI] | positive fraction [95% CI] | atom at zero | max (weight) |
|---|---|---|---|---|---|---|
| 1 | 88.46% | 4,915 | +0.106111 (exact) | 43.136% (exact) | 0.418505 | +0.666667 (2.947e-07) |
| 2 | 90.38% | 100,000 | +0.035238 [0.034270, 0.036395] | 22.152% [21.896%, 22.410%] | 0.026220 | +0.143545 (1.507e-06) |
| 4 | 89.90% | 100,000 | +0.009705 [0.009325, 0.010024] | 7.485% [7.324%, 7.650%] | 0.000010 | +0.048253 (1.448e-08) |
| 6 | 90.06% | 100,000 | +0.003754 [0.003582, 0.003950] | 3.277% [3.168%, 3.389%] | 0.000000 | +0.024089 (5.499e-09) |
| 8 | 89.90% | 100,000 | +0.000827 [0.000701, 0.000967] | 1.440% [1.368%, 1.516%] | 0.000000 | +0.021869 (6.558e-12) |

**Table 1.** Weighted better-main-bet distribution at the deepest grid cell of
each deck count. Units: profit per unit staked. One-deck entries are exact;
sampled cells are `M = 100,000` draws, with bootstrap intervals on quantiles and
Wilson intervals on proportions. The last column is an oracle bound, exact for
one deck and a sample-max lower bound for two to eight decks, always with the
probability of the attaining state.

At eight decks and 90% the sample maximum is +0.021869 at weight 6.558e-12, one
state in about 1.52e11 shoes. The sample covers 3.29e-05 of the support, so the
true maximum is at least this value and almost certainly larger; the maxima in
Table 1 are not a ceiling for `d ≥ 2`. At 88.46%, 41.8505% of the
weighted mass sits exactly at zero, so the non-strict `P(BEST >= 0)` would look
stronger than the strict positive fraction. Figure 3 shows the four exact
one-deck distributions.

![Figure 3](artifacts/figures/fig3_edge_distribution.png)

**Figure 3.** Weighted CCDF of `BEST` at the four one-deck census depths
(n = 286,550, 1,868,755, 286,550 and 4,915 compositions; exact). Units: profit
per unit staked. The 99th percentile is marked at each depth.

### 5.3 The 25% null stands

At 25% penetration the weighted 99th percentile is negative at all five deck
counts: -0.00543 at one deck, -0.00702 at two, -0.00811 at four, -0.00857 at six,
and -0.00885 at eight. All 95% upper bounds are below zero, so H3 stands. The
one-deck positive fraction is 3.181e-06; for two to eight decks the sample
contains no positive composition, with a Wilson upper bound of 3.841e-05. The
one-deck support maximum is +0.01060 for Player at weight 6.299e-12, while the
weighted 99th percentile is -0.00543. At 50% the quantile is negative at every
deck count; at 75% it is positive only for one and two decks (+0.016757 and
+0.003815).

### 5.4 Crossing depths and the failure of H2

One deck gives a crossing at 0.75 on the census grid, with the bracket (0.5,
0.75]. Sampled bisections give 0.6797 for two decks [0.671875, 0.6796875], 0.8059
for four, 0.8630 for six, and 0.8897 for eight [0.880409, 0.889724]. The eight-deck crossing exists at or below 90%,
satisfying one clause of H2. The monotonicity clause fails: the two-deck
crossing, 0.6797, is below the one-deck crossing, 0.75. The preregistered rule
therefore does not support H2; we report the curve as descriptive with the
inversion stated rather than smoothed away.

### 5.5 The tie bet: positive tail, no practical edge

At eight decks and 90% the weighted tie 99th percentile is -0.034271, and the
weighted fraction of compositions with positive tie edge after commission is
0.219% [0.1919%, 0.2499%]. Both clauses of the practical-edge trigger fail (the
fraction is below 1%, the quantile negative), so the result is "no practical
edge" at the deepest eight-deck cell. The maximum tie edge there is +0.179740 at
probability 2.906e-11; the all-zero stub (`E_t = 8`) has probability 1.350e-24
and is excluded from the headline.

At one deck and 88.46% the exact quantile is +2.6, the positive fraction is
33.443%, and the maximum is +8 at the all-zero stub with weight 3.933e-04. This
is one hand left: an exact statement about that state, not evidence that the tie
is beatable. At four decks and 90% the quantile and fraction are +0.059821 and
3.143%; at six decks and 90% they are -0.003846 and 0.894%. No sentence here implies an actionable
tie strategy. Any claimed tie edge `e` requires `|P_hat_T - P_T| < e/9`; the
payoff is 8:1 on a roughly 9.5% event, which is why a small edge is fragile.

### 5.6 Oracle versus linear count: an object mismatch

The published 0.0131% is the frequency with which one fixed linear count, betting
Banker only, passes break-even over all hands of an eight-deck shoe, from a
100-million-hand sample [6]. This study's 1.44% (about 1.5%) is the weighted
fraction of exact ten-value compositions at one fixed depth for which the better
of Banker and Player has positive edge after commission, from 100,000
hypergeometric draws. The instruments differ: exact composition versus one
linear count, both main bets versus Banker only, one fixed depth versus all
hands, and 100,000 draws versus 100 million hands. The ratio is 109.9×; it
measures how much the projection discards, not an error in the published count.

### 5.7 Betting systems: a proposition and an illustration

The proposition and proof are in `docs/proposition.md`. Let `C_t` be the
composition at the start of hand `t`, `F_t` the information generated by the
shuffle and past hands, `b_t` a non-negative `F_t`-measurable stake, and `Y_t`
the payoff of one unit on a fixed bet. Under predictability, exact payoffs, and a
bounded or outcome-independent horizon, `E[sum b_t Y_t] = E[sum b_t m(C_t)]`
where `m(C_t)` is the exact per-hand edge. If `m(C_t) <= -c < 0` on every
reachable state, every stake sequence with positive expected total stake has
negative expected profit. The mean is invariant; the distribution is not. The
theorem does not cover a stopping rule that depends on the bankroll.

The simulation is an illustration, not a test. Over 100 sessions of 1,000,000
hands at eight decks, flat Banker lost 0.009861 per unit staked, Martingale lost
0.010051, and proportional lost 0.011256. Martingale ruined 33% of sessions and
reached the 100-unit cap at a median hand of 370; proportional ruined 2%. The
terminal 5th to 95th percentile ranges were 762.78 to 1030.55, -76.61 to 1904.31,
and 36.98 to 750.42: distributional differences at essentially the same negative
mean. The exact-composition half-Kelly arm (10 sessions of 100,000 hands) had a
realized mean of -0.018796 with no interval and is not evidence for or against
the proposition.

![Figure 5](artifacts/figures/fig5_betting.png)

**Figure 5.** Terminal-bankroll ECDFs for the four illustrative arms (100
sessions for the fixed-stake arms, 10 for the exact-composition arm; 1,000,000
and 100,000 hands). Markers describe the 5th to 95th percentile of sessions. The
figure illustrates variance and ruin, not a test of the expected-value
proposition.

### 5.8 Kelly sizing under estimation error

At an edge of 0.02 and a Banker payoff of 0.95, the growth-optimal fraction is
0.021053 and growth is 2.106e-04 per hand. An error of 0.005 in the win
probability leaves 1.605e-04, about three quarters of the growth; an error of
0.01 leaves 9.900e-06, almost none. At a Player payoff of 1 the same edge and
an error of 0.01 turn growth negative (-2.136e-07). For the tie an edge of 0.02
implies a fraction of 0.0025; an error of 0.005 already makes growth negative,
and the error that doubles the fraction is 0.002222.

## 6. Robustness

The independent seed split (`master_seed = 777`) agrees on every proportion; 29
of 32 quantile comparisons pass the 0.01-percentage-point criterion. The three
failures are the 90% quantiles at two, four and six decks; the largest is four
decks at 90%, where the split quantile is 0.009321 against 0.009705. This is a
quantile-precision limit at high penetration, not a sign reversal.

The fixed-side check agrees at two decks and 90% (Banker 0.019444, Player
0.030159, both positive) and disagrees at eight decks and 90%, where both fixed
sides are negative while the better-side quantile is +0.000827. That is the
selection effect: the positive eight-deck percentile comes from choosing the
better side, not from either fixed side.

The uniform-over-support law agrees on the support maximum at eight decks and 50%
(-0.006286 in both) and disagrees on the 99th percentile (-0.007063 against
-0.007654). The hypergeometric law is the one that answers the question; the
uniform law over-weights states a player never meets. The whole-hands penetration
definition disagrees at eight decks and 90% (quantile -0.000258 against 0.000890).
All four checks are in `artifacts/summaries/robustness.csv`; a disagreement is a
result, not a failure.

## 7. Threats to validity

Eight-deck percentiles are sampled: the intervals are bootstrap intervals on
100,000 draws, and the sample covers 3.29e-05 of the reachable support at 90%.
That is adequate for a 99th percentile and inadequate for a support maximum; we
treat the maximum as a lower bound and never as a ceiling. The one-deck cap means
the 88.46% cell is the last hand, and the exact claim covers four depths, not a
continuum. The oracle assumes error-free exact composition knowledge and optimal
selection at every hand: this is an information ceiling, not a human strategy.

The atom at zero makes the strict `>` convention material; we print the atom and
the non-strict quantity so the convention is visible. The missing burn and cut
cards relabel penetration but do not change the conditional EV at a composition;
achieved `n` is printed everywhere. The comparison with 0.0131% is an object
mismatch, not a like-for-like benchmark. The preregistered H1 rule required
adjacent-step bootstrap intervals; those difference intervals are not in the
committed summaries, so the formal H1 test was not evaluated. The point
estimates are non-increasing at every penetration, but we report them as
descriptive. H2's monotonicity failure and the seed-split quantile failures are
negative results, not noise to be smoothed away.

## 8. Reproducibility

`make setup`, `make test`, `make smoke`, `make full`, and `make verify` are the
entry points. `make verify` recomputes the gate, the full-shoe inversion, the
ceiling monotonicity, the crossing consistency, the count ratio, and the
committed expected headline without importing the figure or report modules. The
manifest records the config digest, master seed, preregistration SHA, code
commit, versions, platform, commands, chunk count, timings, and a hash for every
summary and figure. The full campaign took 629.6 s on 12 workers; the stage
timings are 3.58 s for the gate, 174.14 s for the ceiling cells, 31.67 s for the
crossing, 291.02 s for the betting illustration, 104.01 s for robustness, and
24.05 s for figures and the report. The smoke path is 125.2 s on one worker,
inside 180 s; the test suite was 133.78 s at the campaign commit.

Determinism is enforced at the chunk level: each chunk has its own spawn key,
results are accumulated in lexicographic order, and one census cell and one
eight-deck cell are identical at one and four workers. Figures are regenerated
from summaries; the headline test rebuilds the one-deck census in
process and reads the committed final values with explicit tolerances. No number here is copied from a pilot or smoke run.

## 9. Conclusion

What is established: the reachability-weighted distribution of the exact
composition edge for one to eight decks, its 99th percentile, positive fraction
and atom, the deck-count decay, the crossing depths, and the tie distribution
with its named stub. The 25% null stands for every deck count. The eight-deck
crossing exists at 0.8897, but H2's monotonicity clause fails: the two-deck
crossing is lower than the one-deck crossing. The oracle maximum is reported only
with the probability of the state that attains it.

What is not established: that a human captures this edge, that the tie is a
practical bet, that the illustration tests the proposition, or anything about
side bets, commission-free variants, the Red-8 rule, or continuous shufflers. The eight-deck maxima are lower bounds, the one-deck exact
claim covers four depths, and the deepest one-deck state is the last hand.

## References

[1] Thorp, E. O.; Walden, W. E. (1973). The Fundamental Theorem of Card Counting
with applications to Trente-et-Quarante and Baccarat. *International Journal of
Game Theory* 2:109–119. DOI 10.1007/BF01737563.

[2] Ethier, S. N.; Levin, D. A. (2005). On the fundamental theorem of card
counting, with application to the game of trente et quarante. *Advances in
Applied Probability* 37:90–107. DOI 10.1239/aap/1113402401.

[3] Kelly, J. L. (1956). A New Interpretation of Information Rate. *Bell System
Technical Journal* 35(4):917–926. DOI 10.1002/j.1538-7305.1956.tb03809.x.

[4] Shackleford, M. *Baccarat* (Basics). Wizard of Odds, updated 2026-11-18.
https://wizardofodds.com/games/baccarat/basics/

[5] Shackleford, M. *Baccarat Odds for 1 to 12 Decks*. Updated 2026-08-03.
https://wizardofodds.com/games/baccarat/one-to-twelve-decks/

[6] Shackleford, M. *Baccarat card counting — Effects of removing a card*
(Appendix 2). Updated 2026-08-03.
https://wizardofodds.com/games/baccarat/appendix/2/

[7] Shackleford, M. *Card Counting in Baccarat*. Updated 2026-08-03.
https://wizardofodds.com/games/baccarat/card-counting/

All seven sources were fetched on 2026-11-29; [4]–[6] were re-fetched on
2026-11-30. `docs/references.md` carries the verification status and use.
