# Gap 5: index rebalancing effects. Results (2026-12-08)

**Verdict: no tradeable edge.** The pre-registered label is INCONCLUSIVE-underpowered, but in practice this is a FAIL.
- None of the 5 pre-registered tests passed.
- The three best-powered tests (T1, T2, T5) already had the wrong sign in the design period.
- The two that kept the design sign (T3, T4) fell to about zero or below in validation.
- The INCONCLUSIVE label comes from a mechanical rule in PREREG.md: the tests that kept their design sign (T3, T4)
  were too small to confirm their design effect even if it were real. No point estimate in validation comes close to the gate.
- Recommendation: close the family on free data.

PREREG.md was written (19:58) before any return was computed (analyze.py first ran at 20:02). Nothing was tuned.

## What was tested
- Events come from Wikipedia "Historical components of the S&P 500" and "... of the Nasdaq-100" (2007 to Nov 2026).
  Prices come from yfinance (adjusted daily OHLCV).
  Returns are excess over SPY (S&P events) or QQQ (NDX events), with beta set to 1.
- E is the effective trading day: of the day before the listed date and the listed date itself, the one with higher
  volume. The alignment works:
  - median volume on E is 23x normal for S&P adds and about 5x for NDX recon names;
  - spot checks match (TSLA E = 2020-12-18, +636 bp that day).
- Design period: 2007-2016. Validation: 2017 to Nov 2026.
- t-stats are clustered by event date (names sharing the same E are averaged into one portfolio).
- Round-trip costs: 24 bp (stock 10 bp per side plus hedge 2 bp per side), 26 bp for the short test, 44 bp for S&P drops.

## Results (net of costs, bp per event-date portfolio)
| Test | Trade | Design N ev / dates | Design net | Valid. N ev / dates | Valid. net | Valid. t | Gate |
|---|---|---|---|---|---|---|---|
| T1 | S&P adds, long close E-1 -> close E | 94 / 81 | -48 (t -2.1) | 152 / 105 | -22 | -0.8 | FAIL (design sign) |
| T2 | S&P adds, short close E -> E+5 | 94 / 81 | -12 | 150 / 103 | +12 | 0.2 | FAIL (design sign) |
| T3 | S&P market-cap drops, long close E -> E+5 | 13 / 10 | +55 | 75 / 40 | -54 | -0.5 | FAIL (underpowered) |
| T4 | NDX December recon adds, long open E-4 -> close E | 38 / 10 | +20 | 44 / 9 | +1 | 0.0 | FAIL (underpowered) |
| T5 | NDX December recon drops, long close E -> E+5 | 31 / 10 | -51 | 41 / 10 | -23 | -0.4 | FAIL (design sign) |

Gross figures are in `results/summary.csv`. The best gross validation number is T2 at +38 bp (t ~0.8).
The smallest effect validation could detect (2 x SE) was 57 to 217 bp, depending on the test.

## Where the price effect actually sits (descriptive, `results/paths.csv`)
Average excess return of S&P adds, measured from close E-10:
| | E-4 | E-1 | E | E+5 | E+10 |
|---|---|---|---|---|---|
| Design | +91 | +201 | +181 | +161 | +127 |
| Validation | +203 | +367 | +360 | +334 | +352 |

- The inclusion premium still exists. It is larger after 2017.
- But it arrives before the effective day, mostly at the announcement jump.
  Funds trading at the close of E add nothing. After E, the reversal is small and noisy.
- With no announcement dates in the free data, the jump cannot be captured.

**Post-hoc check (NOT gated, chosen after seeing the path):** S&P quarterly-rebalance adds, long open E-4 -> close E-1.
- Design: -80 bp (t -0.9).
- Validation: +106 bp (t 1.1, 30 dates).
- The sign flips between periods and is not significant. This does not pass, and it is not a rescue.

## Data quality and survivorship
- **Coverage:** usable events as a share of listed events:
  - S&P adds: 55% in design, 76% in validation.
  - S&P drops: 28% in design, 79% in validation.
  - NDX recon: 59-88%.
- **Why events were lost:**
  - 240 of 718 tickers are not on yfinance (delisted, acquired or renamed). They were counted and not imputed.
  - Other events were lost to short price history (spin-offs and IPOs) or no volume spike (reused tickers).
  - Counts are in `results/coverage.csv`.
- **Survivorship bias** hits drops hardest. The missing ones include 2008 casualties such as ABK and CFC, which likely
  kept falling. So the design-period rebound numbers for T3 and T5 are biased upward. They failed anyway, so the
  correction would only make them worse.
- **Wikipedia is incomplete before about 2015:** 11-19 rows a year against 25-40 real changes. This is probably
  unrelated to returns, but it leaves the design period small. T3 has only 10 design dates; T4 and T5 have only 9-10
  Decembers per period.
- yfinance adjusted opens are used for T4 and the post-hoc check. Daily bars only, so there is no closing-auction
  detail.
- Capacity is not the constraint: S&P adds are liquid. The problem is that there is no net edge left after the announcement.

## Combining with IBS / BTC
Nothing to combine: no rule passed. An event sleeve would have been uncorrelated with IBS/BTC, but it would add
cost and no return.

## Files
- `PREREG.md`
- `code/` (fetch_wiki, parse_events, fetch_prices, analyze, diagnostics, exploratory_posthoc)
- `data/` (raw HTML, events.csv, prices.pkl, missing_tickers.csv)
- `results/` (summary, verdicts, coverage, events_scored, paths, exploratory_posthoc)

To re-run: `python -P code/<script>.py <this folder>`.
