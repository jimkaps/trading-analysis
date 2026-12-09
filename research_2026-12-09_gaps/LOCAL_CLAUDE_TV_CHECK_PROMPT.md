I'd like you to run a TradingView backtest for me in my own logged-in browser (Claude in Chrome), and compare it with a Python backtest.

**Ground rules**
- Use my TradingView in Chrome, which is already logged in. Never ask for my password and never type one.
- Backtest only: don't place orders, connect a broker, create alerts, or change or delete my existing scripts, alerts or layouts. Open a new chart tab or layout for this.
- If anything needs a purchase, an upgrade or a login, stop and tell me.

**1. Get the script**
It's `btc_bbb_vol.pine` in my GitHub repo `jimkaps/trading-analysis`, branch `ccr-19a8fd7f-b16q38`. Raw link:
https://raw.githubusercontent.com/jimkaps/trading-analysis/ccr-19a8fd7f-b16q38/btc_bbb_vol.pine
Copy the whole file. The background is in `FINDINGS_2026-12-09_gaps.md` (section 2) on the same branch.

**2. Add it to a chart**
- New chart: symbol **PHEMEX:BTCUSDT.P**, timeframe **4 hours**, regular candles, UTC time zone.
- Pine Editor → new blank strategy → paste → **Save as "BTC 4h BB-B + VOL"** (a new script; don't overwrite any of mine) → **Add to chart**. If it won't compile, send me the exact error text and line number. Don't rewrite the logic.
- In the strategy's **Properties**, check: initial capital 1000, commission 0.06%, slippage 0, pyramiding 2. Tell me what you see.

**3. Runs** (save each result before changing settings)
- **Run A:** PHEMEX:BTCUSDT.P 4h, inputs at defaults, "Trade from" = **12 Dec 2022**.
- **Run B:** same as A, but VOL "Trailing stop" = **Highest high (Python rebuild)**.
- **Run C:** **BINANCE:BTCUSDT.P** 4h, defaults, "Trade from" = **1 Sep 2020**.
- **Run D:** Run A with **Trade BB-B off** (VOL alone), then with **Trade VOL off** (BB-B alone).

**4. For each run, collect**
- Strategy Tester **Overview**: net profit, trades, % profitable, profit factor, max drawdown, date range.
- **List of trades**: export it as CSV (e.g. `tv_bbbvol_runA.csv`). If export isn't on my plan, screenshot the pages.
- The two numbers in the box at the chart's top right ("Skipped: below lot step", "Skipped: other leg opposite").

**5. Sanity checks** on 3 trades of each leg:
- BB-B: the signal bar is the first 4h close outside the outer band, on the EMA200's side; the blue stop line moves up (long) or down (short) to the middle band at each close.
- VOL: the signal bar has big volume and a big body in the trend direction; the purple stop moves only at 4h closes.
- Entries are at the open of the bar after the signal.

**6. Compare with the Python results** ($1,000, compounding):

| Run | End balance | Trades BB-B / VOL | Avg R BB-B / VOL |
|---|---|---|---|
| A (Phemex, VOL close trail) | $3,233 | 140 / 108 | +0.96 / +0.58 |
| B (Phemex, VOL highest-high trail) | $2,671 | 140 / 130 | +0.96 / +0.21 |
| C (Binance, Sep 2020 – Oct 2026) | $3,886 | 215 / 186 | +0.77 / +0.36 |

Python ends on 21 Nov 2026 (A, B) and 31 Oct 2026 (C), so compare over the same dates. Small differences are normal (TradingView's own price feed, its intrabar fill assumptions). Big ones, like missing trades or 20%+ off, point to a bug, so list the first few dates that differ.

**7. Report back**
- A table with one row per run: dates, trades, net $, win %, profit factor, max drawdown, the two skip counts.
- Whether TradingView agrees with Python, and anything that looks like a script bug.
- Put the CSVs and screenshots in one folder, e.g. `Downloads/bbbvol_tv_check/`, so I can send them to my cloud session for a trade-by-trade match against `research_2026-12-09_gaps/bbb_vol_4h_trades_phemex.csv`.
