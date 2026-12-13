# NQ event-bar fade + NQ volatility breakout: TradingView builds, grids, prop vs own money (2026-12-09)

Summary: `../FINDINGS_2026-12-09_event_fade_vol_breakout.md`. This file is the full working log (newest sections at the end).

How to run / pick up:
- Code is in this folder, outputs in `results/` (scripts read and write their files in the current folder, so copy the CSVs from `results/` next to the scripts or run from a folder that has them).
- Price data is NOT in the repo: Dukascopy 1-minute index CFDs, `USATECHIDXUSD_20??_m1.pkl` (NQ) under `nq-es-edge-search/data/idx/` on the PC (path hard-coded in `vb_bt.py`, `event_fade_bt.py`, `volatile_moments.py`).
- Python: pandas + numba (`vb_bt.py` grid mode runs 18,144 variants in a few minutes). Plots need matplotlib.
- `results/vb_grid.csv.gz`, `results/grid_results.csv.gz`: full grids (gzip).
- `nq_vol_breakout.pine` (v6, also at repo root) = TradingView "NQ Vol Breakout TEST"; `nq_event_fade.pine` = event-fade strategy (live alert runs v2, see the event-fade sections).

---

# NQ event-bar fade: TradingView script + full grid search (2026-12-09)

Source method: "Trading analysis research review" session (2026-12-08/09), `deep/recent_regime` F1, frozen pick 115.
Data: Dukascopy Nasdaq-100 CFD 1m -> 5m, New York time, Jan 2013 - Nov 2026. Costs: 2 ticks + $1.24 per MNQ round trip.
R = net points / stop distance. $ = 1 MNQ ($2/point).

## Files
- `nq_event_fade.pine`: TradingView strategy (Pine v6). Defaults = frozen pick. Every parameter is an input.
- `event_fade_bt.py`: backtester (reproduces the earlier research exactly) + grid. `python event_fade_bt.py grid`.
- `grid_results.csv`: all 27,648 variants with per-period n / avg R / t / $ / max DD R / win rate.
- `analyze_grid.py` -> `grid_report.txt`; `yearly.py`: year-by-year tables; `trades_*.csv`: trade lists.

## Grid (27,648 variants)
slots {08:30, 14:00, 08:30+14:00, 08:30+10:00+14:00} x k {1.5..4} x L {5,10,20,40} x W {30,60,90,150}
x stop {0.5..2} x target {0.5..2} x mode {fade, follow}. One position at a time (as in TradingView).

## Results
**Frozen pick** (08:30+14:00, k 3, L 10, W 90, stop 1, target 1): reproduced exactly.

| Period | Trades | Avg R | t | $ (1 MNQ) | Max DD |
|---|---|---|---|---|---|
| 2013-18 | 125 | -0.03 | -0.8 | -$425 | -14.7R |
| 2019-22 | 96 | +0.15 | 1.4 | +$2,834 | -7.4R |
| 2023-Mar 2024 | 38 | +0.23 | 2.0 | +$1,726 | -3.3R |
| Apr 2024-Nov 2026 | 64 | +0.25 | 2.4 | +$3,837 | -4.1R |
| 2019+ | 198 | +0.20 | 2.9 | +$8,396 | -7.4R |

By year R: 2019 -0.05, 2020 -0.01, 2021 +0.31, 2022 +0.20, 2023 +0.22, 2024 +0.16, 2025 +0.51, 2026 +0.05.

**Best in-sample** (08:30+10:00+14:00, k 2.5, L 5, W 60, stop 1, target 1): 2019+ 315 trades, +0.25R, t 4.5,
+$14.1k, DD -7.9R; 2023+ +0.34R (t 4.9). Best of 13,824 fade variants on the same data, so it is inflated.
Its extra edge comes from the 10:00 slot with L = 5; on 10:00 alone L 10 or 20 give only +0.05..+0.10R, so that
is a lone peak, not a plateau.

**What the grid says**
- **The fade itself is robust after 2019:** 83% / 81% / 77% of fade variants are positive in 2019-22 / 2023-Mar24 /
  Apr24+. The opposite (follow) is positive in only 7-15%. In 2013-18 only 22% of fade variants are positive: a
  regime method, as before.
- **Parameters:** k 2.5-4 best (1.5 weak); stop 0.75-1.0x is best, wider stops dilute; target 1.0x or more beats 0.5x;
  W 60 slightly best; L barely matters. All slot sets work; 14:00 alone is the least consistent in 2023+.
- **Re-tuning does not help:** picking the best plateau on 2019-22 chose 14:00-only k 1.5 L 40, which made
  -0.02R in 2023+ (t 0.2); the top-20 2019-22 picks were positive in 2023+ only 30% of the time. Picking on
  2013-18 failed on 2019-22. The frozen pick, chosen from a 144-variant grid, held up better than any re-tuned pick.

## TradingView check (2026-12-09)
Layout "Event fade test", script "NQ Event-Bar Fade TEST" (saved), MNQ1! 5m, back-adjusted, deep backtest
(entire history = Jun 2019 - 9 Dec 2026), default inputs, 1 MNQ, $10k start, no alerts.

- **195 trades, +$9,254, profit factor 1.78, 58% winners, max drawdown $1,373, expectancy $47/trade.**
- vs Python on the CFD, same window to 30 Nov 2026: TV 195 vs Py 189 trades; ~180 on the same day and side,
  157 on the same entry bar; P&L of matched trades correlates 0.90; totals TV $9.2k vs Py $8.3k.
- By year TV / Py $: 2019 -159/-203, 2020 352/177, 2021 1227/1113, 2022 1775/1651, 2023 1483/1224,
  2024 1260/1283, 2025 1194/2376, 2026 2114/680. Differences come from futures vs CFD bar ranges near the 3x threshold.
- Pitfall fixed: Pine v6 default margin 100% rejected every 1-MNQ order on $10k ($54k notional) ->
  `margin_long = 0, margin_short = 0`.

### Grid alternatives on TradingView futures (deep backtest Jun 2019 - Dec 2026, 1 MNQ)

| Variant | TV trades | TV P&L | PF | Max DD | Python 2019+ (CFD) |
|---|---|---|---|---|---|
| Frozen pick: 08:30+14:00 k3 L10 W90 | 195 | +$9,254 | 1.78 | $1,373 | 198, +$8,396 |
| Frozen + 10:00 slot (k3 L10 W90) | 210 | +$9,895 | 1.78 | $1,373 | 213, +$8,922 |
| 3 slots k3 L10 W60 | 177 | +$9,872 | 1.95 | $1,069 | 180, +$9,366 |
| 3 slots k2.5 L5 W60 (grid best) | 304 | +$13,407 | 1.87 | $1,503 | 315, +$14,053 |
| 10:00 only k2.5 L5 W60 | 54 | +$2,284 | 1.97 | $825 | 58, +$3,088 |
| 10:00 only k2.5 L10 W60 | 46 | +$1,032 | 1.39 | $1,007 | 47, ~+0.07R |

- Every variant reproduces on real futures bars, so none of them is a CFD-data artifact.
- The grid best stays best on futures (+45% P&L vs frozen, similar drawdown), and the 10:00 slot stays positive
  with a 10-day lookback too, so it is weaker evidence of overfitting than the CFD grid alone suggested.
- But all of this is the same 2019-2026 period the grid was searched on: a different price source, not new time.
  Selection bias is untouched. Only forward data can separate the grid best from the frozen pick.
- Script left on its defaults (frozen pick), layout saved.

**Recommendation:** keep the frozen pick (script defaults) for the paper test. The 3-slot L5 version is the best
backtest, but treat it as unconfirmed: it was chosen after seeing all the data. 2026 so far is flat
(+0.05R over 14 trades).

## Correlation with ORB15 / Method E / IBS-both, prop fit (2026-12-09)
Scripts: `portfolio_streams.py` (daily $ streams, 1 MNQ, same Dukascopy NQ 2013-Nov 2026; IBS-both from cash NDX/SPX),
`portfolio_analysis.py` -> `portfolio_report.txt`, chart `event_fade_pnl.png`. Rebuilds match earlier work
(Method E 2020-26 +$57.7k vs zip +$58.6k; IBS-both 2020+ +$44.9k vs +$44.8k). ORB15 is a CFD rebuild of orb15_2r.pine.

- **Correlation 2019+ (event fade vs):** daily ORB15 -0.03, Method E +0.00, IBS-both -0.08; monthly -0.10 / +0.12 / +0.03.
  2013-18 also ~0 daily. Uncorrelated.
- **But they collide in one account:** Method E trades on every event-fade day, opposite side on 98 of 198 (both open
  together); ORB15 open at the same time on 52 days, opposite on 35; IBS-both long held on 67 fade days, fade short on 41.
  In one futures account these net out -> run the fade in its own account.
- **Portfolio 2019-Nov 2026 (1 MNQ each):** ORB15+E+IBS $120.7k, DD $7.6k, Sharpe 1.85 -> +fade $128.7k, DD $8.0k, Sharpe 1.98.
  Fade+IBS Sharpe 1.48 vs IBS alone 1.26 (DD $4.7k -> $4.3k). 2013-18 every intraday rule lost; only IBS-both made money.
- **Prop eval ($3k target, $2k EOD trailing, 120 sessions):** fade alone 1 MNQ 0% pass (too few trades, ~2/month);
  4 MNQ pass 37% / bust 20% / unfinished 44%; 6 MNQ 45/31/25.
- **Funded phase ($2k trailing, 12 months):** 1 MNQ bust 0%, median +$1,149; 2 MNQ bust 6%, +$2,220; 3 MNQ bust 14%, +$3,025.
  Fade+ORB15+E together at 1 MNQ: bust 55%, median -$91. The fade is a funded-account keeper, not an eval passer.
- News rules differ by firm/account (third-party sources only): reported windows are flat +-1-2 min around the release;
  fade entries are >= 10 min after the event bar, but a 14:00 trade can be open through the 14:30 FOMC press conference.

## Live alerts (2026-12-09)
Script `nq_event_fade.pine` (saved as "NQ Event-Bar Fade TEST") sends alert() messages; alert "NQ Event Fade (MNQ 5m)"
on MNQ1! 5m in layout "Event fade test": condition = the strategy, "alert() function calls only", open-ended,
app push + toast + sound, no email/webhook. Messages: EVENT (bar levels and which side to fade), LONG/SHORT entry with
stop/target/time exit, NO TRADE, TIME EXIT, CLOSED (stop/target hit). Inputs: "Send alert messages", "Contracts quoted".
Message check (Pine Logs, chart history 11 Sep - 23 Nov 2026): 8 events -> 8 EVENT + 8 entry messages, then 3 TARGET,
2 STOP, 3 TIME EXIT; levels consistent (e.g. 2 Oct: close above 31120 -> SHORT 31128.25, stop 135.25 -> filled 31263.75).
NO TRADE path not exercised in this window. History prices are back-adjusted (B-ADJ); live alerts quote live prices.
Every message also goes to log.info (say()), so Pine Logs keeps a record. The alert's saved copy predates the log line only.

## Funded account vs own money (2026-12-09) - `funded_vs_own.py` -> `funded_vs_own.txt`
Lucid Flex 50K rules as saved in notes ($115 eval, $3k target, $2k EOD trailing locking at +$100, 40% eval consistency;
funded payout after 5 days >= $150: 50% of profit, max $2k, 90% split). Python daily P&L 2019 - 13 Nov 2026.
- Continuous 2019-26, one account: eval 4/funded 1 MNQ net +$6.2k (1 eval, 11 payouts, passed only in 2022);
  eval 6/funded 2 MNQ +$8.9k (4 evals, 13 payouts). Random 2-year start: eval 6/funded 2 median +$1.5k, 14% lose money;
  eval 4/funded 1 median +$0.7k. First year usually negative or zero (eval at 4-6 MNQ is slow at ~2 trades/month).
- Already funded, 12 months: 1 MNQ median paid $457, 0% bust; 2 MNQ $1,083, 28% bust; 3 MNQ $944, 49% bust.
  Copying the same trades to N accounts multiplies fees and payouts by N (busts happen together).
- Own money: 1 MNQ +$1,027/yr 2019-26 (+$1,366/yr 2021-26), max DD $1,054; scales linearly (2 MNQ +$2.1k/yr, DD $2.1k).
  On $5k per MNQ: 2019 -2%, 2020 +4%, 2021 +22%, 2022 +33%, 2023 +24%, 2024 +26%, 2025 +48%, 2026 +7% (TV futures: 2026 better).
  2013-18: -$71/yr per MNQ.

## Optimisation round 2: confluence filters and entry/exit variants (2026-12-09)
Scripts `confluence.py` (-> confluence_report.txt, confluence_features.csv), `confluence2.py` (entry buffer / skip sweep),
`confluence3.py` (yearly + funded). Rule: choose on 2019-22, check 2023-Mar24, Apr24+, 2013-18.
- 15 confluence features (event size, entry overshoot, delay, bar close location, daily trend, 5-day return, IBS, ATR
  regime, gap, overnight move, TWAP side, slot, weekday). Best filters picked on 2019-22 did NOT improve 2023+
  (e.g. 5-day-return filter +0.16R in-sample, worse after). Exits (breakeven, trailing, no target, other time exits),
  2-close confirmation and event-size caps: no consistent gain.
- Two changes improved every period, including 2013-18:
  * entry window 60 min instead of 90;
  * skip the event when the first close beyond the bar is < 0.05-0.15 x bar range beyond it (smooth plateau).
- Python 2019+ (1 MNQ): base 198 tr +0.20R $8.4k PF 1.74 DD $1,054 | W60 168 +0.26R $9.2k PF 2.00 DD $761 |
  W60+skip0.05 141 +0.30R $9.5k PF 2.38 DD $619 (2013-18 -0.03R -> +0.08R).
- TradingView MNQ1! deep backtest Jun 2019-Dec 2026: base 195 tr +$9,254 PF 1.78 DD $1,373 win 58% |
  W60 165 +$9,608 PF 1.99 DD $1,069 | W90+skip0.05 152 +$8,925 PF 2.09 DD $903 |
  W60+skip0.05 127 +$9,211 PF 2.47 DD $660 win 67% | W60+skip0.10 96 +$6,879 PF 2.50 DD $599.
- Funded (Lucid Flex sim, 2-yr median, eval 6 -> funded 2 MNQ): base $1,496, W60 $2,738, W60+skip0.05 $2,252.
- Caveat: features were chosen after seeing all periods (about 40 cuts tried), so expect some shrinkage live.
- Pine: new input "Skip event if first close is < this x range beyond the bar" (default 0 = off); chart and live alert
  left on the original settings.

## Live alert switched to v2 (2026-12-09)
Script defaults now W 60 + skip 0.05 ("NQ Event-Bar Fade TEST", header says v2). New alert "NQ Event Fade v2 (MNQ 5m)"
(MNQ1! 5m, alert() calls only, open-ended, app + toast + sound, no webhook); old alert "NQ Event Fade (MNQ 5m)" deleted.
New message: "NO TRADE: ... first close only X pts beyond the bar (needs Y)" when the skip rule applies.

## NQ volatility breakout: TradingView build + full grid (2026-12-09)

Source: cloud branch `ccr-c1a45780-zniquh` (FINDINGS_2026-12-09_prop.md). Rule: at 09:30 a buy stop at open + k x prior session range and a sell stop at open - k x it; first fill is the trade; stop sl x ADR, target tg x ADR; flat 15:55. Branch pick k 0.3, sl 0.15, tg 1.0, ADR 14.

**Python rebuild** ([vb_bt.py](vb_bt.py), Dukascopy 1-min, 1 MNQ, 1 pt + $1.24 costs): matches the branch's trades (97% same side, P&L corr 0.91).

| Branch pick | 2013-17 | 2018-22 | 2023-26 |
|---|---|---|---|
| no filter, $/yr (t) | -306 (-1.5) | +2,687 (2.8) | +2,277 (1.4) |
| narrow-day filter 20, $/yr (t) | -85 (-0.5) | +1,765 (2.3) | +2,312 (1.9) |
| no filter, no entries after 10:30 | -185 (-1.0) | +2,578 (2.9) | +3,021 (2.0) |

2013-17 is out-of-sample data the branch never tested: the method lost money there.

**Grid** (18,144 variants: k x sl x tg x ADR length x band basis x narrow filter x last entry; [vb_grid.csv](vb_grid.csv), [vb_grid_report.txt](vb_grid_report.txt)):
- Positive $/trade: 97% of variants in 2018-22, 93% in 2023-26, **20% in 2013-17**. Positive in all three: 19%. The edge is a post-2018 regime, not a parameter accident.
- k 0.3-0.4 is the best band; wider stops (0.25-0.5) earn more than 0.15; target 0.75-1.0 or none are similar; ADR length doesn't matter; "prior range" band beats "average range".
- Ranking on 2018-22 alone picks k 0.7 / average-range band variants: they fall to t ~1 in 2023-26. Worse than the branch pick.
- Cutting entries at 10:30 keeps most of the profit with a third fewer trades; every top-10 variant on 2019+ uses it (hindsight).
- Best "robust-looking" variant (chosen knowing 2023-26, so hindsight): k 0.4, sl 0.25, tg 1.0, ADR 7, narrow 10, last entry 10:30: 2013-17 +$47/yr, 2018-22 +$2,817/yr (t 3.8), 2023-26 +$2,922/yr (t 2.3), DD $1,822.

**TradingView** (script "NQ Vol Breakout TEST", [nq_vol_breakout.pine](nq_vol_breakout.pine), layout "Vol breakout test", MNQ1! 1m, deep backtest = Jan 2024 - Dec 2026, 1 MNQ, $0.62/side + 2 ticks slippage):

| Setting | TV trades | TV P&L | Python same dates |
|---|---|---|---|
| Branch default (narrow filter 20) | ~400 | ~+$7.4k | 407 / +$8.6k |
| Filter off | 708 | +$9,124 | 687 / +$9,546 |
| Grid pick (k0.4 sl0.25 ADR7 nar10 10:30) | 297 | +$9,694 | 284 / +$10,490 |

Default setting matched trade by trade: 384 shared days, 378 same side, P&L corr 0.97. Max drawdowns in TV ~$2.2-2.3k for all three.
Fixed in the Pine (v2): on US half-days the session ends at 13:00, so pending stops stayed live into the evening; now cancelled/flattened on the first bar after the session. Two Sunday-reopen fills after Friday half-days remain (skip half-days by hand).

**Verdict:** TradingView confirms the Python result for 2024-26. The grid doesn't find anything clearly better than the branch pick; the only change worth forward-testing is the 10:30 last-entry cutoff. The 2013-17 loss is the main risk: the edge has existed only since 2018.

## Other volatile moments + volume (2026-12-09, corrected 2026-12-13)
[volatile_moments.py](volatile_moments.py) -> [NQ tables](results/volatile_moments_USATECHIDXUSD.txt), [S&P tables](results/volatile_moments_USA500IDXUSD.txt).
Same v2 rule at other times of day (k3 L10 W60 skip 0.05, 1x stop/target, exit slot + 150 min, 15:55 cap for slots up to 14:00),
Dukascopy 5m 2013 - Nov 2026. The 08:30 + 14:00 row reproduces v2 (2019+ 141 trades, +0.30R, t 4.1, +$1.2k/yr per MNQ).

| Moment (NQ, 2019+) | Trades/yr | Net R | t | R before costs | $/yr, 1 MNQ |
|---|---|---|---|---|---|
| **08:30 + 14:00 (v2)** | 17.8 | **+0.30** | 4.1 | +0.32 | +1,197 |
| 10:00 | 1.5 | -0.24 | -0.9 | -0.23 | +17 |
| 10:30 | 1.5 | +0.40 | 1.7 | +0.42 | +112 |
| Pre-market 07:00-08:25 | 35.5 | -0.10 | -1.7 | -0.06 | -152 |
| Midday 10:05-13:55 (without 10:30) | 70.5 | -0.05 | -1.2 | -0.02 | -1,057 |
| Afternoon 14:05-15:45 | 43.4 | -0.03 | -0.7 | -0.01 | -288 |
| Evening 18:00-23:55 | 124.4 | -0.08 | -2.8 | -0.03 | -495 |
| Overnight 00:00-03:55 | 93.6 | -0.09 | -2.4 | -0.03 | -561 |
| Unscheduled spike, >= 3x the last hour, 09:35-15:45 | 106.9 | -0.08 | -2.5 | -0.05 | -1,009 |
| Unscheduled spike, >= 4x the last hour, 09:35-15:45 | 28.4 | -0.15 | -2.5 | -0.12 | -608 |

- No other moment with a usable number of trades makes money. Most are about zero before costs and negative after; the
  larger unscheduled spikes lose even before costs. S&P (MES costs) agrees: v2 slots +0.16R t 2.2, all other sessions <= 0
  or flat.
- 10:30 is positive on NQ (12 trades) and S&P (18 trades) since 2019 but negative in 2013-18 on both. Too few trades to
  use. 09:30 and 09:45 also have under 10 NQ trades since 2019.
- After-hours earnings (16:15-16:45) can't be tested: the CFD data has no bars there after 2017.
- Volume (Dukascopy tick volume, a proxy for futures volume), cut at the 2019-22 median: for event-bar volume, trigger-bar
  volume vs its slot, and trigger/event volume, the NQ half that was better in 2019-22 was worse from Apr 2024. Rejected.
- Correction 2026-12-13: the first run closed 14:00 trades at 16:30 instead of 15:55 and charged S&P trades the NQ cost.
  Both fixed; the verdict did not change.

### Vol breakout: prop account vs own money (2019 - Nov 2026)
[vb_funded.py](vb_funded.py) / [vb_funded.txt](vb_funded.txt), chart [vb_funded_vs_own.png](vb_funded_vs_own.png). Same Lucid Flex 50K rules as the event-fade study.
Chosen version: branch settings, no narrow filter, no entries after 10:30 (own money 1 MNQ +$23.2k, $2.9k/yr, max DD $2.5k; 2013-18 +$464).
- Own money 3 MNQ: +$69.5k, max DD $7.4k (2019-21 flat to down for ~2 years).
- Lucid eval 2 / funded 1 MNQ: +$15.7k net (fees $1.2k); eval 3 / funded 3: +$28.8k (fees $3.2k, 11 funded accounts blown).
- Random 12-month start on Lucid (eval 3 / funded 1): median +$577, 33% of starts lose money.
- Grid pick (hindsight) looks better everywhere (Lucid 4/3 +$33k, own 1 MNQ max DD $1.8k), but it was chosen knowing the answer.
- 2026-12-09: TradingView script v3 defaults = branch settings, filter off, last entry 10:30. Deep backtest Jan 2024 - Nov 25 2026: TV 562 trades +$11,732 vs Python 556 trades +$11,758; TV max DD $2,139 (to 9 Dec 2026: 570 trades, +$10,659).
- 2026-12-13: script v6 and a live notify-only TradingView alert (MNQ1! 1m, order fills + alert() calls, no webhook). v6: average range = up to 14 sessions, minimum 8 (a 1m chart loads only ~13); skips a partly loaded first session; adds a "NO ENTRY by the cutoff" message. Latest 8 deep-backtest trades identical to v3 (573 trades to 10 Dec).

## Smoother funded cash: one Lucid account per strategy (2026-12-09)
[vb_smooth.py](vb_smooth.py) / [vb_smooth.txt](vb_smooth.txt), chart [funded_multi_account.png](funded_multi_account.png). Lucid Flex 50K rules as before, 2019 - Nov 2026.
- Equity-curve filter on the breakout (sit out when its equity is below its 40-200 day average): worse on every measure. Dropped.
- Sizing alone barely helps: best is eval 3 / funded 1 (6-month windows up 74%, longest flat 885 days).
- One account per strategy (breakout 3/1, event fade 6/2, Method E 2/2, ORB15 3/3), cash summed:

| Accounts | Net | Longest flat since 2019 | since 2022 | Months with cash (2022+) | Losing 6-mo windows (2022+) |
|---|---|---|---|---|---|
| Breakout only | $14.7k | 885 d | 227 d | 46% | 6% |
| + event fade | $23.7k | 972 d | 155 d | 58% | 2% |
| + Method E | $82.7k | 574 d | 175 d | 64% | 6% |
| + ORB15 (4 accounts) | $119.6k | 594 d | 73 d | 80% | 0% |

- 2019-21 is flat for every strategy, so no mix fixes it; it can happen again.
- ORB15 and Method E also lost money in 2013-18; ORB15 and the breakout are correlated (daily 0.37). Method E needs many evals (81 in 8 years, fees included in net).
