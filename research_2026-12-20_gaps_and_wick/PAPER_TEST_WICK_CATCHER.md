# Paper-test plan: crypto wick catcher (ETH, SOL)

Written 2026-12-09, before any paper trade. Rules, gates and dates below are frozen once the test starts:
no rule, coin, size or gate changes afterwards. If something must change, stop this test and write a new plan.

Source: `deep/recent_regime/` (PREREG.md F4, RESULTS.md "Wick-catcher details").

## 1. Rule (exactly as tested)

- Markets: ETH and SOL USDT perpetuals. BTC is logged but not scored (3-4 fills a year now).
- Every minute, rest a **post-only buy limit 2.0% below the previous 1-minute close**. Replace it each minute.
- Filled only if price trades **at least 1 bp through** the limit.
- Exit: **market sell at the close 60 minutes after the fill minute.** No stop, no target.
- One position per coin at a time; no new order on a coin while it holds a position.
- Costs assumed: 1 bp maker in + 6 bp taker out = 7 bp round trip (Phemex standard tier).

## 2. What the research showed (for comparison, not a target)

| | Test 2023 to Nov 2026, net per fill | t | Fills per year | Worst trade | Worst drawdown (sum of trade %) |
|---|---|---|---|---|---|
| SOL | +80 bp | 3.85 | 41 (17 in 2026 to Nov) | -8.4% | -17.0% |
| ETH | +68 bp | 3.0 | 26 (16 in 2026 to Nov) | -7.6% | -13.2% |

Spread of single trades is about 250 bp, so roughly 50-60 fills are needed before the average means anything.
Expected pace at the 2026 rate: about 35 fills a year for ETH + SOL together.

## 3. Phase 0: fill check before the paper test starts

The 1-minute model can overstate fills (no queue position, no intra-minute order). Before starting:

1. Replay ETH and SOL 2023 to Nov 2026 on **1-second / trade-level data** (Binance `aggTrades` from data.binance.vision,
   free; Phemex public trade data too if available, since Phemex is where it would trade).
2. A fill counts only if trades print at least 1 bp through the limit **after** the order was placed.
3. **Pass** (start Phase 1) if both hold:
   - at least 70% of the 1-minute model's fills are confirmed, and
   - the confirmed fills average at least **+40 bp net**, ETH and SOL pooled.
4. If it fails, stop here: the edge is a bar-data artefact.

**Phase 0 result (2026-12-09): PASS.** 261 of 262 ETH/SOL fills confirmed on Binance trade data, +77.5 bp net
(t 5.1); same rule on Phemex's own 1m prices: ETH +74 bp, SOL +68 bp, every year positive.
Details: `deep/wick_phase0/RESULTS.md`.

**Amendment adopted 2026-12-09 by the user, before the start:** early stop raised from -15% to **-25%**. Reason: ETH
and SOL fills cluster on crash days; on 2024-04-13 they lost -16.4% together, which would have triggered -15% on a day
the backtest already contains (pooled worst drawdown -17.5%). No other rule changed. The plan is now frozen.

## 4. Phase 1: forward paper test

- **Start date:** 2026-12-14, 00:00 UTC (set 2026-12-13; rules frozen from then).
- **Logger:** `paper_tests/wick_logger.py`. The table below does not cover an average of zero or less at fill 60; the
  logger counts that as STOP (noted before the start).
- **Logging:** for every fill, record coin, venue (Phemex; Binance alongside), order price, fill time, exit time,
  exit price, gross and net bp. Fills are judged on trade data after the fact, same rule as Phase 0.
- **Watch-only TradingView alerts** for ETH and SOL added 2026-12-13 at the user's request; they do not affect scoring.
- **Paper only.** No orders on any exchange account. Nothing touches the live BTC bot or `~/btcsv` on the Pi.
- Scoring: ETH + SOL pooled, net per fill in bp.

### Stop / keep rules (pooled ETH + SOL)

| Check | Rule | Action |
|---|---|---|
| Early stop | Cumulative net <= **-25%** (sum of per-fill %) at any time before fill 40 | STOP |
| Single-trade alarm | Any fill loses more than **10%** | Pause and review the data (not a rule change) |
| Too rare | Fewer than **10 fills** in any rolling 12 months | STOP (not worth running) |
| Fill 50 | Average net < **+10 bp** | STOP |
| Fill 60 (about 1.5-2 years) | Average >= **+35 bp** and t >= **1.65** | KEEP: candidate for small real size |
| Fill 60, in between | Average > 0 but the KEEP marks are not met | Continue to fill 100, then KEEP if average >= +35 bp, else STOP |

+35 bp is about half the backtest average: the test asks "is the edge still there", not "is it as good as the backtest".

## 5. If KEEP: real-money notes (decided by the user, later)

- Size by **notional, never by stop.** Stops hurt in the source study. Choose a notional where a -10% move on one fill
  is an acceptable loss, and expect drawdowns near -17% of notional summed over trades.
- Keep it separate from the live BTC 4h bot: different account or sub-account, and its own kill switch.
- The bot would place real resting orders every minute; check the exchange's rate limits and post-only behaviour first.

## 6. Review schedule

Monthly glance (no changes). Formal reviews at fills 40, 50, 60 and 100, or on any STOP trigger.
