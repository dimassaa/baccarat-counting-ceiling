# References

Every entry has authors, year, title, venue, a DOI or stable URL, a fetch date,
and a verification status. Only entries the specification marks verified are
listed. Entries 5–7 were re-fetched on 2026-11-30 during Phase A; the others are
verified in the specification with fetch date 2026-11-29. No citation is from
memory.

| # | Reference | DOI / URL | Fetched | Status | Used for |
|---|---|---|---|---|---|
| 1 | Thorp, E. O.; Walden, W. E. (1973). The Fundamental Theorem of Card Counting with applications to Trente-et-Quarante and Baccarat. *International Journal of Game Theory* 2:109–119. | 10.1007/BF01737563 | 2026-11-29 | verified (specification) | The theorem the ceiling is compared against; the gap statement. |
| 2 | Ethier, S. N.; Levin, D. A. (2005). On the fundamental theorem of card counting, with application to the game of trente et quarante. *Advances in Applied Probability* 37:90–107. | 10.1239/aap/1113402401 | 2026-11-29 | verified (specification) | Modern statement of the theorem; trente et quarante, **not** baccarat. |
| 3 | Ethier, S. N. (2010). *The Doctrine of Chances*. Springer. | 10.1007/978-3-540-78783-9 | 2026-11-29 | verified (specification) | Optional sampling used in the proposition. |
| 4 | Kelly, J. L. (1956). A New Interpretation of Information Rate. *Bell System Technical Journal* 35(4):917–926. | 10.1002/j.1538-7305.1956.tb03809.x | 2026-11-29 | verified (specification) | Growth-optimal sizing. |
| 5 | Shackleford, M. *Baccarat* (Basics). Wizard of Odds, updated 2026-11-18. | https://wizardofodds.com/games/baccarat/basics/ | 2026-11-30 | verified (re-fetched) | Rules, 80-cell tableau, 8/6/1-deck counts and returns; the six-deck tie value used by the gate's five-decimal spot check. |
| 6 | Shackleford, M. *Baccarat Odds for 1 to 12 Decks*. Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/one-to-twelve-decks/ | 2026-11-30 | verified (re-fetched) | The 15-digit full-shoe gate values and the outcome-combination table. |
| 7 | Shackleford, M. *Baccarat card counting — Effects of removing a card* (Appendix 2). Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/appendix/2/ | 2026-11-30 | verified (re-fetched) | The 8-deck removal-effect gate and the Banker-only positive frequencies 0.0131% / 0.1062% / 0.5876% at 90/95/98%. |
| 8 | Shackleford, M. *Card Counting in Baccarat*. Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/card-counting/ | 2026-11-29 | verified (specification) | The counting systems whose small gain frames the contribution. |
| 9 | Griffin, P. A. "Can Baccarat Be Beaten?", in *The Theory of Blackjack*, pp. 216–223. | Secondary citation via [7] | n/a | secondary; the book was not fetched and no number depends on it | Related work only. |

## Notes on use

- The 0.0131% Banker-only frequency in [7] is a **different object** from this
  study's `π`: one fixed linear count, Banker only, all hands of a shoe, versus
  the exact ten-dimensional composition and the better of Banker/Player at one
  fixed depth. The ratio is descriptive and is never a refutation.
- The one-to-twelve-decks page [6] prints 15-significant-digit values because
  Excel does; its combination table omits about ten ordered sequences in the
  total (it prints `…350`, while `(416)_6 = …360`). The gate uses the exact
  integers from the basics page's 8-deck tables and the derived product
  `(416)_6`, not the rounded Excel total.
- The removal-effect table in [7] is a rounded count-adjustment table (units of
  `1e-7`); the gate compares against those integers with a one-unit tolerance.
