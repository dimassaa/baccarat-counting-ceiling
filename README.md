# baccarat-counting-ceiling

What edge can exact knowledge of the remaining shoe composition give in punto
banco, as a function of deck count `d ∈ {1,2,4,6,8}` and penetration, and how
much of that edge is actually reachable? The primary object is the
**reachability-weighted distribution** of the exact composition edge and its
99th percentile; the raw support maximum is reported only as an oracle bound
with the probability of the state that attains it.

**Status: Phase A.** This repository contains the exact engine, the validation
gate, the full pipeline, and a committed smoke run. The campaign results are
filled from the committed artifacts in Phase C.

## Headline

{{HEADLINE}}

The weighted 99th percentile of the better main bet, its 95% interval, the
weighted positive fraction, and the crossing depths are `{{Q99_TABLE}}`. The
one-deck distribution is exact at four depths; the eight-deck maximum is a
sample-max lower bound. The tie result is an oracle composition edge, not an
actionable strategy: `{{TIE_HEADLINE}}`.

## What is here

- `src/baccarat_ceiling/ev.py` — exact scalar and vectorised expected-value
  engine over the standard tableau.
- `src/baccarat_ceiling/census.py` — exhaustive one-deck enumeration and exact
  hypergeometric weights.
- `src/baccarat_ceiling/sampling.py` — unbiased hypergeometric sampling for
  `d ≥ 2`.
- `src/baccarat_ceiling/validation.py` — the hard gate against published EVs,
  exact outcome integers, and removal effects.
- `src/baccarat_ceiling/ceiling.py`, `stats.py`, `analysis.py` — cells, the
  weighted curve, crossings, intervals, and the campaign driver.
- `src/baccarat_ceiling/betting.py`, `kelly.py` — the four illustration arms and
  the growth-optimal sizing analysis.
- `reports/index.html` — static report; `reports/explorer.html` — single-file
  shoe-state explorer with an exact in-browser DP and a static fallback.

## Reproduce

```sh
make setup      # uv venv --python 3.12; install numpy + dev deps
make test       # pytest
make smoke      # <= 3 min on one core; writes artifacts/smoke/
make full       # the campaign; not run by CI
make verify     # recompute the headline from committed summaries
make report     # regenerate figures and HTML from committed summaries
make explorer   # rebuild the explorer and check its size/time budget
```

No network is used at runtime. The HTML pages are self-contained and work from
`file://`. Python 3.12 via `uv`; runtime dependency is `numpy` only; `pytest`
and `matplotlib` are dev dependencies.

## Artifact map

| path | content |
|---|---|
| `artifacts/manifest.json` | config digest, seeds, versions, commands, timings, artifact hashes |
| `artifacts/summaries/*.csv|json` | validation gate, full-shoe EV, ceiling cells and curve, tie cells, crossings, quantiles, extremes, betting, Kelly, count comparison, robustness |
| `artifacts/figures/*.png` | seven 300 dpi figures |
| `reports/index.html` | static report |
| `reports/explorer.html` | interactive shoe-state explorer (static fallback: `fig3_edge_distribution.png`) |

The committed `artifacts/smoke/` is the Phase A proof that the chain runs. The
campaign writes `artifacts/` with the full design and is labelled separately.

## Validation

The gate is a hard blocker. It reproduces 15 published full-shoe EVs at `1e-9`,
the 30 exact 8-deck removal effects at one unit of `1e-7`, the exact 8-deck
outcome integers, and the EV-inversion probability identity. A failure exits
non-zero and writes no summaries. The one-deck census reproduces the measured
weighted distribution; the headline test rebuilds it in-process and proves that
changing the commission or one tableau cell changes the answer.

## Limitations

{{LIMITATIONS}}

- The one-deck exact claim covers four named depths, not every penetration.
- For `d ≥ 2`, the maximum is a sample-max **lower bound**, never the ceiling.
- The oracle assumes error-free exact composition knowledge and optimal
  selection; execution error, table limits, and the opportunity cost of tracking
  are outside the model.
- The weighted positive fraction is measured at one bet opportunity per
  composition; the composition then changes.
- The tie's positive tail is a last-hand phenomenon; an edge `e` needs
  `|P̂_T − P_T| < e/9`.

## License

MIT, copyright DimAss, 2026. See `LICENSE`.
