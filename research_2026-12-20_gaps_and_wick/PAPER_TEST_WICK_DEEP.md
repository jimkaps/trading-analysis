# Paper-test plan: deep wick catcher (19 coins)

Written 2026-12-13, before any paper trade. Rules, coins and gates are frozen once the test starts: no changes afterwards.
If something must change, stop this test and write a new plan. Separate from PAPER_TEST_WICK_CATCHER.md, which is unchanged.

Source: `deep/wick_search/` (PREREG.md, RESULTS.md, pick A).

## 1. Rule (exactly as tested)

- Coins (Phemex USDT perpetuals): BTC ETH SOL BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX.
  These are the 20 researched coins without MATIC (renamed in 2024). No coin is added or swapped later; a delisted coin just stops.
- **Buy:** every minute, rest a post-only buy limit **4.0% below the previous 1-minute close** (last minute that traded).
  Filled only if price trades at least 1 bp through it. No order in a minute that follows a price gap of more than 11 minutes.
- **Sell:** from the minute after the fill, rest a sell at **that previous close** (the price before the drop). It needs 1 bp trade-through.
- **Time exit:** if not sold, sell at market at the close of the **120th** traded minute after the fill minute. No stop.
- One position per coin.
- Costs: 2 bp if the resting sell fills, 7 bp on a time exit.

## 2. What the research showed (2023 to Nov 2026, for comparison, not a target)

| | Trades/yr | Average | t (by day) | Wins |
|---|---|---|---|---|
| 17 new coins, Phemex prices | 137 (about 60 in 2026) | +176 bp | 4.2 | 80% |
| 17 new coins, Binance prices | 152 | +184 bp | 4.5 | 80% |

- Trades come in bursts: about 34 days a year, up to 25 trades in one day. Many weeks will have none.
- Single trades were down as much as **-73%** while open (2025-10-10).
- With at most 5 open ($5,000 for $1,000 a trade, no leverage): about +29% a year on that capital, closed drawdown -12%, **open drawdown -56%**.
  (average over random order for same-minute fills; with the fixed coin order used in this test: -8% and -51%).
  The 5-position cap was added after seeing the results.
- Seen before the start, not part of the backtest: the crash of 4 December 2026. 1 to 13 December gave 17 trades, +46 bp on average, but the
  5-position portfolio lost $101, because the first five to fill were not the best ones.

## 3. Forward paper test

- **Start date:** __________ (fill in on the day; rules frozen from then).
- **Logger:** `paper_tests/wick_deep_logger.py` (public Phemex 1-minute prices, replayed; weekly updates are enough).
- **Score 1, the edge:** every fill on every coin, average net bp, t-statistic clustered by day.
- **Score 2, the portfolio:** $1,000 a trade, at most 5 open, first fill first; same minute: order of the coin list in section 1.
- **Paper only.** No orders on any exchange account. Nothing touches the live BTC bot.

### Stop / keep rules

| Check | Rule | Action |
|---|---|---|
| Portfolio stop | Closed drawdown reaches **-25%** of the $5,000 at any time | STOP (twice the backtest) |
| Single-trade alarm | A trade closes worse than **-20%**, or is down more than **-50%** while open | Review the data (not a rule change) |
| Too rare | Fewer than **25 trades** in any 12 months | STOP |
| Trade 100 | Average below **0** | STOP |
| Trade 200 | Average below **+30 bp** | STOP |
| Trade 200 | Average >= **+90 bp** and t >= **1.65** | KEEP: candidate for small real size |
| Trade 200, in between | | Continue to trade 400: KEEP if average >= +90 bp and t >= 1.65, else STOP |

+90 bp is about half the backtest. Simulated on the backtest's own event days (`deep/wick_search/gates.log`, trade-count gates only):
the rules KEEP 91% of the time if the edge is as tested, 59% if it is half as big, 7% if there is none.

**How long:** trade 200 comes after about 1.5 years at the 2023-26 pace, about 3 years at the slower 2026 pace.

## 4. If KEEP: before any real money (the user decides, later)

- No leverage: the worst trades fell far enough to liquidate a position at about 1.35x.
- It needs a bot that moves 19 orders every minute and cancels the rest the moment 5 are filled. In a crash more than 5 can
  fill before the cancels arrive, and the exchange itself can fail.
- Exit slippage in a crash can be worse than 6 bp, and funding is not modelled.
