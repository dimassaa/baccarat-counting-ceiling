# Preregistration — baccarat-counting-ceiling

Status: **frozen before the campaign**. Committed at `prereg-v1`; the campaign
manifest records this commit's SHA as `prereg_sha`. Any mismatch between this
file in `HEAD` and the SHA in the manifest invalidates the run.

Specification of record: `specs/baccarat-counting-ceiling/SPEC.md`, revision 2,
2026-11-29. This document restates the hypotheses, estimands, tests, sample
sizes, decision rules, seeds, and stopping rules exactly. Where this document
and the specification disagree, the specification wins and the disagreement is
a defect to be reported, not silently resolved.

## 1. Question and primary object

For punto banco dealt from a shoe of `d` decks, let `C` be the exact remaining
composition at the moment of betting and `E_b(C)`, `E_p(C)`, `E_t(C)` the exact
expected profit per unit staked on Banker, Player, and Tie under the standard
tableau and 5% commission. Define

```
BEST(C) = max(E_b(C), E_p(C))
w_{d,n}(C) = prod_v binom(cap_v, c_v) / binom(52d, n)
```

The primary object is the reachability-weighted law of `BEST` at depth `n`,
summarised by the weighted 99th percentile `Q_{d,n}(0.99)`, the atom
`a = P(BEST = 0)`, and the weighted positive fraction `π = P(BEST > 0)`.
The raw support maximum `K` is a secondary oracle bound and is reported only
with the weight `w(C*)` of the state that attains it. The question "at which
depth does the edge stop being negative" is answered on the weighted object,
not on the support maximum.

Sign convention: EV per unit staked, player's perspective, after commission.
Strict `>` defines a positive edge. Every table prints `π`, `a`, and
`P(BEST ≥ 0)` so the convention cannot be hidden.

## 2. Hypotheses, metrics, and decision rules

The hypothesis family for Holm–Bonferroni (α = 0.05 family-wise) is
`{H1, H2, H4}`. `H3` is a one-sided bound. `H5` and `H6` are descriptive or
identities and carry no p-value.

| ID | hypothesis | primary metric | predicted direction | test | decision rule |
|---|---|---|---|---|---|
| H1 | The weighted edge distribution decays with deck count at fixed penetration. | `Q_{d,p}(0.99)` with a 95% bootstrap CI, plus the weighted CCDF, `π`, `a`. | decreasing in `d`. | Exact for one deck; unpaired two-sample bootstrap of the quantile difference for `d ≥ 2`, cells matched by penetration fraction, `B = 2000`. The 1-deck cell attains 88.46%; it is compared at that value or excluded, declared per comparison. | Support iff the point estimate is non-increasing in `d` at every penetration, at least 3 of 4 adjacent steps have a 95% CI for the difference excluding 0, **and** each such step's observed difference exceeds that cell's measured MDE (§5). Otherwise the step is descriptive. The support maximum is never used. |
| H2 | The weighted 99th percentile becomes positive above a penetration that grows with deck count. | `p*_0.99(d) = min{p : Q_{d,p}(0.99) > 0}`. | increasing in `d`. | One deck exact on the census grid. `d ≥ 2`: MC bisection on `n` at `M = 20,000` per step. | Support iff `p*_0.99(d)` is non-decreasing in `d` and `p*_0.99(8)` exists in `(0.75, 0.90]`. If it does not, H2 fails and the null ("no positive weighted p99 at or below 90% for 8 decks") is reported as the result. |
| H3 | **Null:** at 25% penetration the weighted 99th percentile of the edge is negative for every deck count. | `Q_{d,0.25}(0.99)`. | `< 0`. | Exact for one deck; for `d ≥ 2`, bootstrap 95% upper bound on the quantile. | Null stands iff the 95% upper bound is `< 0` in all five cells. This is a statement about a quantile, not about the support maximum; the maximum is reported separately with its weight. |
| H4 | The Tie bet has a positive weighted 99th-percentile edge at 90% penetration, and the weighted fraction of shoes with positive tie edge after commission is measurable and reported. | `Q^t_{d,p}(0.99)`, `π^t_{d,p}`, the tie's atom, and the named degenerate stub. | `> 0` at 90%. | Exact for one deck; MC for `d ≥ 2`. | "Practical edge" is claimed only if `π^t ≥ 1%` with a Wilson 95% lower bound `> 0` **and** `Q^t(0.99) > 0` at `d = 8, p = 0.90`. Otherwise the headline is "no practical edge" and the positive-fraction numbers are still reported. Every tie sentence states penetration, `w(C*)`, the weighted fraction, the estimation-error condition `|P̂_T − P_T| < e/9`, and the all-zero stub (`C = (52d−n, 0, …, 0)`, `E_t = 8`, `BEST = 0`), which is excluded from the headline. |
| H5 | A perfect linear count captures a small fraction of the oracle edge. | Ratio of `π` (oracle, all compositions, better-side selection) to the published Banker-only 0.0131% (8 decks, 90%). | oracle ≫ count. | Descriptive ratio with a Wilson CI on the numerator; the denominator is a published constant. | Reported as a descriptive ratio, never as a refutation. The object mismatch (10-counter oracle over both main bets at one fixed depth vs one fixed linear count, Banker only, frequency over all hands of a shoe) is stated in full. |
| H6 | (identity) For every `(d, n)`, the hypergeometric-weighted mean of the conditional EV equals the full-shoe EV. | `|Σ_C w(C)E(C) − E(shoe)|`. | `= 0`. | Exact for one deck; MC check for `d ≥ 2`. | Exact: `≤ 1e-12`. MC: `|Δ| ≤ 4·SE`, `SE = SD/√M`. A failure in either case blocks the run. |

## 3. Design, grid, and coverage

Unit of analysis: one bet opportunity, a pair `(d, n)` plus one reachable
composition `C`; the outcome is the 3-vector `EV(C)`.

`d ∈ {1, 2, 4, 6, 8}`; nominal penetration `p ∈ {0, 0.25, 0.5, 0.75, 0.9}`;
`n = min(round(p·52d), 52d−6)`. The cap exists because a hand may need six
cards. Achieved penetration is `n/(52d)` and is printed everywhere.

| d | N = 52d | n(0) | n(.25) | n(.5) | n(.75) | n(.9) | achieved p at .9 |
|---|---|---|---|---|---|---|---|
| 1 | 52 | 0 | 13 | 26 | 39 | 46 | 88.46% |
| 2 | 104 | 0 | 26 | 52 | 78 | 94 | 90.38% |
| 4 | 208 | 0 | 52 | 104 | 156 | 187 | 89.90% |
| 6 | 312 | 0 | 78 | 156 | 234 | 281 | 90.06% |
| 8 | 416 | 0 | 104 | 208 | 312 | 374 | 89.90% |

The one-deck reachable set is `n ∈ {0, …, 46}` and nothing else. At `n = 46`
the next hand is the last one; `p = 0.90` is unreachable for one deck.

Coverage rule:

- **One deck:** exhaustive census at `n ∈ {13, 26, 39, 46}`; `n = 0` is the
  single full shoe. Every composition at those depths is enumerated and
  weighted by its exact hypergeometric probability. No sampling error at those
  four depths; no coverage between them. The exact claim is narrowed to the four
  named penetrations.
- **`d ≥ 2`:** unbiased sampling from the multivariate hypergeometric law of
  the stub, `M = 100,000` per cell, 16 cells. This is not a uniform sample of
  the support. The uniform-over-support law is run only as robustness check 3.

## 4. Metrics

| Metric | Definition |
|---|---|
| `E_b, E_p, E_t` | exact conditional EV, profit per unit staked |
| `BEST` | `max(E_b, E_p)` |
| `Q_{d,n}(q)` | weighted `q`-quantile: smallest `x` with `Σ_{BEST≤x} w ≥ q` |
| `π_{d,n}` | `P(BEST > 0)` weighted; `= P(E_b > 0) + P(E_p > 0)` |
| `a_{d,n}` | `P(BEST = 0)` weighted |
| `Q^t, π^t` | the same objects for `E_t` |
| `K_{d,n}` | support maximum of `BEST`, reported with `w(C*)` and, for `d ≥ 2`, as a sample-max lower bound at `M` |
| `p*_q(d)` | smallest `p` with `Q_{d,p}(q) > 0`, `q ∈ {0.5, 0.99}` |
| `R(·)` | full-shoe EV per deck count (validation target) |
| `G(f)` | expected log-growth per hand of a Kelly-fraction bet |
| `H_ruin` | `P(bankroll < 1 unit before T hands)` |

## 5. Power, MDE, and sample size

Throughput budget: 0.80 ms per composition (the pilot measured 0.23–0.34 ms; the
budget is deliberately conservative).

**Proportion `π`.** Wilson 95% half-width at `π = 1.5%`, `M = 100,000` is
`1.96·√(0.015·0.985/1e5) = 0.075` pp. The two-sample MDE at α = 0.05, power 0.8
is `2.80·√(2·0.015·0.985/1e5) = 0.152` pp. **Any `π` difference below 0.15 pp
is below the MDE and is reported as descriptive.** This sentence appears in the
article's method section.

**Quantile `Q(0.99)`.** `SE(Q(q)) = √(q(1−q)/M) / f(ξ_q)`, with `f` measured
per cell from the census or sample, never assumed. At (1 deck, `n = 46`) the
measured local density is `f = 0.353` per unit of edge, giving
`SE(Q(0.99)) = 0.089` pp at `M = 100,000` and a two-sample MDE of
`2.80·√2·SE = 0.35` pp. At 8 decks the distribution is tighter, so `f` is
larger and the MDE smaller; the value is recomputed from each cell's measured
density and printed with the H1 table. H1's decision rule requires the observed
difference to exceed the MDE.

**Tie.** H4's power is the `π^t` proportion and follows the same 0.15 pp MDE at
`π^t ≈ 1%`; H4's quantile claim is descriptive.

**Sample sizes.** One-deck census: 2,446,770 compositions. `d ≥ 2`:
`M = 100,000` per cell × 16 cells = 1,600,000 evaluations. H2 bisection:
4 deck counts × 7 steps × 20,000 = 560,000 evaluations. Betting simulation:
three cheap arms at 1,000,000 hands each; the exact-DP Kelly arm at 100,000
hands (10 blocks × 10,000).

## 6. Randomisation, seeds, and chunking

`numpy.random.SeedSequence(master_seed=20261129)`; one key per chunk,
`spawn_key = (d_index, p_index, chunk_index)`, with
`d_index = [1,2,4,6,8].index(d)` and `p_index = [0.25,0.5,0.75,0.9].index(p)`.
The simulation uses `SeedSequence(20261130)` with one key per
`(strategy, replication_block)`. H2 bisection step seeds are
`(d_index, 99, step)`. The global RNG is never used. `master_seed` is recorded
in the manifest.

The parallel unit is a chunk, not a cell. Each `(d,p)` cell is split into
`ceil(M/5,000) ≥ 20` contiguous chunks in lexicographic order of `C`. The census
is chunked contiguously at 5,000 compositions. Results are accumulated in
lexicographic order, not completion order, so `--workers 1` and `--workers 4`
are byte-identical. A test runs one census cell and one `d = 8` cell at one and
four workers and compares sha256.

## 7. Statistical procedures

- One-deck census: exact. Weighted quantiles via the cumulative-weight rule,
  tested against a brute-force cumulative sum on the 4,915-row `n = 46` fixture.
- `d ≥ 2` proportions: Wilson score interval, 95%.
- `d ≥ 2` quantiles: percentile bootstrap over the `M` compositions, `B = 2,000`,
  seeded from the cell `SeedSequence`; report 2.5/97.5. No normal approximation
  at `q ≥ 0.99`.
- Deck-count comparisons (H1): unpaired two-sample bootstrap of the quantile
  difference, `B = 2,000`. Unpaired is forced: the same draw cannot serve two
  deck counts.
- H2: `p*` with a bootstrap distribution from resampling the cell compositions
  and recomputing `Q(0.99)`; exact and interval-free for one deck, where the
  grid is the resolution.
- Multiplicity: Holm–Bonferroni over `{H1, H2, H4}`, α = 0.05 family-wise.
- Every headline is an effect size with a 95% interval. The support maximum is
  the single exception: a point lower bound with no interval, because a finite
  sample cannot bound a maximum from above; its companion `w(C*)` is exact for
  one deck and estimated from the sample otherwise.
- No bare p-value, and no "significant" claim from an interval covering zero.

## 8. Robustness battery

All four checks are run and reported with numbers, each with an agree/disagree
verdict.

1. **Independent seed split:** rerun every `d ≥ 2` cell with
   `master_seed = 777`. Agree if each proportion differs by less than two Wilson
   half-widths and each `Q(0.99)` by less than 0.01 pp.
2. **Alternative metric:** replace `BEST` with the fixed-side strategies
   (always Banker, always Player). Agree if the sign of `Q(0.99)` is unchanged
   at every cell and the deck ordering is preserved.
3. **Alternative composition law:** recompute the `d ≥ 2` distribution under
   the uniform-over-support law, using self-normalized importance weights on
   hypergeometric draws. Expected to disagree for percentiles by several basis
   points and to agree for the support maximum; both are reported, with the
   statement that the hypergeometric law is the one that answers the question.
4. **Alternative penetration definition:** recompute with `n` rounded down to a
   whole number of hands (mean hand length 5.09). Agree if no crossing depth
   moves by more than one grid step.

## 9. Stopping rule and exclusions

- The campaign has a fixed grid, fixed `M`, fixed seeds, and a single planned
  analysis. There are no interim looks and no optional stopping. A rerun is
  permitted only to fix a crash, never to select a result.
- No composition, cell, or deck count is excluded from the reported tables.
- The all-zero stub is reported in every tie table and excluded from the
  headline (it is a certain tie, not an actionable edge).
- The support maximum is excluded from every hypothesis test and reported as a
  descriptive oracle bound with its weight.
- The one-deck `p = 0.90` cell is not reachable; the achieved 88.46% cell is
  used and labelled. Comparisons at 90% either use the achieved value or exclude
  the one-deck cell, declared per comparison.
- The validation gate is a hard blocker: a failing gate stops the campaign and
  no summaries are written.

## 10. Kill criteria

1. If the gate fails and cannot be fixed in three rounds, ship a validation
   repository: the exact engine, the gate, and the published-figure comparison,
   with the headline replaced by "we reproduce the published baccarat figures
   exactly and publish a reusable exact-EV engine".
2. If `p*_0.99(8)` is not reached at or below 90%, the headline narrows to "the
   weighted 99th percentile of the composition edge stays negative for `d ≥ 2`
   at or below 90% penetration, and turns positive only for one deck beyond the
   50% depth".
3. If the one-deck census misses the budget, fall back to `M = 100,000`
   sampling at the same depths and forfeit the "exact distribution" claim,
   saying so in the title of the results table.

## 11. What would mislead if published without a caveat

1. Reporting the support maximum as if a player could time it; it is attained on
   states of weight `1e-7` to `1e-12`.
2. Reporting `π` without saying it is measured at one bet opportunity per
   composition, and that the composition then changes.
3. Reporting the one-deck result without the 88.46% cap and what it means (the
   last hand of the shoe).
4. Implying the tie result is freely actionable: at 90% penetration in eight
   decks the weighted positive fraction is small, the payoff is 8:1 with a
   ~9.5% tie rate, and the edge is destroyed by an estimation error above
   `e/9`.
5. Quoting `P(BEST ≥ 0)` as the headline: it is inflated by the zero atom.

## 12. Validation gate note

The specification's section 9.3 row labels the eight-deck tie value
`-0.143596287787236` as "6-deck". The basics page prints `-0.144382` for six
decks and `-0.143596` for eight. The gate's five-decimal spot check uses the
six-deck value; the eight-deck value is already covered by the 15-digit rows.
This correction is reported to the controller and does not change any
hypothesis.

## 13. Deviations from the specification

None at freeze time, except the section 12 labelling correction and the
documented smoke-mode reductions (smaller `M`, grid-resolution crossing, and a
reduced robustness rerun), which affect only the smoke artifacts and are
labelled as such. The campaign uses the full design above.
