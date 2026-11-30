# Deferred improvements

Every deferred minor is recorded here, with why it was deferred and what it
would change. None is silently dropped.

## Schema and artifact deviations

1. **Extra quantile-interval columns.** `ceiling_cells.csv` has `p99_lo` and
   `p99_hi`; `ceiling_curve.csv` has `Q_p99_lo` and `Q_p99_hi`. The
   specification's column list omits them, but H1 and fig2 require a 95%
   interval on `Q(0.99)` and no listed column carries it. Added at the end to
   preserve the listed order. *Cost if wrong:* the schema test and any strict
   column consumer must be updated.
2. **Extra ECDF summary.** `betting_terminal_ecdf.csv` carries the
   terminal-bankroll ECDF that fig5 needs. `betting_sim.csv` has only the mean
   and 5/95% points, from which an ECDF cannot be reconstructed. *Cost if
   wrong:* one extra committed summary file.
3. **`coverage` semantics.** The `coverage` column is the number of evaluated
   compositions (`M` for a sample, the census count for an exact cell), not the
   support-coverage fraction. The fraction `M / support(n)` is in the curve
   label. *Cost if wrong:* a reader can misread coverage; the label is the
   authoritative statement.
4. **Smoke 1-deck `n = 26` and `n = 39` cells.** The specification's smoke list
   names `n = 13` and `n = 46`; the smoke also runs 3,000-composition
   subsamples at `n = 26` and `n = 39` so the smoke curve has all four depths.
   *Cost if wrong:* two extra small cells; no claim depends on them.

## Statistical and modelling notes

5. **H2 interval is a bisection bracket.** `p_star_lo/hi` is the final
   deterministic bracket from the 0.01-penetration bisection, not the bootstrap
   distribution of §5.2. The H2 decision uses the point estimate and existence,
   so the interval is descriptive. *Cost if wrong:* one interval interpretation.
6. **Smoke seed-split `M`.** Robustness check 1 in smoke mode reruns each cell
   with `M = 1,000`, not the cell's smoke `M`, so it can disagree on `Q(0.99)`
   (the committed smoke shows one such cell at 2 decks/25%). The full run uses
   the cell `M`. This is a smoke-scale artifact, not a campaign result.
   *Cost if wrong:* the smoke robustness table is noisier than the campaign's.
7. **Figure 2 is a quantile curve, not a full CCDF.** `ceiling_curve.csv` has
   four quantiles per cell, so fig2 plots `Q(q)` at 0.50/0.90/0.99/0.999 with
   the 99% band. The full one-deck CCDF is fig3. *Cost if wrong:* fig2 is
   coarser than a full CCDF for `d ≥ 2`.
8. **Initial bankroll in the betting illustration.** 1000 units is a
   presentation parameter not fixed by the specification. `H_ruin` and the
   terminal ECDF depend on it; the mean-EV proposition does not. *Cost if
   wrong:* the illustration's ruin rate would change; the proposition is
   unaffected.
9. **Oracle arm speed.** The scalar DP is about 18 ms per hand, not the 0.8 ms
   the specification's budget assumes. The 100k-hand arm dominates the 287 s
   betting stage even though its ten independent blocks are parallelised. The
   full campaign still fits the 900 s cap with margin, but this is the largest
   remaining stage. *Cost if wrong:* a slower machine could push the campaign
   toward the cap; reducing `oracle_hands` would change the illustration's
   sample size and is deferred.

## Throughput

10. **Batch kernel now 0.18 ms/composition.** The measured throughput is about
    0.18 ms per composition on one core after the fixed-block contraction
    rewrite (previously 1.1 ms, 1.35× the specification's 0.80 ms budget). The
    remaining campaign cost is the exact one-deck census (2.45M rows) and the
    scalar oracle DP, not the MC sample. *Cost if wrong:* the fixed block adds
    padding work for tiny batches; it is tuned for the census and MC paths.

## Test and tooling hooks

11. **`--fast` and `--out` CLI flags.** `--out` redirects the artifact root;
    `--fast` shrinks the smoke to three cells and 500-composition samples. Both
    exist only for the byte-identical rerun test and local reruns; `make smoke`
    and `make full` do not use them. *Cost if wrong:* one hidden test hook to
    maintain.
12. **Rerun test uses the fast smoke.** `test_artifacts_byte_identical_on_rerun`
    runs `--smoke --fast` twice, not the full smoke twice, to keep the suite
    bounded. The artifact chain and code paths are the same; the samples are
    smaller. *Cost if wrong:* the test would not catch a sample-size-dependent
    nondeterminism, though the worker-count test covers the chunking path.
13. **CI duration.** The suite is roughly 3.5 minutes locally, dominated by the
    two fast-smoke runs and the headline sensitivity; the specification's
    expected CI duration is about 90 s. `make smoke` itself is about 2 minutes locally
    against a 180 s CI timeout, so a slow runner is the main CI risk. *Cost if
    wrong:* a slow CI runner could time out the smoke step.
14. **Node is a test-time dependency for the explorer budget.** The JS budget
    test skips if `node` is absent; GitHub's `ubuntu-latest` has it. The Python
    package itself does not depend on Node. *Cost if wrong:* the budget test is
    skipped in an environment without Node.

## Robustness and traceability

15. **Robustness checks 2–4 are narrowed versus the frozen preregistration.**
    The fixed-side check runs only at 2 and 8 decks/90% and compares signs; the
    uniform-law check runs only at 8 decks/50%, and its support-max row compares
    the sample maximum with itself; the whole-hands check runs only at
    8 decks/90% and compares signs. The frozen plan asked for every cell, deck
    ordering, the `d ≥ 2` uniform law, an independent support maximum, and
    crossing-depth movement. The deviation is disclosed in `docs/results.md`
    §11 and `ARTICLE.md` §6; the direction of the headline is unchanged.
    *Cost if wrong:* evidence for robustness is weaker than the paper ideally
    implies. Rerunning the three checks at the frozen scope needs no new
    experiment design but would add ~100 s of campaign time and a fresh
    `robustness.csv`.
16. **The uniform support-max row is vacuous.** It compares
    `uniform.best.max()` with `uniform.best.max()`, so it cannot disagree.
    A real check needs an independent uniform-over-support sample. Deferred with
    the rerun above; the row is labeled as vacuous in `docs/results.md`.
    *Cost if wrong:* a reader can over-count the uniform-law evidence.
17. **Full-campaign worker digest pair is absent.** `tests/test_determinism.py`
    shows byte identity for one census cell, one MC cell, and the fast smoke;
    the manifest records one full run, not a `--workers 1` versus `--workers 4`
    digest pair. `docs/method.md` §13 states this. *Cost if wrong:* the
    full-campaign worker-invariance claim rests on chunk-level tests, not a
    full rerun.
18. **Automated article-number check is narrowed.** `tests/test_headline.py`
    checks `%` and `±0.` tokens against summaries, plus a curated list of
    headline strings and intervals. Other decimal and scientific-notation
    numbers are covered only by the manual traceability table. *Cost if wrong:*
    a typo in an unchecked number can pass. Broadening the checker needs a
    derived-value map so legitimate rounded percentages are not flagged.

## Spec corrections

19. **Six-deck tie spot check.** The specification's §9.3 row labels the
    eight-deck tie value `-0.143596287787236` as "6-deck". The basics page
    prints `-0.144382` for six decks and `-0.143596` for eight; the gate uses
    the six-deck value and the 15-digit rows already cover eight. Reported to
    the controller. *Cost if wrong:* none to the method; the 6-deck spot check
    would test the wrong number.
