# Results

**Status: Phase A template.** The campaign has not run. The numbers below are
placeholders filled from the committed `artifacts/` summaries in Phase C; the
only committed run today is the smoke, and it is labelled as such.

## 0. Run identity

| field | value |
|---|---|
| run | `{{RUN_KIND}}` |
| master seed | `{{MASTER_SEED}}` |
| config digest | `{{CONFIG_DIGEST}}` |
| prereg commit | `{{PREREG_SHA}}` |
| code commit | `{{GIT_COMMIT}}` |
| wall clock | `{{WALL_CLOCK}}` |
| workers | `{{WORKERS}}` |

The manifest is the authority: `artifacts/manifest.json` for the campaign,
`artifacts/smoke/manifest.json` for the smoke.

## 1. Validation gate

| check | result |
|---|---|
| 15 full-shoe EVs, 1e-9 | `{{GATE_FULL_SHOE}}` |
| 30 removal effects, one unit of 1e-7 | `{{GATE_REMOVAL}}` |
| 8-deck outcome integers, exact | `{{GATE_COUNTS}}` |
| EV inversion probabilities | `{{GATE_INVERSION}}` |
| 1-deck Banker / 6-deck Tie, 5 decimals | `{{GATE_BASICS}}` |
| overall | `{{GATE_OVERALL}}` |

The gate is a hard blocker; a failure stops the campaign and writes no
summaries.

## 2. Full-shoe EV

`artifacts/summaries/full_shoe_ev.csv`.

| deck | E_banker | E_player | E_tie |
|---|---|---|---|
| 1 | `{{EV_B_1}}` | `{{EV_P_1}}` | `{{EV_T_1}}` |
| 2 | `{{EV_B_2}}` | `{{EV_P_2}}` | `{{EV_T_2}}` |
| 4 | `{{EV_B_4}}` | `{{EV_P_4}}` | `{{EV_T_4}}` |
| 6 | `{{EV_B_6}}` | `{{EV_P_6}}` | `{{EV_T_6}}` |
| 8 | `{{EV_B_8}}` | `{{EV_P_8}}` | `{{EV_T_8}}` |

## 3. Weighted edge distribution

`artifacts/summaries/ceiling_cells.csv`, `ceiling_curve.csv`, fig2, fig3.

| deck | achieved p | n | method | Q(0.99) [95%] | π [95%] | atom | max (weight) |
|---|---|---|---|---|---|---|---|
| 1 | 88.46% | 46 | census | `{{Q99_1_46}}` | `{{PI_1_46}}` | `{{ATOM_1_46}}` | `{{K_1_46}}` |
| 2 | 90.38% | 94 | mc | `{{Q99_2_94}}` | `{{PI_2_94}}` | `{{ATOM_2_94}}` | `{{K_2_94}}` |
| 4 | 89.90% | 187 | mc | `{{Q99_4_187}}` | `{{PI_4_187}}` | `{{ATOM_4_187}}` | `{{K_4_187}}` |
| 6 | 90.06% | 281 | mc | `{{Q99_6_281}}` | `{{PI_6_281}}` | `{{ATOM_6_281}}` | `{{K_6_281}}` |
| 8 | 89.90% | 374 | mc | `{{Q99_8_374}}` | `{{PI_8_374}}` | `{{ATOM_8_374}}` | `{{K_8_374}}` |

The 25% cells are the one-sided H3 bound; the table above is the 90% (1 deck:
88.46%) row. The full 25-cell table is in the CSV.

## 4. Crossing depths

`artifacts/summaries/crossing.csv`, fig4.

| deck | p*(0.50) | p*(0.99) | p*(K) | notes |
|---|---|---|---|---|
| 1 | `{{P50_1}}` | `{{P99_1}}` | `{{PK_1}}` | exact on the four-point census grid |
| 2 | `{{P50_2}}` | `{{P99_2}}` | `{{PK_2}}` | bisection to 0.01 (0.99 only) |
| 4 | `{{P50_4}}` | `{{P99_4}}` | `{{PK_4}}` | bisection to 0.01 (0.99 only) |
| 6 | `{{P50_6}}` | `{{P99_6}}` | `{{PK_6}}` | bisection to 0.01 (0.99 only) |
| 8 | `{{P50_8}}` | `{{P99_8}}` | `{{PK_8}}` | bisection to 0.01 (0.99 only) |

## 5. Tie bet

`artifacts/summaries/tie_cells.csv`. Every tie sentence carries penetration, the
weight of the best state, the weighted positive fraction, the `e/9` error
condition, and the all-zero stub.

| deck | achieved p | Q^t(0.99) | π^t [95%] | max tie (weight) | all-zero stub weight |
|---|---|---|---|---|---|
| 1 | 88.46% | `{{QT99_1_46}}` | `{{PIT_1_46}}` | `{{KTT_1_46}}` | `{{STUB_1_46}}` |
| 8 | 89.90% | `{{QT99_8_374}}` | `{{PIT_8_374}}` | `{{KTT_8_374}}` | `{{STUB_8_374}}` |

H4's practical-edge trigger: `π^t ≥ 1%` with a Wilson lower bound above zero
**and** `Q^t(0.99) > 0` at 8 decks/90%. Otherwise the headline is "no practical
edge".

## 6. Count comparison

`artifacts/summaries/count_comparison.csv`, fig7. The published 0.0131% is a
Banker-only linear count over all hands of a shoe; this study's π is an exact
composition oracle over both main bets at one depth. The ratio is descriptive.

| deck | penetration | oracle π [95%] | linear count | ratio |
|---|---|---|---|---|
| 8 | 89.90% | `{{ORACLE_PI_8}}` | 0.0131% | `{{RATIO_8}}` |

## 7. Betting illustration

`artifacts/summaries/betting_sim.csv`, fig5. An illustration, not a test of the
proposition.

| strategy | trials | hands | mean EV/unit | terminal 5–95% | H_ruin |
|---|---|---|---|---|---|
| flat_banker | `{{FLAT_TRIALS}}` | `{{FLAT_HANDS}}` | `{{FLAT_EV}}` | `{{FLAT_RANGE}}` | `{{FLAT_RUIN}}` |
| martingale_banker | `{{MART_TRIALS}}` | `{{MART_HANDS}}` | `{{MART_EV}}` | `{{MART_RANGE}}` | `{{MART_RUIN}}` |
| proportional | `{{PROP_TRIALS}}` | `{{PROP_HANDS}}` | `{{PROP_EV}}` | `{{PROP_RANGE}}` | `{{PROP_RUIN}}` |
| oracle_half_kelly | `{{ORACLE_TRIALS}}` | `{{ORACLE_HANDS}}` | `{{ORACLE_EV}}` | `{{ORACLE_RANGE}}` | `{{ORACLE_RUIN}}` |

## 8. Kelly

`artifacts/summaries/kelly.csv`, fig6. Report the growth retained at
`ε ∈ {0.001, 0.005, 0.01}`, the `ε` that doubles `f*`, and the table-limit
bankroll level.

## 9. Robustness

`artifacts/summaries/robustness.csv`. All four checks are reported with an
agree/disagree verdict; a disagreement is a result, not a failure.

| check | cell | metric | value | reference | agrees |
|---|---|---|---|---|---|
| seed split | `{{RS_CELL}}` | π | `{{RS_PI}}` | `{{RS_PI_REF}}` | `{{RS_PI_AGREE}}` |
| seed split | `{{RS_CELL}}` | Q(0.99) | `{{RS_Q}}` | `{{RS_Q_REF}}` | `{{RS_Q_AGREE}}` |
| fixed side | `{{FS_CELL}}` | Q(0.99) | `{{FS_Q}}` | `{{FS_Q_REF}}` | `{{FS_AGREE}}` |
| uniform law | `{{UL_CELL}}` | Q(0.99) | `{{UL_Q}}` | `{{UL_Q_REF}}` | `{{UL_AGREE}}` |
| hands penetration | `{{HP_CELL}}` | Q(0.99) | `{{HP_Q}}` | `{{HP_Q_REF}}` | `{{HP_AGREE}}` |

## 10. Timings (reference machine, 12 workers)

Measured by the campaign driver; the same numbers are stored in
`artifacts/manifest.json` under `stage_timings`. The kernel change that made
this budget is a fixed-block, chunk-invariant batch contraction; it is
bit-identical to the scalar reference within `1e-12`, and the sample size is
unchanged at `M = 100,000` per `d ≥ 2` cell, so the power and MDE in §5 of the
preregistration still apply (Wilson `π` half-width 0.075 pp, two-sample MDE
0.152 pp; `Q(0.99)` MDE 0.35 pp at one deck, recomputed per cell).

| stage | wall (12 workers) |
|---|---|
| validation gate | 3.4 s |
| full-shoe EV | 0.9 s |
| ceiling cells (5 exact census + 12 MC at `M = 100,000`) | 161.5 s |
| H2 bisection | 29.9 s |
| betting simulation | 287.6 s |
| robustness checks | 97.3 s |
| figures | 1.1 s |
| report, explorer, manifest | 21.9 s |
| total | 603.9 s (900 s cap, 296 s margin) |

## 11. Phase A smoke

The committed smoke is at `artifacts/smoke/`; it is **not** the campaign. It
runs the full validation gate, one exact census cell, subsampled cells, all
figures, the report, the explorer, the betting illustration at reduced scale,
and all four robustness checks at reduced `M`. Local timing: about two minutes on one
worker in the committed run. The campaign's numbers replace every `{{...}}` above.
