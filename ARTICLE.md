# The composition edge in punto banco: a weighted ceiling, not a maximum

**Status: Phase A skeleton.** The abstract, every number, and every figure
reference are filled from the committed campaign artifacts in Phase C. No number
below is a result.

## Abstract

{{ABSTRACT}}

## 1. Introduction

Punto banco is dealt from a shoe whose composition changes every hand. The
question is not whether a linear count moves the house edge — it barely does —
but what the exact composition is worth at a given depth, and how much of that
value a player actually meets. This study computes the reachability-weighted
distribution of the better main bet, its 99th percentile, and the crossing depth
at which that percentile becomes positive, for one to eight decks. It separates
the weighted object from the support maximum, which is attained on states a
player meets once in many shoes. {{INTRO_CONTRIBUTION}}

## 2. Related work

Thorp and Walden (1973) prove the fundamental theorem of card counting; Ethier
and Levin (2005) sharpen it for trente et quarante. Shackleford's tables give the
exact one-card removal effects and the frequency with which a perfect *linear*
count passes break-even in an eight-deck shoe. Griffin's chapter agrees that
baccarat is not countable for practical purposes. The missing object is the
weighted distribution of the exact composition edge and its decay in deck count.
{{RELATED_WORK}}

## 3. Rules and model

The standard tableau and 5% commission, ties push on Banker and Player, the Tie
pays 8:1. A composition is ten value counts; suits are irrelevant. The engine is
exact, non-Monte-Carlo, and is called at the moment of betting before the hand
is dealt. The hand's cards are integrated out, never subtracted first.
{{RULES_DETAIL}}

## 4. Method

The grid is `d ∈ {1,2,4,6,8}` and nominal penetration `{0, 0.25, 0.5, 0.75, 0.9}`,
with `n = min(round(p·52d), 52d−6)`. One deck is an exhaustive census at four
depths; `d ≥ 2` is unbiased hypergeometric sampling at `M = 100,000` per cell.
The primary metric is the weighted `Q(0.99)` with a 95% interval; `π` is the
weighted positive fraction with a Wilson interval; the atom at zero is reported
alongside. The MDE is computed from the measured density and from the binomial
variance; a difference below the MDE is descriptive. The preregistration was
committed before the campaign. {{METHOD_DETAIL}}

## 5. Results

The validation gate reproduces the published full-shoe values and the exact
eight-deck outcome integers. The weighted distribution, its 99th percentile, the
atom, and the positive fraction are reported for every cell. The crossing depth
is exact on the one-deck census grid and bisected for `d ≥ 2`. The support
maximum is reported with its state probability and, for `d ≥ 2`, as a sample-max
lower bound. Negative results — the 25% null and the cells where the weighted
99th percentile stays negative — are reported in full. {{RESULTS}}

## 6. Robustness

Four checks: an independent seed split, the fixed-side strategies, the
uniform-over-support law, and a whole-hands penetration definition. Each is
reported with its numbers and an agree/disagree verdict. {{ROBUSTNESS}}

## 7. Threats to validity

The hypergeometric law is the law a real shoe follows; the uniform-over-support
law would over-weight states a player never meets. The sample maximum is a lower
bound, not a ceiling. The one-deck claim stops at 88.46% penetration (the last
hand). The oracle assumes error-free counts and optimal selection. The missing
burn and cut cards only relabel penetration. The atom at zero makes the strict
`>` convention material. The comparison with the published linear-count
frequency is an object mismatch, not a refutation. {{THREATS}}

## 8. Reproducibility

`make setup`, `make test`, `make smoke`, and `make full`; `make verify`
recomputes the headline from committed summaries without the plotting path. The
manifest records the config digest, seeds, versions, commands, timings, and
artifact hashes. One census cell and one eight-deck cell are byte-identical at
one and four workers. {{REPRODUCIBILITY}}

## 9. Conclusion

What is established: the weighted distribution of the exact composition edge,
its decay in deck count, the crossing depths, and the tie's weighted tail with
its named degenerate stub. What is not: that a human captures the edge, anything
about side bets, continuous shufflers, or the Red-8 variant. {{CONCLUSION}}

## References

See `docs/references.md`; every entry has authors, year, title, venue, DOI or
stable URL, fetch date, and verification status.
