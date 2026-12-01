# Findings, 1 Dec 2026: which IBS method is best, and the app rule at its real 15:50 decision time

**Verdict: keep the app rule.** It is the best overall IBS method: at the real 15:50 decision time on
Nasdaq-100 data for 2013–26, it makes about the same money as the best alternatives (£182 a year at
£2,000 a trade) with the smallest drawdown (−£180), 13 of 14 years positive, and the least time in the
market. No published IBS rule beat it on risk-adjusted return over 2013–26.

Work done in the kernel repo session that built **ibs-trader** (`jimkaps/android_kernel_samsung_crespo`,
branch `ccr-3c4dd6ba-sxhvbp`, folder `ibs-trader/`). That is a Trading 212 IBS bot and backtester whose
default rule is the app rule. Its signal matches the Android app's own test fixture (same IBS today,
IBS yesterday and RSI(2)). Scripts here: `ibs_method_compare.py` (results in
`ibs_method_compare_results.txt`) and `ibs_bot_validate.py`.

## Setup (same for every method)

- Long only, £2,000 per trade, no compounding.
- Trading 212 US Tech 100 CFD costs (`references/backtest-standards.md`): 0.02% a round trip,
  6.5%/yr overnight fee per calendar night held, and 0.5% FX on each trade's P&L.
- Data A: QQQ daily from Yahoo, decide and fill at the 16:00 close (as in `research/ibs_v2`).
- Data B: Nasdaq-100 1-minute bars from Dukascopy (`fetch_data.py`). Decide and fill at **15:50 New York**,
  using that day's high, low and last price at 15:50, like the app. Yesterday's IBS and the RSI history use
  full official bars. Half days are handled with the exchange calendar.
- Score = £ a year per £1,000 of worst drawdown (as in the trend findings). Higher is better.

## 1. Seven IBS methods at 15:50, Jun 2013 – Nov 2026 (Nasdaq-100 1-minute)

| Method | Trades/yr | Win % | Net per trade | t | £/yr | Worst drop | Score | Years up | In market |
|---|---|---|---|---|---|---|---|---|---|
| **App rule** (2 days IBS < 0.3, or IBS < 0.1, or RSI(2) < 10; no Fridays; sell next close unless it fires again) | 26 | 66% | 0.35% | 3.9 | **£182** | **−£180** | **1,013** | 13/14 | 14% |
| Old app rule (no RSI(2), Fridays allowed) | 25 | 64% | 0.30% | 3.1 | £151 | −£287 | 526 | 11/14 | 13% |
| IBS < 0.2, sell next close | 36 | 58% | 0.14% | 1.7 | £96 | −£558 | 173 | 10/14 | 17% |
| Textbook: IBS < 0.2, sell when IBS > 0.8 or close > yesterday's high | 30 | 67% | 0.31% | 3.4 | £187 | −£271 | 688 | 12/14 | 30% |
| Textbook, sell only when IBS > 0.8 | 29 | 65% | 0.31% | 3.0 | £177 | −£351 | 503 | 10/14 | 34% |
| Band rule: IBS < 0.3 and close < 10-day high − 2.5 × 25-day average range; sell when close > yesterday's high | 13 | 69% | 0.72% | 4.6 | £192 | −£337 | 571 | 13/14 | 18% |
| RSI(2) < 10 alone, sell next close | 13 | 71% | 0.39% | 3.4 | £102 | −£392 | 259 | 11/14 | 9% |

## 2. Score by period

| Method | QQQ close 2001–14 | QQQ close 2015–26 | 15:50, 2013–19 | 15:50, 2020–26 |
|---|---|---|---|---|
| **App rule** | **818** | 868 | 742 | **1,369** |
| Old app rule | 543 | 705 | 307 | 1,108 |
| IBS < 0.2, next close | 310 | 568 | 395 | 188 |
| Textbook (IBS > 0.8 or close > prev high) | 235 | **1,324** | 731 | 886 |
| Textbook, IBS > 0.8 only | 253 | 1,140 | **798** | 596 |
| Band rule | 510 | 661 | 762 | 849 |
| RSI(2) < 10 alone | 487 | 358 | 126 | 718 |

- **The app rule is first or close to first everywhere.** It has the smallest drawdown in most periods and
  half the time in the market of the textbook rules, so it pays less overnight fee and carries less gap risk.
- **The one place it lost:** on QQQ daily data for 2015–26, filling at the 16:00 close, the textbook rule did
  better (£279/yr, worst drop −£211, vs £204 / −£235). At the real 15:50 decision time over 2020–26 the
  order reverses (app £229/yr, −£167; textbook £241/yr, −£271). The textbook rule's exits ("close above
  yesterday's high") depend on the closing print, which the app never sees.
- **The band rule** makes the most per trade (0.72%) on half as many trades. Its total is similar to the app
  rule's, with nearly twice the drawdown.
- This agrees with `research/ibs_v2`: 13 tweaks to the app rule (sizing, exits, Friday entries, shorts, extra
  entries) did not beat it in both periods.

## 3. The app rule at 15:50 vs 16:00, and the luck test

| Nasdaq-100 1-minute, Jun 2013 – Nov 2026, £2,000 a trade | Decide at 15:50 (real) | Decide at 16:00 close |
|---|---|---|
| Trades | 354 (26/yr) | 361 |
| Win % | 66% | 66% |
| Net per trade | 0.35% (t = 3.9) | 0.36% (t = 3.7) |
| £ a year | **£182** | £195 |
| Worst drawdown | −£180 | −£200 |
| Years positive | 13 of 14 (2026 −£50) | 14 of 14 |

- By year at 15:50: 2013 £40, 2014 £203, 2015 £35, 2016 £12, 2017 £223, 2018 £162, 2019 £203, 2020 £387,
  2021 £41, 2022 £562, 2023 £224, 2024 £61, 2025 £355, 2026 −£50.
- **Luck benchmark:** 2,000 sets of random non-Friday entry days, each with the same number of trades and
  holding periods, averaged 0.02% a trade (95th percentile 0.14%). The rule made 0.35%; no random set matched it.
- **Out of sample:** the rule was picked on 2001–14. At 15:50, 2015–26 gives 0.35% a trade, t = 3.6,
  £188/yr, worst drop −£180, 11 of 12 years positive.
- **ibs-trader reproduces the earlier QQQ numbers:** 2001–14 £208/yr, worst drop −£255 (`research/ibs_v2`:
  £208 / −£255). 2010–26 £177/yr, −£235 (handoff brief: £184 / −£235).
- **Difference from the 1 Dec note:** that note says 15:50 timing cut profit per trade from 0.39% to 0.32%,
  with 3 losing years. Here the cut is smaller (£195 → £182 a year), with one losing year. The script
  behind the note isn't in any repo, so the two can't be compared line by line.

## Caveats

- Seven methods were compared, all standard published rules, with no settings tuned here. The app rule was
  designed on 2001–14 QQQ data, which flatters it in that column; the later columns are the fair test.
- Nasdaq-100 index prices (Dukascopy) and QQQ stand in for the CFD. Three days in 2024 (16 and 29 Apr,
  1 May) failed to download and are missing from data B.
- Fills are assumed at the 15:50 price, plus the cost model. Compare real fills from the first 30 trades
  (the IBS Assistant logs them) with the backtest.

## About ibs-trader (what it is and isn't)

- It runs the app rule on a schedule (exchange calendar, 10 minutes before the close). It sizes like the
  app: units = £ exposure × GBPUSD ÷ US Tech 100 level, rounded to 0.01.
- **It can't place CFD orders:** Trading 212's API only covers Invest and Stocks ISA accounts. For the CFD,
  its `manual` mode writes the instruction, and you place it. The IBS Assistant app does the same and more
  (fill and fee logging, the £500 trial, exit reminders), so keep using the app for the CFD account.
- Its `trading212` mode automates an Invest/ISA account through the API. In a GBP account the 0.15% FX fee
  each way removes the edge (see `references/results.md`).
- Its backtester (`ibs-trader backtest --minute-data ndx_1m.parquet`) is the decision-time backtest used
  here, which follows backtest standard #1.
