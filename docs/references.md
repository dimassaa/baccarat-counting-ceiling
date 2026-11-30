# References

Every entry below is cited in `ARTICLE.md` and was fetched and checked. The
numbering matches the article. No citation is from memory, and no unverified
source is listed.

| # | Reference | DOI / URL | Fetched | Status | Used for |
|---|---|---|---|---|---|
| 1 | Thorp, E. O.; Walden, W. E. (1973). The Fundamental Theorem of Card Counting with applications to Trente-et-Quarante and Baccarat. *International Journal of Game Theory* 2:109–119. | https://doi.org/10.1007/BF01737563 | 2026-11-29 | verified | The theorem the ceiling is compared against; the gap statement. |
| 2 | Ethier, S. N.; Levin, D. A. (2005). On the fundamental theorem of card counting, with application to the game of trente et quarante. *Advances in Applied Probability* 37:90–107. | https://doi.org/10.1239/aap/1113402401 | 2026-11-29 | verified | Modern statement of the theorem; trente et quarante, **not** baccarat. |
| 3 | Kelly, J. L. (1956). A New Interpretation of Information Rate. *Bell System Technical Journal* 35(4):917–926. | https://doi.org/10.1002/j.1538-7305.1956.tb03809.x | 2026-11-29 | verified | Growth-optimal sizing and the estimation-error analysis. |
| 4 | Shackleford, M. *Baccarat* (Basics). Wizard of Odds, updated 2026-11-18. | https://wizardofodds.com/games/baccarat/basics/ | 2026-11-29, re-fetched 2026-11-30 | verified | Rules, the 80-cell tableau, 8/6/1-deck counts, and the six-deck tie value used by the gate's five-decimal spot check. |
| 5 | Shackleford, M. *Baccarat Odds for 1 to 12 Decks*. Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/one-to-twelve-decks/ | 2026-11-29, re-fetched 2026-11-30 | verified | The 15-digit full-shoe gate values. |
| 6 | Shackleford, M. *Baccarat card counting — Effects of removing a card* (Appendix 2). Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/appendix/2/ | 2026-11-29, re-fetched 2026-11-30 | verified | The 8-deck removal-effect gate and the Banker-only positive frequency 0.0131% at 90%. |
| 7 | Shackleford, M. *Card Counting in Baccarat*. Updated 2026-08-03. | https://wizardofodds.com/games/baccarat/card-counting/ | 2026-11-29 | verified | The counting systems whose small gain frames the contribution. |

## Notes on use

- The 0.0131% Banker-only frequency in [6] is a **different object** from this
  study's `π`: one fixed linear count, Banker only, all hands of a shoe, versus
  the exact ten-value composition and the better of Banker/Player at one fixed
  depth. The ratio is descriptive and is never a refutation.
- The one-to-twelve-decks page [5] prints 15-significant-digit values because
  Excel does; its combination table omits about ten ordered sequences in the
  total (it prints `…350`, while `(416)_6 = …360`). The gate uses the exact
  integers from the basics page's 8-deck tables and the derived product
  `(416)_6`, not the rounded Excel total.
- The removal-effect table in [6] is a rounded count-adjustment table (units of
  `1e-7`); the gate compares against those integers with a one-unit tolerance.
- The specification's section 9.3 row labels the eight-deck tie value
  `-0.143596287787236` as "6-deck". The basics page [4] prints `-0.144382` for six
  decks and `-0.143596` for eight. The gate's five-decimal spot check uses
  `-0.144382`; the eight-deck value is covered by the 15-digit rows. This
  correction was accepted as an erratum and does not change any hypothesis.
