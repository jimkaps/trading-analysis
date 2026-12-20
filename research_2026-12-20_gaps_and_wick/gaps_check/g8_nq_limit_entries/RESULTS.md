# Gap 8: limit (maker-first) entries on the NQ strategies. Results, 2026-12-08

**Verdict: don't adopt, for any of the three.** Limit entries lose money on preset E and IBS-both in every window
and every fill model. On the user's London breakout the effect is about zero ($0 to $1 a trade, not significant).
The BTC result does not carry over: on NQ these entries come right after momentum (a breakout, or a sell-off
into the close), so a resting limit fills mostly on the trades that turn against you. When it doesn't fill, the
market has run away, and those are the winners.

Pre-registration: `PREREG.md` (written before any result). Code: `limit_entries.py` (simulation),
`analyze.py` (gate, sensitivity, diagnostics). Raw output: `analysis.txt`, `summary_*.csv`, `trades_*.csv`.

## Setup (short)
- Data: Dukascopy Nasdaq-100 CFD 1-minute bid bars (local copy), IBS signals from Yahoo cash NDX/SPX daily.
  **Design 2020-22, validation V1 2014-19 + V2 2023. 2024 onward was not read** (the quant-edge-lab NQ test
  window is listed as untouched and its dates were never recorded, so the study stops at validation).
- MNQ $2/pt, $0.62 commission per side, 1 tick (0.25) slippage on market/stop orders. **A limit fills only if a
  later 1-minute bar trades through it by at least 1 tick.** Exits are the same for every variant of a strategy.
- Grid: (a) on the breakout touch, rest a limit at the range level or 2/4/8 ticks better; (b) at the signal
  5m close, rest a limit at that close or 2/4/8 ticks better, or at the range level (retest); (c) at 15:59
  NY, rest a limit at the 15:58 close or 2/4/8/16 ticks lower, until 16:00, 16:05 or 16:15. Each with a market
  fallback after 1/5/15 bars, or SKIP (no trade if unfilled).

## Results ($ per trade per MNQ, net of costs; diff = variant minus current entry, paired on the same days)

| Strategy (baseline $/trade D / V1 / V2) | Variant | Fill rate (D) | Diff design | Diff validation (V1 / V2) | Gate |
|---|---|---|---|---|---|
| (a) Preset E (20.7 / -0.7 / 26.2) | primary: limit at level, market after 1 min | 68% | **-4.19** (t -11.3) | **-1.33** (-1.09 / -2.76), t -11.4 | Don't |
| | best never-skip: 8 ticks better, market after 15 min | 79% | -2.89 (t -4.3) | -0.92 (-0.67 / -2.41) | Don't |
| | skip if unfilled (best: 4 ticks better) | 98% | -2.59 | -1.52 | Don't |
| (b) User's London ORB (17.2 / -4.2 / 46.0) | primary: limit at signal close, market after 1 min | 89% | +0.16 (t 0.1) | -0.36 (-0.38 / -0.23), t -5.0 | Don't |
| | best never-skip: 2 ticks better, market after 5 min | 87% | +1.08 (t 0.9) | +0.12 (+0.19 / -0.31), t 0.4 | Inconclusive (≈ 0) |
| | skip if unfilled (best: 4 ticks better) | 100% | +2.57 (t 1.6) | -1.32 (-0.33 / **-7.12**) | Don't |
| (c) IBS-both (212 / 32 / 261) | primary: limit at 15:58 close in the last minute, else buy at the close | 97% | **-6.50** (t -2.7) | **-2.47** (-2.26 / -3.34), t -3.3 | Don't |
| | best never-skip: 16 ticks lower, else buy at the close | 72% | -5.12 (t -2.8) | -0.49 (-0.21 / -1.66) | Don't |
| | skip if unfilled (best: 2 ticks lower) | 94% | -3.69 | **-11.33** | Don't |

Trades: E and the user's ORB 747 / 1,461 / 248 (D / V1 / V2); IBS-both 101 / 139 / 33. The E primary variant is
negative in all 10 years 2014-23; IBS primary in all 10.

## Missed winners and adverse selection (all windows pooled)
- **(a) E, limit at level + 1-min fallback:** fills 64%. Filled trades were worth +$3 on the current entry,
  unfilled ones +$18. Each fill saves $0.51 (1 tick); each fallback pays 3.8 pts more than the limit (-$7).
  With **skip**, 99% fill eventually (price nearly always retests the level), but the 1% that never retest
  are the runaway trend days: **+$195 each** on the current entry. Losing them costs more than all the ticks saved.
- **(b) User's ORB:** fills 74%; fallback pays 1.9 pts. The 5-minute-close entry already comes after the burst,
  so the pull-back is milder and the effect is close to zero. With skip, the 1% never filled average +$156.
- **(c) IBS-both:** the limit fills at the 15:58 price, but on signal days the market keeps falling into the
  close (15:58 -> 16:00 averages -1.9 pts, vs +0.6 on other days). So a limit buys **higher** than the close
  (-$4.5 on filled trades). After the close the market bounces (+6.0 pts by 16:14 on signal days), so a limit
  resting after 16:00 rarely fills and its fallback buys higher still. The best entry is the current one: buy
  on the close.

## Sensitivity (mean diff $/trade, design | validation)
| Fill model | E primary | E best never-skip, validation | User ORB primary | User ORB best, validation | IBS primary | IBS best, validation |
|---|---|---|---|---|---|---|
| Touch fill (optimistic, not pre-registered) | -4.06 \| -1.10 | -0.62 | +1.24 \| +0.26 | +0.63 | -6.25 \| -2.20 | -0.34 |
| **1 tick through (main)** | -4.19 \| -1.33 | -0.92 | +0.16 \| -0.36 | +0.12 | -6.50 \| -2.47 | -0.49 |
| 4 ticks through | -4.57 \| -1.52 | -0.76 | -1.96 \| -0.73 | -0.49 | -8.01 \| -2.96 | -0.95 |
| Fallback slippage 2 ticks | -4.35 \| -1.52 | -1.16 | +0.12 \| -0.52 | -0.03 | -6.52 \| -2.55 | -0.83 |

Even with the optimistic touch-fill model, nothing reaches the practical bar of about $1 a trade in validation.

**Break-even slippage on the current entry.** Each extra tick of real slippage on the current stop/market entry
adds $0.50 to every diff. For the E primary to break even, the stop entry would need about 9 ticks of slippage
(design) or 3.7 ticks (validation 2014-19), against 1 tick assumed and 2 in the TradingView script. For E's best
variant it is about 3 ticks in validation, but the design result stays negative. For IBS it is over 10 ticks.
This is worth checking in the fill log (ACTION_PLAN item 2). If real E stop fills average 3+ ticks of slippage,
re-test with the measured figure. That would be a new trial.

## Data check
The CFD tracks real NQ futures closely: 2022-23 5-minute ranges are 97-98% of the futures' (London and NY
hours), and the correlation of 5-minute changes is 0.999 (`nq5m_fut.cv`). The CFD is not visibly smoother, so
fill rates are not obviously understated at the 5-minute scale. Inside a 1-minute bar this can't be checked.

## Caveats
- **1-minute bars cannot show queue position or intrabar order.** Requiring a 1-tick trade-through is a proxy:
  a limit resting at a touched level in real NQ may fill less often (the queue is long at round breakout
  levels), and the fills it does get are even more adverse. That would make limits look worse, not better.
  Fill checks start on the bar after the order is placed, so a fill-and-reverse inside the trigger minute
  is not counted.
- Bid-only CFD prices, not futures trades. The futures basis matters little here, because every comparison is
  paired on the same days with the same exits.
- Run environment: the data pickles need pandas 3. The user-site pandas was 2.2.3 during this run, so the
  scripts ran in a private venv (`python -m venv`, pandas 3.0.5) in the session scratchpad. The user site was
  not changed.
- Assumed baseline slippage is 1 tick. Real breakout stop fills may be worse (see break-even above).
- 2024 onward was not read. Since 2023 the effect's sign matches 2020-22 for E and IBS, so newer data is
  unlikely to flip it, but that is unverified.
- IBS: only 273 trades across all windows, so the IBS figures are noisier (t about 3). The mechanism (selling
  into the close, bounce after it) is clear in the diagnostics.
- Exits were not tested as limits. The IBS exit and E's 15:55 exit are also market orders at known times.
  Making the 16:00 IBS exit a limit is the only untested variant with a plausible mechanism: on exit days the
  market is usually rising. It would be a new trial.
