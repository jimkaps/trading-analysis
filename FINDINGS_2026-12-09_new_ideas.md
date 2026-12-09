# Five untested ideas, each run as a full grid search (9 Dec 2026)

**Verdict: none of the five is worth trading. All five are closed.** Four fail outright. The month-end rebalancing
signal is real on the S&P 500, but it is weak on the Nasdaq-100. On the follow-up check, about half its profit came
on days the IBS app rule already holds. On IBS-free days it makes only £130–210 a year per £10k (section 2b).

Scripts and full grids: [`research_2026-12-09_new_ideas/`](research_2026-12-09_new_ideas/). About 17,000 grid
cells were run in all (1,152 + 3,000 + 960 + 320 + 11,520), plus about 600 luck runs of the whole grid. Results
were picked on an early period and checked on a later one. Costs are realistic.

| # | Idea | Grid | Best early-period pick, checked on later data | Luck test | Verdict |
|---|---|---|---|---|---|
| 1 | Crypto momentum: hold the coins that rose most over the last weeks/months (≈ 700 coins, delisted included) | 1,152 | Long-only: Sharpe 1.98 (2018–21) → **−0.18 (2022–26)**, CAGR −29%, drawdown −89%. 95% of settings made money in 2018–21, **1% in 2022–26** | Picks beat random coins in 2018–21, not after | **Rejected.** Holding BTC above its 100-day average did better (2022–26: +20%/yr, drawdown −37%) |
| 2 | Month-end fund rebalancing: buy stocks into month-end when they lagged bonds that month, sell when they led | 1,500 per index | Nasdaq-100: t 2.2 → 1.7 / 1.2. Best "lagged" window on the S&P 500: +1.15% / +0.88% / +0.93% a trade (t 3.8 / 1.4 / 2.7) | Nasdaq grid: no better than shuffled signals (72% as good). Fixed S&P test: p < 0.001 | **Real on the S&P 500 only, but IBS already captures most of it** (section 2b). Closed |
| 3 | Options-expiry week (3rd Friday; quarterly "triple witching") | 480 per index | Nasdaq-100: t 3.7 → **0.2** (2006–15) / 1.9 (2016–26). S&P 500: t 3.8 → 0.4 / 0.6 | Later results no better than random calendar dates (these are just long trades riding the market's rise) | **Rejected.** "Short the week after triple witching": t −0.5 / 0.0 / −0.9 |
| 4 | BTC "CME gap fill" (Dec 2017 – May 2026, the last month before CME went 24/7) | 320 | Best pick t 1.3 → 1.7 on 11 trades. **Every fade setting lost in 2022–26** | Best early pick worse than 94% of placebo windows | **Rejected.** Gaps do fill more often (70% vs 57% in a week), but trading the fill loses after costs |
| 5 | ETH/BTC ratio mean reversion, and the opposite (ride the ratio's trend); 14 more coin/BTC pairs | 768 per pair | Mean reversion: 1% of settings positive in 2017–21, 3% in 2022–26. Trend: t 3.6 → **−1.5** | Best pick inside the top 6% of random-walk copies, then lost | **Rejected.** The pick worked on 1 of 14 other pairs |

Don't re-test these with other settings. The grids above already cover the usual ranges.

## How each test was run

- **Pick, then check.** Every cell ran on the whole history. The headline is the cell with the best early-period
  t-stat, then its later numbers. The grids also show:
  - the share of all cells that made money in each period;
  - whether good early cells stayed good (rank correlation);
  - the mean later result of the top 10 early cells.
- **Luck.** The whole grid was re-run on placebo data, and the real best cell was compared with the placebo
  best cells:
  - month-end: signals shuffled between months;
  - opex: each month's expiry date moved to a random day;
  - CME: the same 49-hour window shifted into the week;
  - crypto momentum: random coins instead of the top-ranked;
  - ETH/BTC: random-walk copies of the ratio.
- **Costs.**
  - Index ideas: Trading 212 CFD costs (0.03% a round trip, overnight financing, 0.5% FX on P&L).
  - Crypto: 0.15% per unit of turnover (momentum); 0.10% a round trip (CME gap); two perp legs, 0.32–0.38%
    (ratio trades).
- **No look-ahead.** The month-end signal uses closes up to the day before entry. Crypto coins are ranked
  on data up to the rebalance close.

## 1. Crypto momentum (`crypto_momentum.py`)

- **Universe.** Every Binance spot USDT coin ever listed: 691 coin histories, including LUNA, FTT and other
  delisted coins. A coin that was delisted and relisted counts as a new coin from the relisting.
  - At each rebalance, only the top 20 or 50 by 30-day volume can be picked.
  - Only 12 coins qualified in mid-2018, 320 in 2022 and 413 in 2026.
- **Grid.** Lookback 7–180 days, skip 0/7 days, hold the top 3/5/10, rebalance weekly or monthly, BTC trend
  filter (none or the 50/100/200-day average), long-only or long-short.

| | 2018–21 | 2022 – Nov 2026 |
|---|---|---|
| Best long-only pick (top 10 of 50, 14-day lookback, weekly, BTC > 50-day avg) | CAGR +211%, Sharpe 1.98, DD −49% | **CAGR −29%, Sharpe −0.18, DD −89%** |
| Share of long-only cells making money | 95% | **1%** |
| Best long-short pick (top/bottom 5 of 20, 14-day, weekly) | CAGR +37%, Sharpe 0.96 | CAGR +10%, Sharpe 0.46 (t 1.0); 17% of cells positive |
| BTC buy & hold | CAGR +36%, DD −81% | +5%, DD −67% |
| BTC while above its 100-day average | +56%, DD −60% | **+20%, DD −37%** |

- **What happened.** Momentum between coins worked in the 2018–21 bull market and broke in 2022–26. In that
  period most alt coins lost against BTC, and buying last month's winners meant buying tops.
- **Random coins.** The top-ranked picks beat random coins in 2018–21 (for 6 of the top 10 cells, at most 4% of
  random runs did as well). After that they were ordinary or worse.
- **What to do instead.** Your BTC trend exposure (SFP+VOL, BB-B) already covers the part that works.

## 2. Month-end rebalancing (`month_end_rebalance.py`, `month_end_check.py`)

- **Signal.** Stocks' month-to-date total return minus long Treasuries' (VFINX vs VUSTX, 1986–2026). If
  stocks lagged, go long; if they led, go short or stay flat.
- **Grid.** Entry 1–8 days before month-end, exit 3 days before to 3 days after, thresholds 0–5%, long /
  short / both, all months or quarter-ends only.
- **Grid result (Nasdaq-100).** The best early cell scored t 2.2, below the median shuffled signal (2.6).
  On the full grid the signal looks like luck.
- **Targeted check.** The published effect is about stocks in general. So the next check compared "long when
  stocks lagged" with "long when stocks led", on every window:

| Long from 4 days before month-end to 2 days after, net a trade | 1986–2005 | 2006–15 | 2016–26 |
|---|---|---|---|
| S&P 500, stocks lagged bonds (≈ 4 months a year) | **+1.15% (t 3.8)** | +0.88% (t 1.4) | **+0.93% (t 2.7)** |
| S&P 500, stocks led bonds | +0.16% | +0.19% | +0.11% |
| S&P 500, every month | +0.52% | +0.44% | +0.38% |
| Nasdaq-100, stocks lagged | +1.14% (t 1.9) | +0.86% (t 1.3) | +0.83% (t 1.6) |
| Nasdaq-100, stocks led | +0.30% | +0.37% | +0.42% |

- **Nearby windows.** Across 50 entry/exit windows, "lagged" beat "led" on the S&P 500 in 76% / 76% / 100%
  of windows (median t 1.2 / 1.0 / 1.9). On the Nasdaq-100 it was 50% / 66% / 92% (median t 0.0 / 0.4 / 1.0).
- **Shuffle test of that one comparison.** S&P p < 0.001; Nasdaq p = 0.03.
- **Rebalancing or a bounce?** Mostly this is the same as "stocks fell this month": the two flags agree in
  all but 79 of 486 months. In those 79 months, the result points weakly to rebalancing. On the S&P 500,
  "stocks down but beat bonds" made −0.04% a trade vs +0.51% otherwise (t −1.7).
- **Caveats.**
  - The window was chosen after seeing the grid, though the nearby windows say the effect is broad.
  - It is S&P 500, not your US Tech 100 CFD.
  - About 4 trades a year, so a forward test takes years.
  - Money: about £430 a year per £10k at 1×, vs about £900–1,050 per £10k for the IBS app rule.

## 2b. Overlap with the IBS app rule (`month_end_ibs_overlap.py`)

- **Setup.** The IBS app rule was rebuilt on daily QQQ bars (decided at the close, not 15:50, so slightly
  optimistic) and compared day by day with the fixed month-end rule.
- **Days in common.** IBS holds on 19% of the month-end days, about its usual 16%. So the two rarely trade the
  same day.
- **But the profit sits on those shared days.** Inside the month-end windows, IBS made +0.60% a day vs +0.21%
  elsewhere. On IBS-free days the month-end rule made only:

| Per £10k, CFD costs | 1999–2012 | 2013–2026 |
|---|---|---|
| IBS alone (Nasdaq-100) | £1,052/yr, Sharpe 0.63, DD −£2,582 | £1,067/yr, Sharpe 1.05, DD −£1,154 |
| Month-end alone (S&P 500) | £432/yr, Sharpe 0.46 | £362/yr, Sharpe 0.61 |
| Month-end on IBS-free days only | £212/yr, Sharpe 0.27 | £130/yr, Sharpe 0.25 |
| IBS + month-end on IBS-free days | £1,264/yr, Sharpe 0.69 | £1,197/yr, Sharpe 1.05 |
| IBS + month-end (both, up to 2× on shared days) | £1,484/yr, Sharpe 0.71 | £1,429/yr, Sharpe 1.14 |

- **On the Nasdaq-100** the month-end rule loses on IBS-free days in 1999–2012 (−£155/yr), with a −£6k
  drawdown.
- **Verdict.** It doesn't add enough to run a second rule. Running both mostly means more size on days IBS is
  already in, and the plan already says to size IBS up in steps. **Closed.** Don't turn it into an IBS filter
  either: IBS filters were tested and rejected (`references/results.md` §2).

## 3. Options-expiry week (`opex.py`)

- **Grid.** Enter 10 days before to 5 days after the third Friday, hold 1–10 days, long or short; all months,
  quarterly only, or the other months.
- **Results.**
  - Best Nasdaq-100 cell: long 7 days before expiry for 5 days, non-quarterly months. t 3.7 in 1986–2005,
    better than 96% of random calendars. Then t 0.2 in 2006–15 and 1.9 in 2016–26.
  - Random calendars' best picks also score t 0.4 / 1.1 later, just from being long a rising market.
  - S&P 500 best: t 3.8 → 0.4 / 0.6.
  - Only 40% of Nasdaq cells and 30% of S&P cells made money even in the early period.
- **The folk rule** "short the week after triple witching": t −0.5 / 0.0 / −0.9 on the Nasdaq-100.

## 4. BTC CME gap (`cme_gap.py`)

- **Gap measure.** BTC spot (Binance, 1-hour bars) at the CME Friday close (16:00 Chicago) vs the Sunday
  reopen (17:00 Chicago). 441 weekends, Dec 2017 – May 2026.
  - CME has traded crypto futures 24/7 since about 29 May 2026, so there are no new gaps.
  - The median gap is 1.2%; 56% of weekends had a gap of 1% or more.
- **The folk claim, partly true.**
  - 70% of 1%+ gaps were revisited within a week, vs 57% for the same-sized move over a midweek 49-hour window.
  - A likely reason: weekends are quieter than weekdays, so a weekend move is small next to the following
    week's swings. That is a guess; it wasn't tested.
- **Trading it.**
  - Fading the gap (target the Friday close; stops of 0.5–2× the gap or none; exits after 12–120 hours):
    41% of cells positive in 2018–21 and **none in 2022–26**.
  - Following the gap flipped the other way (12% → 100%). So the direction changed between periods, and
    there is no stable edge.
  - The best early pick (t 1.3) was worse than 94% of placebo windows.

## 5. ETH/BTC and coin/BTC ratios (`ratio_reversion.py`)

- **Grid.** Z-score of the log ratio over 20–200 bars, on 4h or daily bars. Enter at ±1.5 to 3, exit at
  0 / 0.5 / 1 or after 6–90 bars. Mean reversion, or the opposite (follow the move).
- **Mean reversion** lost in 99% of cells in 2017–21 and 97% in 2022–26. ETH/BTC trends; it doesn't revert.
  This matches the ETF pairs result of 6 Dec.
- **Following the move** worked in 2017–21: 93% of cells positive, best t 3.6. It faded in 2022–26: 41%
  positive, median t −0.2, and the best pick went to t −1.5. The pick made money in 2022–26 on only 1 of 14
  other coin/BTC pairs (ADA, AVAX, BCH, BNB, DOGE, DOT, EOS, ETC, LINK, LTC, SOL, TRX, XLM, XRP).

## Not tested on purpose, and why

So the next search doesn't start here either:

- **NR7 / NR4 / inside-bar breakouts.** Volatility-contraction breakouts are already covered: Bollinger
  breakouts and squeezes (11,520-setting grid, BB60, BB-B) and The Strat's inside bars (2-1-2, 3-1-2) in the
  pattern searches.
- **Funding / basis carry, weekend effects, hour of day, FOMC / CPI days, turn of month, Halloween, weekdays,
  ETF pairs.** Already tested earlier (README "Already tested" table).
- **Post-earnings drift and other single-stock ideas.** Needs stock-level earnings data that isn't available
  here. Stock momentum/reversal was tested on 6 Dec and lost to holding the market.

## Data (not committed; re-download)

| Data | Script |
|---|---|
| ^NDX, ^GSPC, VFINX, VUSTX, ^IRX daily (Yahoo) | `research_2026-12-09_new_ideas/fetch_yahoo.py OUT_DIR` |
| Every Binance spot USDT coin, daily, delisted included (≈ 63 MB) | `fetch_crypto.py universe OUT_DIR` |
| 15 coin/BTC pairs, 4h | `fetch_crypto.py pairs OUT_DIR` |
| BTCUSDT spot 1h, Aug 2017 – Nov 2026 | `fetch_crypto.py btc1h OUT_DIR` |

Run, for example: `python month_end_rebalance.py YF_DIR results`, `python crypto_momentum.py UNIVERSE_DIR results`.
Every grid is saved as a CSV in `results/`, with the printed summaries in `results/*_output.txt`.

## What this changes

Nothing in the live lineup, and nothing is left open from this study. All five ideas, including month-end
rebalancing after the IBS overlap check, are closed.
