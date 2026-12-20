# G7 pre-registration: strategies that make money when markets fall (written 2026-12-08, before any result)

## Question
Every survivor is long-biased (IBS-both long NQ, BTC 4h trend, London breakout). Is there a short or hedge rule,
on free daily data, that (a) makes money in equity sell-offs, (b) costs little in normal years, and (c) improves a
combined curve with IBS-both long?

## What was already tested (so not repeated)
- Unconditional NQ IBS>0.8 short (STRATEGY_RESEARCH.md: +0.02/-0.07, hurt the ORB15 combo); IBS short side in the
  adaptive study (negative OOS); PREREG_IMPROVE.md "the short side failed".
- Daily Bollinger upper-band fade short and band-ride short on NDX/SPX (N49): negative after 2002.
- Diversified long-short trend (G01 / N53, N65): failed decay rule / t < 2.
- VIX-spike reversion, VIX term-structure timing, SKEW timing (G04): long-equity timing, failed.
- Macro timing (G06): risk-off to cash; drawdown tool only.
Not tested before: shorts restricted to bear regimes, crisis hedges conditional on an equity drawdown, long-volatility
ETF exposure, and any rule judged as a diversifier of IBS-both.

## Data (free, Yahoo daily via yfinance, downloaded into ./data)
^NDX, ^GSPC (H/L/C), VUSTX (Vanguard long Treasury fund, adj close, 1986+), GC=F (gold front month, 2000-08+),
GLD (2004-11+), VIXY (2011-01+), TLT (check only). Gold series = GC=F daily returns until GLD's first full day,
GLD adj-close returns after (splice fixed now).
Known flaw: Yahoo ^GSPC opens are fake before ~2007 so H/L are stretched on those days; this affects SPX IBS in the
design window (same flaw the IBS-both project accepted). ^NDX is used from 2001 for IBS (fake opens before 2000).

## Windows (fixed)
- Design: 1990-01-01 .. 2011-12-31 (S1 from 2001-01-01; S4 from 2000-09-01; S5 has no design data).
- Validation: 2012-01-01 .. latest Yahoo bar (Dec 2026). One shot per candidate, no changes after seeing it.
- No test window. These are daily cash-index / ETF series, not the quant-edge-lab intraday NQ/FX/metals data whose
  test windows are locked; nothing from HistData or the NQ 5m file is read. NQ daily 2020+ was already spent by
  IBS-both; gold/Treasury daily through Nov 2026 was already used by G01 and the smooth-portfolio study.
- Crisis windows (S&P 500 peak to trough, return counted for days in (start, end]):
  design: 2000-02 = 2000-03-24..2002-10-09, 2008 = 2007-10-09..2009-03-09;
  validation: 2018Q4 = 2018-09-20..2018-12-24, 2020 = 2020-02-19..2020-03-23, 2022 = 2022-01-03..2022-10-12.
  "Normal time" = all days outside these windows.

## Timing, costs, accounting
Signals use the close of day t; positions earn the close(t) -> close(t+1) return. Daily returns per 1x notional,
non-compounded (additive) equity. Costs charged on every position change:
- NQ (short NDX): 0.75 index points per round trip (project convention, commission + 1 tick/side), plus a 3x-cost
  sensitivity reported. Shorts earn the negative of the NDX price return (dividends/financing ignored; disclosed).
- ETFs / funds (VUSTX, gold, VIXY): 3 bp per side.
Sharpe = mean/sd x sqrt(252) over all days in window (flat days = 0). t = t-stat of the daily mean. Max DD on the
additive curve.

## Baseline: IBS-both long (unchanged, as registered 2026-11-14)
Long NDX at the close when NDX IBS < 0.20 and SPX IBS < 0.20; exit at the close of the first day NDX IBS > 0.80 or
after 5 trading days; 0.75 pt round trip. Stream from 2001-01-01.

## Candidates (5, fixed; no parameter variants)
| ID | Rule | Mechanism |
|---|---|---|
| S1 | Bear-regime IBS short: short NDX at the close when NDX < its 200-day SMA AND NDX IBS > 0.80 AND SPX IBS > 0.80; cover at the close of the first day NDX IBS < 0.20 or after 5 days. | Mirror of IBS-both inside downtrends: relief rallies / short covering fade when the trend is down; daily reversal is stronger in high-vol regimes. |
| S2 | Bear-regime trend short: short NDX while NDX close < 200-day SMA AND 50-day SMA < 200-day SMA; flat otherwise. | Time-series momentum / drawdowns cluster (crisis alpha). |
| S3 | Drawdown-conditional Treasuries: long VUSTX while the S&P 500 close is > 10% below its 252-day high close; flat otherwise. | Flight to quality and Fed easing in equity crises. |
| S4 | Drawdown-conditional gold: long gold under the same condition as S3. | Crisis / debasement hedge. |
| S5 | Long volatility in bear regime: long VIXY while S&P 500 close < its 200-day SMA; flat otherwise. | Volatility rises when equities trend down; regime filter avoids most contango bleed. Validation-only (VIXY starts 2011). |
Reference only (not candidates): always-long VUSTX, always-long gold, always-short NDX.

## Combined-curve scaling (frozen before validation)
Combined = IBS-both + k x candidate, with k set so the candidate's daily vol equals IBS-both's daily vol over the
design window (S1: 2001-11; S2/S3: 2001-11, same span as IBS; S4: 2001-11; S5: k from calendar 2011, the only
pre-validation VIXY year). k is printed before the validation numbers.

## Pass gates (all net of costs)
- D1 design: net total return > 0 over the design window AND positive in both design crisis windows
  (S1: 2000-02 counted from 2001-01-02).
- V1 validation net total return > 0.
- V2 validation crises: positive in >= 2 of 3 (2018Q4, 2020, 2022) AND their sum > 0.
- V3 normal-time cost in validation: annualised net return outside crisis windows >= -2%/yr (1x notional).
- V4 combined curve in validation: Sharpe(IBS + k x cand) >= Sharpe(IBS alone) AND max DD strictly lower.
PASS = D1 and V1-V4. A candidate failing D1 is FAIL; its validation numbers are shown for information and cannot
rescue it. S5 (no design window) can be at best INCONCLUSIVE.
Overall gap verdict: PASS if any candidate passes (with a note that 5 candidates were tried, so one pass at
~p 0.05 level is weak evidence); FAIL if none; INCONCLUSIVE only if S5 is the only non-failure.
