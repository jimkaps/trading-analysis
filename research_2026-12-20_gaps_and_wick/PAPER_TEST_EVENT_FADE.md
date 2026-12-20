# Paper-test plan: NQ event-bar fade (MNQ)

Written 2026-12-09, before any paper trade. Rules, gates and dates below are frozen once the test starts:
no rule, market, size or gate changes afterwards. If something must change, stop this test and write a new plan.

Source: `deep/recent_regime/` (PREREG.md F1, frozen pick 115; locked check in RESULTS.md).

## 1. Rule (exactly as tested)

- Market: NQ, traded as **1 MNQ**. 5-minute bars, New York time.
- **Event bar:** the 08:30 or the 14:00 5-minute bar whose high-low range is at least **3x** the average range of the
  same bar (same time slot) over the previous **10 trading days**.
- **Entry:** within **90 minutes** after the event bar, take the **first 5-minute close beyond the event bar**:
  close above its high -> **short** at that close; close below its low -> **long** at that close.
  One trade per event; if neither happens within 90 minutes, no trade.
- **Stop and target:** both **1.0x the event bar's range** from the entry price.
- **Time exit:** 11:00 for 08:30 events, 15:55 for 14:00 events, if neither stop nor target was hit.
- Costs assumed: 2 ticks slippage + $1.24 commission per MNQ round trip.

## 2. What the research showed (frozen pick, Dukascopy Nasdaq-100 1m)

| Period | Trades | Per year | Avg R | Win rate | Net bp/trade | Worst drawdown |
|---|---|---|---|---|---|---|
| 2013-18 | 125 | 21 | -0.03 | 50% | -3 | -14.7R |
| 2019-22 (chosen on) | 96 | 24 | +0.15 | 58% | +11 | -7.4R |
| 2023-Mar 2024 (test) | 38 | 31 | +0.23 | 58% | +17 | -3.3R |
| Apr 2024-Nov 2026 (locked check) | 64 | 24 | +0.25 | 59% | +14 | -4.1R |

- Trades spread about 0.85R, so it takes about 50 trades (2 years) to tell an edge of +0.2R from zero, and ~100 to be sure.
- **It lost in 2013-18.** This is a recent-era method: expect it to stop working at some point, and that is what the stop rules are for.
- The edge sits in the first hour after each event (08:30 entries before 09:00, 14:00 entries before 15:00);
  later entries were about zero. This is an observation only. It is NOT a rule change.

### Re-check on real NQ futures (2026-12-13, before the start; no rule changed)

The CFD misses the first jump of some extreme 08:30 news bars (2026-11-10: 154 points against 284 on MNQ), so the frozen
rule was re-run on real NQ futures 5-minute bars, Dec 2021 to Oct 2025 (`deep/event_fade_futures/ev_fut.log`):

| Same dates | Trades | Avg R | t | Win rate | Worst drawdown |
|---|---|---|---|---|---|
| Real NQ futures, 2023 to Oct 2025 | 82 | +0.23 | 2.6 | 57% | -4.3R |
| Research CFD, 2023 to Oct 2025 | 85 | +0.25 | 2.8 | 59% | -4.1R |

124 of 133 event bars are the same on both. The result does not depend on the CFD.

## 3. Forward paper test

- **Start date:** 2026-12-14, New York (set 2026-12-13; rules frozen from then).
- **Logger:** `paper_tests/event_fade_logger.py`; update at least once a month (the free bars disappear after 60 days).
- **Data:** real MNQ futures 5-minute bars (front month), not the CFD used in the research. Log the CFD alongside for a few
  months to confirm the two give the same signals.
- **Logging:** for every event bar, record date, slot, bar range, 10-day slot average, ratio; for every trade, side,
  entry time and price, stop, target, exit time, exit price and reason, R and $ net. Record days with an event bar but
  no trade too.
- The user's live TradingView alert "NQ Event Fade v2" is a different version (60-minute window, skips weak signals);
  this test scores only the rule in section 1.
- **Paper only.** No orders, no TradingView alerts or webhooks from this test. If TradingView is used to watch it, use a
  test layout, never the main one.
- Keep it separate from the London breakout (preset E holds MNQ through these hours); score this test on its own.

### Stop / keep rules

| Check | Rule | Action |
|---|---|---|
| Early stop | Cumulative R <= **-6R** at any time before trade 30 | STOP |
| Drawdown stop | Drawdown >= **-10R** from the peak at any time | STOP (worse than any 2019-26 drawdown) |
| Trade 50 (about 2 years) | Average R < **0** | STOP |
| Trade 50 | Average R >= **+0.10R** | Candidate for 1 MNQ real size (user's decision); paper test continues |
| Trade 75 (about 3 years) | Average R >= **+0.10R** | KEEP |
| Trade 75 | Average below +0.10R | STOP |

+0.10R is less than half the recent average: the test asks "is the edge still there", not "is it as good as the backtest".

## 4. Notes

- Range threshold, window and stop/target were chosen on 2019-22 out of 288 variants; the per-market pick (different
  settings) failed the locked check. Expect real results below the backtest.
- No holiday or news calendar is needed: the rule only looks at bar ranges.
- Formal reviews at trades 30, 50 and 75, or on any STOP trigger. Monthly glance, no changes.
