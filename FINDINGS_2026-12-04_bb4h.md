# Findings, 3–4 Dec 2026: BB breakout parameter search, BB-B 4h, and running it with SFP+VOL

> **Correction (4 Dec 2026): do not drop the SFP leg on these results.** The weak SFP figures come from a Python rebuild, not the live rules. See [the correction](CORRECTION_2026-12-04_sfp.md).

**Bottom line:** a 4-hour version of the BTC Bollinger breakout with an EMA200 trend filter ("BB-B") has a much
smoother equity curve than BB60 and held up out-of-sample. Run alongside SFP+VOL it is nearly uncorrelated (+0.07)
and the pair had the best return per unit of drawdown of anything tested on BTC. The gain is mainly smoothness, not
extra profit (walk-forward), and it depends on a few big trends. **Candidate for a small forward test, not live.**

Scripts: [`research_2026-12_orderflow_bb4h/`](research_2026-12_orderflow_bb4h/README.md) (`bbopt.py`, `bbana.py`,
`bbcheck.py`, `bbperp.py`, `combo.py`, `combo1k.py`, `curves.py`). Full grid: `results/bbopt_spot.csv`.

## BB-B rules (recommended setting)

- BTCUSDT, **4-hour bars**, Bollinger **30, 2.5σ**.
- Entry: the first 4h close outside the band, **only with the EMA200 (4h) trend**: longs above it, shorts below it.
- Order: post-only limit **0.1% better** than the signal price for 15 min; if unfilled, market.
- Stop **1.5 × ATR14 (4h)**, trailed to the **middle band**; **100-bar** time exit (~17 days). One position at a time.
- About 35 trades a year. Risk 1% per trade (leverage capped at 3×).

## The search (`bbopt.py`, `bbana.py`)

- **Grid, 11,520 settings:** timeframe 30/60/120/240 min × length 10–50 × width 2.0–3.5σ × stop 1–3 ATR ×
  exit (mid-band trail / chandelier) × time stop 25/50/100 bars × EMA200 filter on/off × market / limit entry.
- **Data:** Binance spot 1m 2018 – Oct 2026; in-sample 2018–21, out-of-sample 2022 – Oct 2026; 0.12% round trip
  (limit fills 0.08%).
- **Objective:** MAR = R per year ÷ worst drawdown in R (1% risk, not compounded). Picks ranked by a **plateau score**
  (median MAR of the setting and its one-step neighbours), not the single best cell.

| Check | Result |
|---|---|
| Rank correlation in-sample vs out-of-sample MAR (all settings) | +0.80 (plateau score +0.82) |
| Out-of-sample percentile of the top-10 plateau picks | 82–100 (all but one ≥ 96) |
| Out-of-sample percentile of the top-10 raw picks | 45–99 (top two raw picks mediocre) |
| Settings positive out-of-sample | 64% |

**What each parameter does** (median MAR, in-sample | out-of-sample):

| Parameter | Finding |
|---|---|
| Timeframe | 30m −0.01 \| −0.16; 60m 0.92 \| 0.08; 120m 1.53 \| 0.38; **240m 1.49 \| 0.81** |
| Exit | **mid-band 1.99 \| 0.56**; chandelier 0.19 \| −0.06 |
| Length | 10 bad; 30–40 best |
| Stop | 1 ATR worst on average; 1.5–3 ATR better |
| EMA200 filter, limit entry | small, consistent gains |
| Band width | barely matters between 2.25 and 3.5σ |

On 4h with mid-band exit, EMA200 and limit entry, almost every length 20–50 × width 2.0–3.0 cell has out-of-sample
MAR 1.2–2.5 at every stop size (original BB60: 0.8): a broad plateau, not a lucky cell.

## Results

**Spot, R per year at 1% risk (1R = 1% of the account):**

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026* | Trades/yr | Max DD (R) 2022–26 | MAR 2022–26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB60 original (60m/20/3.0/1.5, market) | 51.0 | 47.6 | 53.4 | 15.7 | 6.5 | 65.4 | 20.8 | 2.6 | 11.8 | 130 | 27.6 | 0.8 |
| BB60 + limit entry | 41.5 | 47.1 | 49.9 | 18.5 | 11.2 | 73.3 | 28.6 | 5.0 | 13.9 | 130 | 23.6 | 1.2 |
| A 240/30/2.5/1.0 ATR | 59.7 | 44.4 | 84.4 | 15.8 | 10.0 | 116.3 | 27.5 | −8.2 | 39.6 | 38 | 20.1 | 1.9 |
| **B 240/30/2.5/1.5 ATR** | 42.2 | 31.1 | 58.6 | 9.9 | 9.4 | 74.4 | 18.0 | −1.1 | 21.5 | 36 | 13.7 | 1.8 |
| C 240/40/2.25/3.0 ATR, 50 bars | 19.6 | 25.9 | 25.4 | 8.2 | 6.8 | 35.7 | 16.3 | −3.2 | 15.0 | 34 | 7.0 | 2.1 |

\*2026 to end of October.

**Walk-forward** (each year traded with the top-plateau setting from the previous 3 years): 2021–26 total 99R,
worst drawdown 10.8R. Original BB60 over the same years: 123R with ~27R drawdowns. **The honest gain is a smoother
curve, not more profit.** Every pick was a 4h + EMA200 setting.

**Perp confirmation, $10k, $100 risk per trade, not compounded, 12 Dec 2022 – 31 Oct 2026:**

| | $/yr alone | Worst DD | Corr. with SFP+VOL | With SFP+VOL $/yr | Combined DD |
|---|---|---|---|---|---|
| BB60 original | 2,121 | −3,122 | +0.02 | 4,132 | −2,430 |
| **BB-B** | **3,010** | **−1,113** | **+0.07** | **5,021** | **−1,512** |
| A | 4,285 | −2,007 | +0.06 | 6,295 | −1,658 |
| C | 1,576 | −721 | +0.14 | 3,587 | −1,063 |

## Running BB-B with SFP+VOL on $1,000 (`combo1k.py`, `curves.py`)

**Method fix:** the TradingView SFP+VOL export compounds (average loss grew from $39 in 2023 to $60 in 2026 on its
$10k), so each trade was converted to % of TradingView's equity at the time and replayed with BB-B (1% risk) on one
balance in date order. Cross-check: not compounded, combined profit = sum of the parts ($602 + $1,170 = $1,772).

**$1,000, compounding, 12 Dec 2022 – 31 Oct 2026:**

| | End | Per year | Worst DD | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|---|---|---|
| SFP+VOL alone | $1,782 | 16% | −$78 (5.0%) | +239 | +190 | +82 | +266 |
| BB-B alone | $2,746 | 30% | −$213 (10.7%) | +843 | +288 | −41 | +660 |
| **Both, one account, full size** | **$4,893** | **50%** | −$378 (13.9%) | +1,286 | +762 | +113 | +1,732 |
| Both, $500 / $500 | $2,309 | 24% | −$113 (7.2%) | +546 | +249 | +37 | +477 |
| SFP+VOL + BB60 original | $3,412 | 37% | −$700 (21.3%) | +918 | +670 | +345 | +434 |

Chart: [`research_2026-12_orderflow_bb4h/equity_curves_1000.png`](research_2026-12_orderflow_bb4h/equity_curves_1000.png).

**Running them together (rebuilt trades, Sep 2020 – Oct 2026):** BB60 is in a trade 17% of the time, SFP/VOL 53%,
both 10%; when both are open they point the same way 73% of the time and opposite 27%. Use **separate sub-accounts or
hedge mode**. Combined notional averages 0.6× equity, 99th percentile 2.75×.

## Caveats

- 2023 made about half of BB-B's profit; 2025 was flat to negative for every 4h version. BB-B alone went sideways
  from early 2024 to mid-2026; one Sep 2026 trade made +31% of the account (without it BB-B alone ends ≈ $2,100).
- A, B and C were picked after seeing the 2022–26 neighbourhood map, so their exact out-of-sample numbers are a
  little flattering; the walk-forward is the clean test.
- ~35 trades a year: live results will be noisy for a long time.
- BB-B is a Python rebuild on Binance data; the SFP+VOL figures are the TradingView backtest (one live trade).
- At $1,000, 1% risk = $10 and a BB-B position ≈ 0.003–0.005 BTC; at 0.5% risk ≈ 0.002 BTC. If the size step is
  0.001 BTC, rounding moves each trade's risk 20–50% off target.

## Suggested plan (discussed 4 Dec, not decided)

1. Write the BB-B Pine script and check it on BINANCE:BTCUSDT 4h (≈ 35 trades a year, figures above).
2. Forward-test on a separate Phemex sub-account / hedge mode at 0.5% risk next to SFP+VOL; log every fill.
3. Review after 6 months or 20+ trades: in line → 1% risk; negative over 6 months → stop; flat → give it longer
   (gains come in bursts).

## Merging SFP+VOL and BB-B into ONE strategy (`merge.py`, `merge_check.py`)

Rebuilt SFP and VOL (`execution/strategies.py` rules; the TradingView export has no entry times or sides, so it
can't be merged) plus BB-B. $1,000, 1% risk per trade, compounding, Binance perp, Sep 2020 – Oct 2026.

| Variant | Trades | Avg R | End | Per year | Worst DD | Return ÷ DD |
|---|---|---|---|---|---|---|
| 1. Side by side (two positions) | 781 | +0.24 | $5,197 | 30.7% | 19.4% | 1.58 |
| SFP+VOL alone (rebuilt) | 564 | +0.06 | $1,364 | 5.2% | 17.7% | 0.29 |
| BB-B alone | 217 | +0.70 | $3,812 | 24.2% | 10.7% | 2.27 |
| 2. One position, first signal wins | 591 | +0.21 | $2,862 | 18.6% | 28.1% | 0.66 |
| 3. One position, opposite signal reverses | 665 | +0.11 | $1,948 | 11.4% | 26.9% | 0.43 |
| 4a. Side by side, BB-B only if EMA50/200 agrees | 719 | +0.20 | $3,617 | 23.2% | 18.1% | 1.28 |
| 4b. Side by side, SFP/VOL only on BB-B's side of the 4h mid band | 449 | +0.44 | $5,836 | 33.1% | 13.8% | 2.39 |
| 4c. One position, both filters | 257 | +0.29 | $1,989 | 11.8% | 11.5% | 1.03 |
| 4d. One position, only if the other fired the same way in the last 24 h | 128 | +0.53 | $1,887 | 10.9% | 7.0% | 1.56 |

- **Merging into one position is worse.** Frequent, weak SFP signals take the slot and block BB-B (100 BB-B trades
  instead of 217); reversing on opposite signals is worse still.
- **4b is really "drop the SFP leg".** SFP longs come after a sweep of the low, so price is almost always below the
  mid band: the filter removed 377 of 398 SFP trades and kept 218 of 231 VOL trades. The skipped signals averaged
  −0.006R (negative every year 2022–26). The rebuilt SFP leg averaged +0.01R and lost in 2024–26; VOL made +0.19R.
- Caveat: the rebuild is an approximation (108 trades/yr vs 75 in the TradingView export). The real bot's SFP leg
  may differ. Next step: export the TradingView "BTC 4h SFP+VOL" trade list **with signal names** (SFP / VOL) and
  check the SFP leg on its own; if it is flat there too, BB-B + VOL is the better pair.

## BB-B + VOL without SFP, $1,000 (`bbvol.py`)

Rebuilt VOL (no SFP) and BB-B, 1% risk per trade, compounding, Binance perp. **SFP was dropped after seeing the merge
results, so treat this as a hypothesis to confirm with the TradingView trade list split by signal.**

| | Sep 2020 – Oct 2026: end | Per year | Worst DD | Dec 2022 – Oct 2026: end | Per year | Worst DD |
|---|---|---|---|---|---|---|
| VOL alone | $1,522 | 7.0% | 6.0% | $1,534 | 11.6% | 5.5% |
| BB-B alone | $3,812 | 24.2% | 10.7% | $2,746 | 29.7% | 10.7% |
| **BB-B + VOL, one account** | **$5,800** | **33.0%** | **13.8%** | **$4,212** | **44.8%** | **13.8%** |
| BB-B + VOL, $500 / $500 | $2,522 | 16.2% | 7.1% | $2,138 | 21.6% | 7.1% |
| BB-B + SFP + VOL, one account (rebuilt) | $5,197 | 30.6% | 19.4% | $3,424 | 37.2% | 19.4% |

- BB-B + VOL by year (one account): 2020 +$210 · 2021 +$58 · 2022 +$125 · 2023 +$1,807 · 2024 +$824 · **2025 +$257** ·
  2026 +$1,520. Positive every year; with SFP, 2025 was −$254.
- VOL: 231 trades, +0.19R; lost in 2021 (−0.22R), positive every other year.
- Daily-return correlation BB-B vs VOL ≈ 0.00 (weekly +0.13), but 156 of 231 VOL trades overlap a BB-B trade, almost
  all in the same direction: when both are open the account carries ~2% risk on one direction.
- Chart: `research_2026-12_orderflow_bb4h/bbvol_curves_1000.png`.

## Optimising BB-B + VOL for a smooth, scalable curve (`smooth_grid.py` → `smooth_final.py`)

Goal: settings for both legs (and the risk split) that give the smoothest combined curve. Settings judged on
Sep 2020 – Jun 2023, checked on Jul 2023 – Oct 2026. Smoothness = Sharpe of daily account returns, plus Ulcer index,
R² of log equity, % positive months. From step 3 on, open trades are **marked to market daily** (this raises the
worst drawdown of BB-B + VOL from 13.8% to 17.7%; earlier tables counted P&L only at exit).

1. **Picking the smoothest single settings is curve-fitting.** 450 BB and 288 VOL settings
   (2h/4h, length/width/trend/stop; volume multiple/body/trend/trail). Rank correlation of Sharpe in vs out of sample:
   BB −0.16, VOL +0.08. The top-10 plateau picks of each landed at the **27th percentile** out of sample.
   648 BB × VOL × risk-split combinations: rank correlation −0.10. The best in-sample combination (Sharpe 2.2) fell to
   0.3–0.9 out of sample; the existing pair (BB-B 4h 30/2.5/EMA200/1.5 ATR + VOL 2×/0.8/EMA50-200/2.5 ATR) kept 1.33.
2. **Averaging neighbouring settings (ensembles)** smooths in-sample (BB core 36 settings: DD 6.6% vs 9.9%) but was
   not better out of sample (Sharpe 1.03 vs 1.14; wide 300-setting ensemble 0.73). Worth it only as insurance.
3. **Risk rules on the existing pair:** halving a trade that stacks on the other leg's same-direction trade cut return
   and drawdown together (Sharpe out 1.33 → 1.25). Volatility targeting: mixed (30-day worse drawdown, 90-day ≈ same).
   Drawdown brakes (half size below −5% / −10%) hurt in both periods.
4. **Shorts at half size helped in both periods.** Shorts carry almost no edge (BB-B +0.08R, VOL +0.04R; longs +1.25R
   and +0.34R) but paid in the 2022 bear (BB-B +10R), so they are kept small as a hedge, not removed.

| BB-B + VOL, marked to market | Sharpe in | Sharpe out | DD in | DD out | Per yr out |
|---|---|---|---|---|---|
| Shorts full size (before) | 1.44 | 1.33 | 12.2% | 17.7% | 36.3% |
| **Shorts half size** | **1.52** | **1.48** | **8.9%** | **14.4%** | **36.9%** |
| No shorts | 1.48 | 1.54 | 11.4% | 11.3% | 36.8% |

**Recommended:** keep both legs' current settings; risk 1 unit on longs and ½ unit on shorts. Sep 2020 – Oct 2026, $1,000:
$5,822 (33.1%/yr, worst DD 14.4%, worst month −4.5%, worst quarter −5.3%; by year +28% · −1% · +3% · +129% · +33% · +10% · +34%).
Before: $6,011 (33.8%/yr, DD 17.7%, worst month −6.2%).

Scaling (risk per long trade; shorts get half; compounding, marked to market):

| Risk per trade | $1,000 → | Per year | Worst DD | Worst month |
|---|---|---|---|---|
| 0.5% | $2,488 | 15.9% | 7.3% | −2.3% |
| 0.75% | $3,835 | 24.4% | 10.9% | −3.4% |
| 1.0% | $5,822 | 33.1% | 14.4% | −4.5% |
| 1.25% | $8,713 | 42.1% | 17.8% | −5.6% |
| 1.5% | $12,857 | 51.3% | 21.1% | −6.6% |
| 2.0% | $26,877 | 70.5% | 27.6% | −8.8% |

- Drawdown scales roughly linearly with risk: pick the risk from the drawdown you can sit through, and expect live
  drawdowns worse than the backtest's (plan for ~1.5×).
- The curve is a trend-follower's: only ~54% of months are up, and 2023 alone made most of the money. Flat years
  (2021, 2022) are normal and no parameter choice removed them without curve-fitting.
- The half-size-shorts rule was found after looking at per-direction results over the whole period; it helps in both
  halves, but treat it as likely, not proven.
- Charts: `research_2026-12_orderflow_bb4h/smooth_curves_1000.png` (before vs half-size shorts) and `smooth_risk_levels_1000.png` (each risk level; 0.75% suggested for a $1,000 account wanting a smooth curve).
