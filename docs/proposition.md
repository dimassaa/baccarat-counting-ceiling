# Proposition: a betting system cannot move expected value

This is a proposition with a proof, not a simulation result. The simulation in
`fig5_betting.png` is an illustration of the distributional consequences —
variance, ruin, terminal-bankroll quantiles — and is labelled as such.

## Setting

A shoe of `d` decks is shuffled. `C_t` is the composition at the start of hand
`t`, so `C_0` is the full shoe and `C_{t+1} = C_t - H_t`, where `H_t` is the
four to six cards of hand `t`. Let `(Ω, F, P)` carry the shuffle,
`F_t = σ(C_0, …, C_t, H_0, …, H_{t-1})`, and `Y_t` the payoff of one unit on a
fixed bet at hand `t`; `|Y_t| ≤ 8`.

## Assumptions

- **(A1) Predictability.** `b_t` is `F_t`-measurable, `b_t ≥ 0`, and
  `E[Σ b_t] < ∞`. The stake may depend on everything seen so far, including the
  bankroll and the past outcomes.
- **(A2) Exact payoffs.** `E[Y_t | F_t] = m(C_t)` from the exact DP. The tableau
  is deterministic, so no agent makes a choice inside the hand.
- **(A3) Bounded horizon.** `T` is a stopping time with `E[T] < ∞`, independent
  of the outcomes (a cut card or exhaustion), or bounded.

## Proposition

Under (A1)–(A3),

```
E[Σ_{t≤T} b_t Y_t] = E[Σ_{t≤T} b_t m(C_t)].
```

If some `c > 0` has `m(C_t) ≤ -c` on every reachable `C_t`, then for any stake
sequence with `E[Σ b_t] > 0`,

```
E[Σ_{t≤T} b_t Y_t] ≤ -c · E[Σ_{t≤T} b_t] < 0.
```

## Proof

Truncate at `T ∧ n`. The event `{T ≥ t}` is `F_t`-measurable, so
`b_t · 1{T ≥ t}` is `F_t`-measurable. The tower property gives, term by term,

```
E[Σ_{t≤T∧n} b_t Y_t] = Σ_{t≤n} E[ b_t · 1{T ≥ t} · m(C_t) ].
```

Absolute summability holds because `|Y_t| ≤ 8`. Dominated convergence with
`|b_t Y_t| ≤ 8 b_t` and `E[Σ b_t] < ∞` gives the first claim. Substituting
`m(C_t) ≤ -c` gives the second. ∎

## What it does not say

The mean is invariant; the distribution is not. Variance, skew, ruin
probability, and terminal-bankroll quantiles all change — that is what the
illustration shows. The proposition also does not cover:

1. A stake that is not `F_t`-measurable, such as "quit when ahead". There `T`
   depends on the bankroll and hence on the outcomes, violating (A3). This is
   exactly the case where a system converts a negative-mean process into a
   high-probability-small-win / low-probability-catastrophe without changing the
   mean.
2. Infinite-variance games. This one is not: `|Y| ≤ 8`.

## The four arms

| arm | stake rule | information set | hands |
|---|---|---|---|
| `flat_banker` | 1 unit on Banker, every hand | none | 1,000,000 |
| `martingale_banker` | Banker; stake doubles after a loss, resets to 1 after a win **or a push**, capped at the 100-unit table maximum; a capped bet is placed at the cap and the progression continues from there | none | 1,000,000 |
| `proportional` | `stake = clamp(0.01·B, 1, 100)` units, floored to 0.01 | bankroll | 1,000,000 |
| `oracle_half_kelly` | if `BEST(C) > 0`, bet the better side at `0.5·f*(P̂)` of bankroll, else no bet; `clamp(·, 1, 100)` | exact composition via the DP | 100,000 (10 blocks × 10,000) |

All four simulate real card draws from the shoe (exact hypergeometric). The
initial bankroll is 1000 units for every arm; it is a presentation parameter,
not a result. Ruin means bankroll `< 1`; the session ends and `H_ruin` counts it.
The martingale's per-unit realized payoff has much higher variance than the flat
arm's, which is why the test checks `profit − m·staked` rather than a ratio.

## Estimation error

For a win probability `P`, net win `b`, and loss probability `L`, the
push-corrected fraction is `f* = (P b − L)/(b(P+L))`. With `P̂ = P + ε` and
`L̂ = L − ε`, the fraction moves by `Δ = ε(b+1)/(b(P+L))`, so

```
G(f*(P̂)) ≈ G(f*) − ½ |G''(f*)| Δ².
```

The loss is second order in `ε`. The error that doubles the fraction,
`f*(P̂) = 2 f*`, is `ε = (P b − L)/(b+1)`. For the Tie bet, `E_t = 9 P_T − 1`
and `b = 8`, so that error is exactly `e/9`: an edge `e` needs
`|P̂_T − P_T| < e/9`. This is the quantitative form of the tie-bet warning.

Table limits: with a 100:1 maximum-to-minimum ratio and `f* ≈ 0.02`, the cap
binds after roughly five doublings. The specific bankroll level is computed from
the actual `f*`, not asserted.
