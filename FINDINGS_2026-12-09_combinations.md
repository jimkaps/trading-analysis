# Combinations: indicator pairs, voting, confluence filters on intraday setups, blends (train 2018–22, unseen 2023–26, 9 Dec 2026)

**Verdict:** About 16,000 combinations were tested. Combining methods did not create an edge that the single
methods lacked:
- A combination beat the better of its own two parts in 2023–26 only 14% of the time.
- Filters that improved an intraday setup in training improved it again only half the time (a coin flip) on NQ,
  ES and gold.
- The picks that beat luck on unseen data did so about as often as chance predicts.

The combinations that held up are BTC trend combinations (the live bot's bet) and one possible ORB E filter:
trade only on high-volatility days. Details below. *(Update: the later grid search showed the ORB filter is fragile. Drop it.)*

Same split, costs and luck rules as [FINDINGS_2026-12-09_methods.md](FINDINGS_2026-12-09_methods.md). Scripts:
`split_2018_2023/combo_ind.py`, `combo_levels.py`, `combo_blend.py`; full tables are in `split_2018_2023/results/combo_*`.

## 1. Indicator combinations (3,168 versions)

The building blocks:
- **9 trend filters:** close vs EMA50, EMA200 and SMA100; EMA20/50; MACD > 0; Supertrend; Ichimoku cloud;
  EMA50 with ADX > 20; Donchian 55/20.
- **10 timing signals:** RSI(2) reversion, Stochastic, Bollinger fade, RSI14 > 50, Donchian 20/10, Keltner,
  Heikin-Ashi, MACD signal, EMA 5/20, 3-bar reversal.

The combinations:
- **Trend × timing:** take the signal only with the trend, e.g. buy dips only in an uptrend.
- **Trend × trend:** be in only when both filters agree.
- **Votes:** sign of the sum of the 9 trend filters, or of all 19 blocks.

Each was run long-short and long-only, on 1h, 4h and daily bars, for NQ, ES, gold and BTC.

| Check | Training | Unseen |
|---|---|---|
| Combination beats the better of its two parts | 19% | 14% |
| …of those that beat their parts in training | | 18% did again |
| Median Sharpe: trend × timing / trend × trend / vote | 0.05 / 0.27 / 0.15 | 0.27 / 0.51 / 0.42 (buy & hold: 0.8–1.3) |
| Picks (best per market × timeframe × type × mode) that beat circular-shift luck | 36 of 72 | 5 of 72 (≈ 3.6 by chance) |

Picks that beat luck in both periods:

| Combination | Sharpe train → unseen | Unseen return / worst DD (unleveraged) | Comment |
|---|---|---|---|
| BTC 4h, trend vote ≥ 7 of 9, long-only | 1.14 → 1.04 (luck 95th 0.88) | 28%/yr, −24% (buy & hold −65%) | BTC trend bet |
| BTC 4h, close > SMA100 and EMA50 with ADX > 20, long-only | 1.19 → 0.91 (luck 0.82) | 25%/yr, −30% | BTC trend bet |
| ES 1h, Stochastic dip-buy / rally-sell, only with close vs SMA100 | 0.90 → 0.61 (luck 0.43) | +3.3%/yr, −7% | Small. Weaker on NQ 1h (0.43 → 0.14), negative on gold and BTC. Same idea as IBS |

A fourth pick (BTC 1h RSI(2) with ADX trend) lost 19% a year. It only "beat" luck because the shifted copies
lost even more, so it doesn't count.

## 2. Confluence filters on intraday setups (12,859 versions)

**43 base setups,** one trade a day each, exit at a stop of 0.25 × ADR or the session close:
- level fade and break at PDH, PDL, PDC, mid, pivots, Camarilla, overnight high/low, week high/low and round
  numbers;
- fib 0.382, 0.5 and 0.618 pullbacks;
- VWAP pullback;
- ORB E.

**12 filters,** all known at the entry minute:
- daily EMA20 and EMA50 trend;
- daily RSI14;
- prior close in the upper or lower half of the day's range;
- VWAP side;
- 1-minute EMA100 vs EMA300;
- fib confluence;
- confluence with another level;
- high or low volatility;
- morning or afternoon.

Each setup was run with every single filter and every pair of filters.

| | NQ | ES | Gold | BTC |
|---|---|---|---|---|
| Filters that helped a setup in training and helped again unseen | 50% | 51% | 51% | 71% |
| Top 20 by training t: median t, train → unseen | 2.1 → 1.3 | 2.0 → 0.3 | 1.75 → −0.5 | 3.35 → 0.8 |
| Top 20 with unseen t > 2 | 5 (all ORB E) | 1 | 0 | 0 |
| Rank correlation train / unseen | 0.23 | 0.13 | 0.04 | 0.41 |

- Of the 80 top combinations (20 per market), **4 beat random subsets** of their own setup in 2023–26. That is
  what chance gives.
- **No single filter helped consistently on NQ, ES or gold.** The median change from adding each filter was
  close to zero in both periods, and fib confluence, VWAP side and the intraday EMA did nothing.
- **On BTC, daily trend filters helped in both periods** (daily EMA50: +0.079% a trade in training, +0.055%
  unseen). That is the BTC trend bet again; the setups themselves still lose after costs.
- **Bug caught:** the first gold run showed t ≈ 10 for "overnight low fade". The overnight range ran to 09:30
  while gold's window opens at 03:00, so it used future prices. It was fixed in `combo_levels.py`, and these
  figures are after the fix. `levels.py` was not affected, because it only uses overnight levels on NQ and ES.

### The one filter worth noting: ORB E only on high-volatility days

> **Update, same day (grid search):** this filter did **not** survive a parameter grid. With 18 other ways to define
> "high volatility" (ADR length 5/14/30 vs a 50/100/250-day median), the high-volatility half beat the low-volatility
> half unseen in only 5 of 9 definitions. The best training definition earned the same as no filter in 2023–26
> (0.087% a trade). The result below depends on one exact definition, so **drop it**: see
> [FINDINGS_2026-12-09_grid_search.md](FINDINGS_2026-12-09_grid_search.md).

The filter is: ADR(14) above its 100-day median.

| NQ ORB E | Trades train / unseen | % a trade train (t) | % a trade unseen (t) | Total % train / unseen |
|---|---|---|---|---|
| All days (as live) | 1,284 / 996 | 0.058 (1.6) | 0.087 (2.6) | 74 / 86 |
| **High-volatility days** | 659 / 484 | **0.134 (2.3)** | **0.152 (2.7)** | 88 / 73 |
| Low-volatility days | 625 / 512 | −0.022 (−0.5) | +0.025 (0.7) | −14 / 13 |

This keeps most of E's profit with half the trades. In both periods, the low-volatility half added little or
nothing, and the high-volatility subset beat random subsets of E's trades in 2023–26.

Treat it with care:
- It was one of 3,311 combinations.
- E itself was chosen with knowledge of 2023–26.
- In 2023–26 the filter cut total profit (73% vs 86%).

At most, it's a way to halve E's risk and time in the market for a similar result. Paper-track it before
changing the live alert.

## 3. Blends of the 10 best training rules per market

| Market | Blend | Sharpe train → unseen | Unseen return / DD | Random 10-rule blends, unseen (mean / 95th) | Buy & hold unseen Sharpe |
|---|---|---|---|---|---|
| BTC | long-only | 1.30 → 0.95 | 22.7%/yr / −25% | 0.29 / 0.83 | 0.80 (DD −65%) |
| BTC | long-short | 1.06 → 0.56 | 18.6% / −45% | −0.92 / 0.10 | |
| NQ | long-only | 1.05 → 1.13 | 11.2% / −11% | 1.08 / 1.15 | 1.28 |
| NQ | long-short | 1.46 → 0.38 | 1.9% / −7% | 0.05 / 0.27 | |
| ES | long-only | 0.88 → 0.78 | 5.9% / −11% | 0.90 / 1.13 | 1.25 |
| ES | long-short | 0.64 → −0.31 | −3.4% / −30% | −0.33 / −0.04 | |
| Gold | long-only | 0.82 → 1.06 | 9.6% / −14% | 1.03 / 1.14 | 1.07 |

- **BTC:** a blend of trend rules beats random blends and buy & hold on risk.
- **NQ, ES and gold:** the long-only blends are no better than random rules and below buy & hold. The long-short
  blends collapse.
- **Intraday combos:** the top-10 blend on NQ averaged +0.095% a trade unseen, against +0.005% for random
  combos, but that is because the top 10 are mostly ORB E variants. On ES, gold and BTC it was at or below the
  random 95th percentile. These intraday figures are average trade results, not a full day-by-day portfolio.

## What it means

1. **Stacking filters and votes doesn't find hidden edges.** Combinations that look better in training mostly
   don't stay better. This is the same result as the repo's earlier 70–80k combined strategies.
2. **The only robust pattern across all three studies is trend-following on BTC.** It shows up as
   SFP/VOL/BB-B, as EMA trend filters, as trend votes and as blends. The live bot already holds it, so don't
   add more of the same.
3. **For ORB E,** the high-volatility-day filter looked like the only add-on that held. *Update: the grid search
   showed it depends on one exact definition. Drop it.*
4. **Nothing here changes the lineup.**

## Caveats

- **Number of tests:** about 16,000 combinations in total (3,168 indicator + 12,859 confluence + 12 blends).
  Many t > 2 results in one period are expected by chance; the unseen period and the luck controls are what
  count.
- **Exits:** confluence setups use one exit (0.25 × ADR stop or the close) to keep the count manageable. Other
  exits were covered for the single setups in the methods study.
- **Data:** volume-less index data (VWAP from QQQ's volume profile), index prices for futures, Binance spot for
  Phemex, as before.
- **Unleveraged figures:** indicator returns are unleveraged and not compounded. BTC long-short drawdowns are
  large because the strategy is fully in the market most of the time.
