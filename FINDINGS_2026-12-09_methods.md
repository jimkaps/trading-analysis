# Fibs, daily levels, pivots, 80% rule, VWAP, EMA/SMA and indicators, daily patterns: train 2018–22, unseen 2023–26 (9 Dec 2026)

**Verdict:** About 5,500 versions were tested on NQ, ES, gold and BTC. None gave a trading edge that held from
2018–22 into 2023–26 and also beat its luck control, except the BTC trend rules (price above a long EMA). Those
are the same bet as the BTC trend strategies already in the lineup. Fib levels behave like any other level,
VWAP and the 80% rule lose after costs, and the indicator picks beat luck on unseen data about as often as chance
predicts.

Same split, costs and rules as [FINDINGS_2026-12-09_train_test_split.md](FINDINGS_2026-12-09_train_test_split.md).
Scripts and every result are in [`split_2018_2023/`](split_2018_2023/): `ind_suite.py`, `ind_luck.py`, `levels.py`,
`vwap_mp.py`, `dailies.py`.

## What was tested

| Family | What | Versions |
|---|---|---|
| **Moving averages and indicators** | EMA/SMA crosses (5–50 fast, 20–200 slow); price vs EMA/SMA 10–200; MACD (3 settings, signal and zero line); RSI momentum and RSI(2/3/14) reversion; Stochastic; Donchian (turtle); Keltner; Supertrend; Ichimoku; ADX-filtered EMA; Bollinger reversion; Heikin-Ashi. Long-short and long-only; 1h, 4h, daily, plus 5-min intraday (flat at the close) on NQ/ES; NQ, ES, gold, BTC | 2,436 |
| **Fibonacci** | Retracement of the prior day and the prior week, in the direction of the prior close (buy the pullback after an up close). Every level from 0.20 to 0.80 in 0.02 steps, plus 0.236/0.382/0.5/0.618/0.786, so fib levels can be compared with their neighbours. Stop 0.1/0.25 × ADR, target 0.2/0.5 × ADR or the close | 840 |
| **Daily levels** | PDH, PDL, PDC, prior-day mid, overnight high/low, classic pivots P/R1/S1/R2/S2, Camarilla H3/L3/H4/L4, prior week/month high/low, weekly/monthly open, round numbers. Fade and breakout at the first touch, same stops and targets | 1,896 |
| **VWAP** | Side of VWAP at 10:00–14:00 held to the close; band fade and band breakout (1.5–3 sd); VWAP pullback in trend; 5-min VWAP cross. Also TWAP | 200 |
| **80% rule** | TPO value area (30-min periods, 70%); trigger on touch, or 1 or 2 thirty-minute closes inside; target far edge or POC; stop at the extreme or half the VA width; NQ, ES, gold | 72 |
| **Daily patterns** | NR7, NR4, inside-day breakouts; outside-day reversal; Larry Williams volatility breakout; 5-day breakout follow/fade; Connors 3 down days; Turnaround Tuesday; hammer, shooting star, engulfing, doji | 78 |

**Luck controls:**
- **Indicators:** 100 circular shifts of the pick's own position series. This keeps the same time in the
  market, long/short mix and holding lengths, but destroys the timing. Also compared with buy & hold.
- **Levels:** the same rule at fake levels (each day's level moved 0.1–0.4 × ADR at random, 10 draws).
- **80% rule:** fake value areas (another day's VA shape, re-centred).
- **VWAP pullback:** a shifted VWAP.

**Costs a round trip:**
- NQ: 1.62 points (MNQ).
- ES: 0.5 points.
- Gold: $0.5.
- BTC: 0.12% plus funding.
- Indicator rules: per-side % equivalents (0.006% NQ/ES, 0.01% gold, 0.07% BTC).

## 1. EMA, SMA and the indicator suite

For each market × timeframe × family × long-short/long-only, the best 2018–22 Sharpe was the pick: **364 picks**.

| Check | Training 2018–22 | Unseen 2023–26 | Both |
|---|---|---|---|
| Pick beats its luck control (95th pct of 100 shifts) | 101 of 364 | **19 of 364** (≈ 18 expected by chance) | **5** (≈ 5 expected if unrelated) |
| Pick has a higher Sharpe than buy & hold | 150 | 27 | 18 |
| Median Sharpe of picks: daily / 4h / 1h / 5-min intraday | 0.43 / 0.37 / 0.23 / 0.31 | 0.61 / 0.43 / 0.05 / **−0.45** | buy & hold: 1.16 / 1.05 / 1.01 / 0.60 |

The five that beat luck in both periods:

| Market, TF | Rule | Sharpe train / unseen | Luck 95th pct train / unseen | Buy & hold Sharpe train / unseen |
|---|---|---|---|---|
| BTC 4h | EMA 5/200 cross, long-only | 1.00 / 1.18 | 0.80 / 1.08 | 0.42 / 0.79 |
| BTC 4h | EMA 5/200 cross, long-short | 0.81 / 0.89 | 0.69 / 0.73 | 0.42 / 0.79 |
| BTC 4h | Close vs EMA50 when ADX > 20, long-only | 0.92 / 0.88 | 0.74 / 0.83 | 0.42 / 0.79 |
| BTC 4h | Close vs EMA50 when ADX > 20, long-short | 0.67 / 0.43 | 0.51 / 0.32 | |
| Gold 1h | RSI(14) < 10 / > 90 reversion | 0.81 / 0.73 | 0.63 / 0.71 | 0.48 / 0.93 |

- **BTC trend:** the BTC 4h rules are "be long BTC while it is above a long EMA", which is the trend bet the BTC
  bot already makes (the SFP/VOL/BB-B trend filters). As standalone systems, the long-only one had a −34% worst
  drawdown in 2023–26 (unleveraged). That is better than buy & hold (−65%: from $124.7k in Oct 2025 to $43.1k on 5 Dec 2026), but not a new edge.
- **Gold RSI reversion:** it barely clears luck in 2023–26 (0.73 vs 0.71). It earned less than 1% a year,
  below buy & hold gold.
- **NQ, ES and gold timing:** most rules that "beat buy & hold" in both periods are long-only rules with similar
  Sharpe and smaller drawdowns (e.g. NQ daily RSI(14) > 50: Sharpe 1.29 vs buy & hold 1.28 in 2023–26). None of
  them beat its own luck control in 2023–26. They are partly invested in a rising market, not timing it.
- **5-minute intraday MA rules** on NQ/ES: the training picks had a median Sharpe of −0.45 in 2023–26. Costs eat
  them.
- **Families, median unseen Sharpe of the picks:** Price vs MA 0.49, MA cross 0.47, Ichimoku 0.46, MACD 0.41,
  Keltner 0.40, Donchian 0.28, Supertrend 0.29. Mean-reversion families came out negative: RSI reversion
  −0.16, Stochastic −0.11, Heikin-Ashi −0.12.

## 2. Fibonacci retracements

| | NQ | ES | Gold | BTC |
|---|---|---|---|---|
| Fib levels (0.236–0.786), avg % a trade, train / unseen | −0.023 / +0.004 | −0.025 / −0.003 | −0.029 / −0.030 | −0.128 / −0.096 |
| All other levels 0.20–0.80, train / unseen | −0.020 / −0.003 | −0.030 / −0.001 | −0.030 / −0.033 | −0.101 / −0.092 |
| Levels positive after costs in training (of 35) | 9 | 0 | 0 | 0 |
| Unseen rank of 0.382 / 0.5 / 0.618 (of 35) | 21 / 15 / 2 | 32 / 21 / 5 | 3 / 13 / 21 | 7 / 24 / 27 |

| Exact fib vs its neighbours (±0.04), unseen % a trade | NQ | ES | Gold | BTC |
|---|---|---|---|---|
| 0.382 vs 0.34–0.42 | −0.006 vs −0.004 | −0.017 vs −0.016 | −0.006 vs −0.015 | −0.070 vs −0.077 |
| 0.5 vs 0.46–0.54 | +0.006 vs −0.001 | −0.005 vs −0.001 | −0.029 vs −0.031 | −0.106 vs −0.094 |
| 0.618 vs 0.58–0.66 | +0.028 vs +0.018 | +0.014 vs +0.015 | −0.037 vs −0.040 | −0.109 vs −0.100 |

**Fib levels are not special.** They do the same as the levels next to them, and buying the pullback lost money
after costs in training on all four markets. 0.618 ranked 2nd on NQ in 2023–26 but 21st on gold and 27th on BTC.
The prior-week fibs were the same (all negative in training on every market).

## 3. Daily levels, pivots, Camarilla, round numbers

88 picks: the best stop, target and fade/break setting per level per market, chosen on 2018–22.

- In training, 5 picks had t > 2: four BTC upside breaks and NQ prior-week-high break.
- In 2023–26, **0 picks had t > 2.** Only 37 of 88 were positive. The 10 picks with training t > 1.5 had a
  median unseen t of 0.27.
- The best unseen results were NQ pivot R2 break (t 1.85) and ES pivot R1 break (t 1.74). Each has only a
  1-in-88 chance of being the real one, and NQ R2 didn't beat its fake levels.
- **BTC upside breaks** (Camarilla H4, R1, R2, PDH; training t 2.2–3.1) fell to t 1.3, 0.6, −0.7 and −0.2.
  They are long trades in a 2018–22 bull market, the same trend bet again.
- **Breakouts vs fades:** breakouts beat fades on NQ and ES (36% of break settings positive in 2023–26 vs 9–22%
  of fades), which agrees with the ORB results. Both are negative on average after costs.
- **Fake levels:** 7 picks beat the fake-level 95th percentile with t > 1 in 2023–26. With 88 picks and 10
  fake draws, that is about chance.

## 4. VWAP

Nothing in any market (NQ and ES use QQQ's intraday volume profile as weights, because the index data has no
volume; BTC uses real volume).

| Rule | Best result | Note |
|---|---|---|
| Side of VWAP at a check time → close | NQ 12:00: t **+2.2 in training → −2.0 unseen** | The classic in-sample winner that flips |
| Band fade (1.5–3 sd back to VWAP) | Loses in training on every market (t −4 to −14); NQ about zero, ES and gold t −2 to −4 unseen | BTC t −6 to −17. *Corrected 9 Dec 2026: a stop-placement bug flattered the first version (see FINDINGS_2026-12-09_grid_search.md); the verdict is unchanged* |
| Band breakout | Best NQ k=1.5: t 1.6 → −0.5 | |
| VWAP pullback in trend | NQ +0.009% unseen, same as a shifted VWAP; gold and BTC lose (t −4 to −5) | VWAP no better than a random line |
| 5-min VWAP cross | Loses everywhere (BTC −1.7% a day) | Costs |

TWAP gave the same answers, so the volume weighting isn't the issue.

## 5. 80% rule (Market Profile), proper TPO version

| Market | Training pick (t) | Unseen | Fake value areas, unseen |
|---|---|---|---|
| NQ | 1×30-min close inside, target POC, stop at extreme (t 1.1) | +0.027%, t 1.25 | +0.003% |
| ES | 1×30-min close, far edge, extreme (t 1.8) | −0.003%, t −0.1 | +0.003% |
| Gold | All 24 versions lose in training (t −2 to −5) | All lose | +0.002% |

This matches the repo's 6,048-version grid: the 80% rule doesn't beat fake value areas.

## 6. Daily patterns

| Pattern | Best case | Train → unseen |
|---|---|---|
| **NR7 breakout, BTC** | 1-day hold | **t 3.4 → −0.1**: the biggest in-sample winner, gone |
| NR4 breakout, BTC | 1 day | t 2.5 → 1.6 |
| Volatility breakout k=0.5, NQ | exit at close | +0.071% t 1.8 → +0.070% t 1.9: steady, below t 2, an intraday breakout like ORB |
| **3 down days → buy, 5-day hold, ES** | | +0.55% (t 1.8) → +0.54% (t 2.5) vs buying any day +0.17% / +0.36%. The IBS mean-reversion effect again |
| 3 down days, NQ (5 days) | | +0.10% (worse than any day, +0.25%) → +0.68% (vs +0.51%) |
| Inside day, NR7, NR4 on NQ/ES/gold | | All t < 1.5 in training; no unseen t > 2 |
| Turnaround Tuesday | ES | t 1.9 → 0.1 |
| Candles (hammer, shooting star, engulfing, doji) | | None positive in both; bearish engulfing short loses on every market |

## What it means

1. **Nothing here should be added to the lineup.** The only rules that held both periods and beat luck are BTC
   "above a long EMA" trend rules, which the live BTC strategies already capture.
2. **Fibs don't add anything.** In this test, 0.382/0.5/0.618 are no better than 0.36, 0.48 or 0.60. Fib
   confluence on ORB entries had already failed (`fib_test.py`).
3. **EMA/SMA trend filters help on BTC** (they cut drawdowns and beat luck on 4h). On NQ, ES and gold they mostly
   make you partly invested in a rising market. Use them as filters, not signals.
4. **VWAP and the 80% rule** lose after costs, and they are no better than shifted or fake versions of the same
   lines.
5. **The rules that look best in training are the ones that fail.** BTC NR7 (t 3.4), NQ "side of VWAP at noon"
   (t 2.2) and BTC upside level breaks (t 3.1) all collapsed in 2023–26. This is why picking on one period and
   checking on another matters.

## Caveats

- **Volume:** index 1-minute data (HistData) has no volume. NQ/ES VWAP uses QQQ's average volume profile
  (last 60 days of 5-min bars), and TWAP gave the same answers. Real futures VWAP could differ a little.
- **Instruments:** index prices stand in for MNQ, MES, MGC and the CFD; Binance spot stands in for Phemex BTC.
  Daily index bars run 18:00–18:00 New York.
- **Rule versions:** one reasonable version of each method was tested, not every variant a course teaches. The
  stops, targets and directions were fixed before running, and the grids are shown in the scripts.
- **Variant count:** about 5,500 versions. At that count, several t > 3 results in one period are expected by
  chance.
- **Simplified checks:** the fib "direction" rule (prior close in the upper half → buy pullbacks) is one choice
  of many. The 80% rule uses 0.05% bins and a 70% value area.

## Re-running

```
cd split_2018_2023            # data as in FINDINGS_2026-12-09_train_test_split.md, plus:
python fetch_qqq_profile.py    # QQQ intraday volume profile used as VWAP weights for NQ/ES
for m in nq es xau btc; do python ind_suite.py $m; python ind_luck.py $m; python levels.py $m; python vwap_mp.py $m; done
python dailies.py
```
