# PREREG: index rebalancing effects (gap 5), written 2026-12-08 before any return was computed

## Data (free only)
- Events: Wikipedia "Historical components of the S&P 500" (columns Effective Date / Added / Removed / Reason) and
  "Historical components of the Nasdaq-100" (Date / Added / Removed / Reason). Raw HTML saved in `data/raw/`.
  Coverage seen before writing this: S&P rows 2007+ (sparse before 2007, so pre-2007 rows are dropped), NDX rows 2007+.
  No announcement dates are in either table.
- Prices: yfinance daily OHLCV, `auto_adjust=True` (split and dividend adjusted). Benchmarks: SPY (S&P events), QQQ (NDX events).

## Event-date alignment (the listed date is sometimes the first day in the index, sometimes the last trading day before it)
- D = listed date. Candidates: last trading day before D, and D itself if it is a trading day.
- E (the day index funds trade at the close) = the candidate with the higher volume.
- Identity / data check: keep the event only if vol(E) >= 1.5 x median volume of days E-60..E-6, the ticker has
  >= 60 trading days of history before E, and the full holding window has prices. Otherwise it is dropped and counted.
  (Purpose: catch reused tickers, renames and wrong dates. Reported, not tuned.)

## Event selection
- S&P additions: every added ticker (spin-offs / IPO adds fall out through the 60-day history rule).
- S&P deletions: only rows whose Reason contains "market capitalization" (discretionary drops that keep trading).
  Acquisition / merger / bankruptcy deletions are excluded (cash-out, no forced-selling trade to make).
- NDX December reconstitution: rows whose Reason contains "Annual index reconstitution" (2007+). Adds and drops.

## Tests (direction fixed in advance from the literature; returns are stock minus benchmark, beta 1)
| ID | Event set | Trade |
|---|---|---|
| T1 | S&P adds | long close E-1 -> close E (effective-day closing squeeze) |
| T2 | S&P adds | short close E -> close E+5 (post-inclusion reversal) |
| T3 | S&P market-cap drops | long close E -> close E+5 (post-deletion rebound) |
| T4 | NDX December recon adds | long open E-4 -> close E (Monday after the 2nd-Friday announcement to the 3rd-Friday close) |
| T5 | NDX December recon drops | long close E -> close E+5 (post-deletion rebound) |

## Costs (round trip, deducted from every event)
- Stock leg: 10 bp per side for S&P adds and NDX names, 20 bp per side for S&P drops (smaller, stressed names).
- Hedge leg (SPY/QQQ): 2 bp per side. Short borrow (T2): 2 bp flat.
- So: T1/T4/T5 24 bp, T2 26 bp, T3 44 bp.

## Statistics
- Events on the same E are averaged into one equal-weight portfolio return; t-stat over event dates
  (mean / (sd / sqrt(n_dates))). Event-level t is reported too, but the gate uses date-clustered t.

## Periods
- Design: E in 2007-01-01 .. 2016-12-31. Validation: E in 2017-01-01 .. last E whose window ends by the last price date.
- Nothing is tuned. The design period only confirms the sign and sets the effect size the validation must reach.

## Gates (per test)
- FAIL at design if design net mean <= 0.
- PASS needs: validation net mean > 0, validation date-clustered net t >= 2, and validation net mean >= 0.5 x design net mean.
- Multiple testing: 5 tests. Also report whether a passing test clears t >= 2.6 (~Bonferroni 5 tests, 5% two-sided).
- UNDERPOWERED flag: if 2 x validation SE > design net mean (even a full replication of the design effect could not reach t = 2).
- Overall verdict: PASS if any test passes; INCONCLUSIVE-underpowered if no test passes and the tests that kept the
  design sign are all flagged underpowered; otherwise FAIL.

## Survivorship / data-quality handling
- Tickers yfinance cannot find (delisted, acquired, renamed) are counted as missing per test and period, not imputed.
  Bias direction is discussed in RESULTS (missing drops are likely the worst later performers).
- If a stock stops trading inside the window, the event is dropped (counted). No manual ticker remapping.

## Non-gated, descriptive only
- Average excess-return path E-10 .. E+10 for S&P adds and drops, per period (to show where any run-up sits).
