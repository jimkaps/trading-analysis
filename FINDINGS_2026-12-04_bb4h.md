# Findings, 3–4 Dec 2026: BB breakout parameter search, BB-B 4h, and running it with SFP+VOL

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
