# Backtest standards

Every rule below exists because breaking it produced a fake edge in an earlier session. The
point is not ceremony: the user makes real sizing decisions from these numbers, and an
inflated backtest costs them money.

## Checklist

1. **Use only information available at decision time.**
   - If a rule decides 10 minutes before the close, use the high, low and last price at that
     moment, not the final bar.
   - The IBS backtest that used the 16:00 bar to buy at 16:00 overstated profit by 25% and
     hid 3 losing years.
2. **Write the rules down before you run them.** Fix the settings first and don't tune them
   on the test period.
3. **Split the time.**
   - Pick settings on an early period and check them on a later one (e.g. 2020–23 →
     2024–26, 2001–14 → 2015–26).
   - Where data exists, add a third period no one has looked at (preset E failed on
     2014–19; the BTC 60-min breakout passed on 2017–19).
4. **Benchmark against luck.**
   - For a single rule, run random entries on the same days and side, with the same
     filters, stop and holding time.
   - For level-based ideas, use a mirror level at the same distance on the other side.
   - For a big search, run the same search on scrambled outcomes, lock the final period
     away, and compare the best result with the luck distribution.
   - If random entries do as well, the entry trigger adds nothing (ICT Silver Bullet;
     SFP/VOL, where random entries made +0.24R vs +0.29R).
5. **Count how many variants you tried.** With thousands of variants, t ≈ 4 happens by
   chance. In the hour-of-day test, t = 4.2 in 2023–24 turned into a loss in 2025–26. Say
   the number tried in the report.
6. **Check robustness.** Report how many nearby settings are profitable. One good cell
   surrounded by losers is luck.
7. **Use conservative fills.**
   - If the stop and target are both inside one bar, count the stop first.
   - Bars that break both triggers count as losses, not skips.
   - Don't assign ambiguous bars to one side.
8. **Count trades correctly.** A trade runs from entry to exit; holding nights are not
   extra trades (IBS is about 26 a year, not 34).
9. **Use realistic costs for the market** (table below), including financing and FX on
   overnight CFD and ISA positions.
10. **Check TradingView scripts' units.** Earlier scripts had trails in price instead of
    ticks, 150-tick slippage, no commission, and fractional sizes that rounded to 0
    contracts on futures. Read the trade list, not just the summary.
11. **Rebuilt strategies are approximations.** The Phemex bot's code is not in any repo, and
    the rebuild of SFP+VOL makes 108 trades a year vs 75 in the TradingView export. Say so,
    and trust execution effects more than absolute P&L.

## Cost model by market

| Market | Costs to assume |
|---|---|
| MNQ (CME micro) | 2 ticks slippage a side + $1.24 a round trip ($2 a point). HistData studies used 1.5 points a round trip |
| MES / MGC | Same tick logic; one micro ≈ $38k notional |
| US Tech 100 CFD, Trading 212 | 2-point spread round trip, manual-fill slippage 0.01%, overnight financing ~6.5%/yr on exposure (triple on weekends), 0.5% FX on P&L |
| Trading 212 Invest / ISA, GBP account, US shares | 0.15% FX each way + spread |
| UCITS ETFs in an ISA (EQQQ, IDTL, SGLN) | 0.15% FX + 0.02% spread a side |
| BTC perp, Phemex | 0.01% maker / 0.06% taker; funding ≈ 0.02% a trade on 33–43 h holds |
| BTC perp, Binance VIP0 | 0.02% / 0.05% |
| BTC intraday studies | 0.10% round trip taker (0.04% maker variant) |
| QQQ intraday | 0.02% round trip |
| Polymarket 15-min markets | Pay the spread (0.5–1c a side); taker fees, maker rebates |

## Data caveats to state

- The NQ data is Nasdaq-100 index prices (Dukascopy, HistData), not futures. Hourly returns
  correlate 0.85–0.93 and the prices sit a little lower.
- Yahoo continuous futures have roll gaps; QQQ is a proxy for the CFD.
- TradingView keeps limited intraday history, depending on the plan; Deep Backtesting and
  Bar Magnifier help.
- Third-party prop-firm rule summaries conflict; mark unverified items [VERIFY].

## How to report results

- Lead with the verdict in one sentence, with the key number.
- Then a small table: trades, win %, profit per trade, total and per year, worst drawdown,
  years positive, t-stat. Add the luck benchmark and the out-of-sample figures.
- Show the year-by-year line when one year dominates (2026 often makes half the profit).
- Add caveats in plain words: what wasn't tested, how many variants were tried, where the
  data differs from the real instrument.
- Save the write-up as `FINDINGS_YYYY-MM-DD_<topic>.md` plus scripts in `trading-analysis`.
