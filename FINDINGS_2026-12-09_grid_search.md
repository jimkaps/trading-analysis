# Grid search: parameters of every method and combination (train 2018–22, unseen 2023–26, 9 Dec 2026)

**Verdict:** About 72,000 parameter settings were searched, plus about 375,000 luck runs. Tuning parameters did
not turn any method into one that works:
- The best training setting landed, on average, at the **57th percentile** of its own grid on unseen data
  (50th = random choice).
- Choosing a "plateau" (a setting whose neighbours are also good) did no better: also the 57th percentile.
- In no market or timeframe did the best indicator setting beat the best setting found on time-shifted
  (meaningless) data.
- Fib ratios were no better than the ratios between them. Every fib pick lost on unseen data.

**What held:**
- **BTC trend rules** (price above a long moving average) beat buy & hold on unseen data. That is the live bot's
  existing bet.
- **Volatility breakout on daily bars** was positive in both periods on all four markets, but small and not
  statistically strong.

**What changed:**
- **Drop the ORB E "high-volatility days" filter** from the combinations study. Defined any of 18 other ways,
  it stopped helping.
- **A bug was found and fixed** in the VWAP band-fade rule (details in section 4). The earlier "rejected" verdict
  stands.

**Nothing changes the live lineup:** ORB E, the IBS app rule and the BTC SFP+VOL bot.

The live strategies' own parameters had already been grid-searched on this split in
[FINDINGS_2026-12-09_train_test_split.md](FINDINGS_2026-12-09_train_test_split.md):
- ORB: 630 settings. E ranked 37th in training, and the training-best setting lost unseen.
- IBS: 360 settings. Keep the app rule.
- BTC SFP/VOL/BB grids: VOL and BB-B held.

This file covers everything else, plus filter grids on ORB E and IBS.

Same split, costs and rules as [FINDINGS_2026-12-09_methods.md](FINDINGS_2026-12-09_methods.md). Scripts are in
`split_2018_2023/`: `grid_ind.py`, `grid_levels.py`, `grid_vwap.py`, `grid_dailies.py`, `grid_combo.py`, and the
analysis scripts `ana_grid_ind.py` and `ana_grid_other.py`. Full tables are in `split_2018_2023/results/grid_*`
and `ana_grid_*.txt`.

## How each grid was judged

For every family of settings (for example "MA cross, EMA, NQ 4h, long-only"):
1. **Training pick:** the setting with the best 2018–22 result (Sharpe for indicators, t-stat per trade for
   setups, with a minimum number of trades).
2. **Plateau pick:** the setting whose own result *and its grid neighbours'* median was best in training. This is
   the usual defence against picking a lucky spike.
3. **Unseen check:** both picks' 2023–26 result, and where it ranks among all settings of the grid in 2023–26.
4. **Grid luck check:** the *whole grid* re-run on meaningless versions of the data, giving the best training
   result that chance alone produces from that many settings. The meaningless versions are:
   - positions shifted in time (indicators);
   - levels moved by a random 0.1–0.4 × ADR (levels);
   - fake value areas (80% rule);
   - random trade side (VWAP, volatility breakout);
   - setup days shifted in time (daily patterns);
   - random subsets of trades (filters).

   A real pick that doesn't beat this hasn't shown it is more than the best of many tries.
5. **Long-only rules** are compared with buy & hold over the same period.

## 1. Indicators: 23,664 settings

The grids, on 1h, 4h and daily bars for NQ, ES, gold and BTC, long-short and long-only:
- **MA cross:** fast 3–50 × slow 20–300, EMA and SMA.
- **Price vs MA:** 20 lengths.
- **MACD:** signal-line cross, zero-line cross.
- **RSI momentum and RSI reversion:** length, entry and exit bands.
- **Stochastic, Bollinger reversion, Donchian, Keltner, Supertrend, Ichimoku, ADX + EMA.**
- **Trend × timing:** EMA/SMA 20–200 trend filter × 22 timing signals.

That is 986 settings per timeframe.

| Check | Result |
|---|---|
| Training pick's rank on unseen data (median, 384 families) | 57th percentile (plateau pick: 57th) |
| Training vs unseen rank correlation within a family | 0.26 median (1h 0.41, 4h 0.28, daily 0.12) |
| Families whose best training setting beat the shifted-data grid | 15% (≈ 9% expected by chance); BTC 29%, NQ 15%, ES 8%, gold 6% |
| Whole grid pooled per market × timeframe × mode: best setting beats the shifted-data best | **0 of 24** |
| Long-only training pick beats buy & hold unseen | 20% (long-short picks: 6%) |
| Share of *all* long-only settings beating buy & hold unseen | NQ 4%, ES 5%, gold 29%, BTC 22% |

Buy & hold Sharpe unseen: NQ 1.1–1.3, ES 1.1–1.25, gold 0.9–1.1, BTC 0.8.

Families that beat grid luck in training *and* whose plateau pick beat buy & hold unseen:

| Market, bars | Rule (plateau pick) | Sharpe train → unseen | Buy & hold unseen |
|---|---|---|---|
| BTC 4h | Trend × timing: EMA200 trend + Donchian 40/20 | 1.14 → **1.22** | 0.79 |
| BTC 4h | Price above SMA300 (long-only) | 1.00 → **1.16** | 0.79 |
| BTC 4h | Keltner (EMA30, 2.5) long-only | 0.71 → 1.08 | 0.79 |
| BTC 1D | Ichimoku 9/26/52 long-only | 1.03 → 1.13 | 0.80 |
| BTC 1D | Price above SMA120 (long-only) | 1.25 → 1.02 | 0.80 |
| NQ 1h | EMA 8/300 cross, long-only | 0.79 → 1.23 | 1.11 (about the same as holding) |

All of these are "be long BTC when it is above a long moving average", which is the SFP+VOL bot's own trend
filter, in another form. On NQ, ES and gold, tuning indicator parameters produced nothing that beat holding the
index.

## 2. Levels and fibs: 25,536 level settings and 19,600 fib settings

**Levels:**
- **Which levels:** PDH, PDL, PDC, prior-day mid, pivots P/R1/S1/R2/S2, Camarilla H3/L3/H4/L4, overnight
  high/low, prior week high/low, weekly open, round numbers above/below.
- **Grid:** stop 0.05–0.6 × ADR × target 0.1–1.0 × ADR or none × fade/break × entry offset (0 or 0.05 ADR
  through the level) × full session / morning only. That is 336 settings per level.
- **Luck control:** the same grid on levels moved by a random 0.1–0.4 × ADR (3 draws).

**Fibs:**
- **Which levels:** prior-day retracement levels from 0.20 to 0.80 in steps of 0.02, plus the exact fibs.
- **Direction rule:** prior close in the upper/lower half, or daily EMA20 trend.
- **Grid:** stop × target (including "the prior day's extreme") × window.

| Market | Best level setting (whole grid) | Training t → unseen t | Best training t on fake levels | Settings with unseen t > 2: real / fake |
|---|---|---|---|---|
| NQ | Pivot R2 break, morning | 3.77 → 1.01 | 2.6–3.3 | 1.8% / 1.5% |
| ES | PDC fade, morning | 2.73 → −1.32 | 2.4–2.8 | 1.3% / 0.9% |
| Gold | Round number above, break | 2.95 → 1.37 | 1.0–1.7 | 0.2% / 0.1% |
| BTC | Camarilla H4 | 3.72 → 1.20 | 2.3–3.3 | 0.0% / 0.0% |

- **Per level (76 grids):** the best training setting beat the fake-level grid 17 times. **None of those 17 had
  unseen t > 2.**
- **The two with unseen t > 2** (NQ round number above, ES pivot R1 break) had not beaten luck in training. Their
  plateau versions lost unseen (t −2.8, −2.1).
- **Why the rank correlation is high (0.61):** bad settings stay bad (tight stops are eaten by costs). Good
  settings don't stay good.
- **Fibs:** exact fib ratios (0.236/0.382/0.5/0.618/0.786) vs all other ratios had the same median unseen
  t-stat:
  - NQ −0.18 vs −0.39;
  - ES −0.70 vs −0.58;
  - gold −1.56 vs −1.74;
  - BTC −3.73 vs −3.30.

  The best training fib setting lost unseen in all 8 cases (t −0.2 to −3.7).

## 3. VWAP and the 80% rule: 1,644 VWAP settings and 324 80%-rule settings (plus 972 on fake value areas)

The grids:
- **Side of VWAP:** checked every 15 minutes from 10:00 to 15:00 NY (BTC: hourly) × exit after 30/60/120 min or
  at the close.
- **Band fade and band breakout:** k from 1.0 to 3.5 sd × 4 start times.
- **VWAP pullback:** trend share 60–90% × trend window × stop × target in R.
- **80% rule:** value area 60/70/80% × trigger (touch, 1 or 2 thirty-minute closes inside) × deadline × target
  (far edge or POC) × stop.

| Family | Best training pick, unseen t | Plateau pick, unseen t | Beat grid luck in training |
|---|---|---|---|
| Side of VWAP at a time | NQ −0.7, ES −0.4, gold −0.4, BTC −0.5 | −1.4 / −0.5 / −0.8 / −1.7 | NQ only (t 3.4 at 14:15), then −0.7 unseen |
| Band fade (after the fix) | −1.4 / −2.0 / −0.1 / −2.6 | −2.7 / −2.0 / −2.6 / −3.8 | none |
| Band breakout | 0.1 / 0.1 / −1.0 / −3.8 | | NQ only, then 0.05 unseen |
| VWAP pullback | 0.1 / 0.5 / 0.7 / −0.2 | 0.2 / −0.4 / 0.6 / −0.6 | BTC only, then −0.2 unseen |
| 80% rule | NQ **0.8** (VA 80%, 2 closes inside, 1h deadline, POC target; training t 4.0 vs 2.6 on fake VAs), ES −0.1, gold 0.5 | NQ 1.2, ES 1.6, gold 0.1 | NQ, ES |

The 80% rule on NQ came closest:
- It beat the fake value areas in training.
- It stayed positive but weak unseen: 0.04% a trade, t 0.8.

This matches the earlier 6,000-version search ([FINDINGS_2026-12-03_80pct_rule_grid.md](FINDINGS_2026-12-03_80pct_rule_grid.md)).
It is not tradeable.

## 4. A bug found by the luck control (VWAP band fade)

The first VWAP grid showed a striking result: "fade the stretch from VWAP at 10:00 NY". It came out at t 4.7
unseen on ES, t 4.9 on NQ, and up to t 8.6 with a looser band, and it survived later entries and stricter
fills. But the **same rule fading towards a fake, shifted VWAP scored t ≈ 20**, which is impossible for an honest
rule.

**Cause:** the stop was placed at 1 sd beyond the entry band (z = k + 1). When price was *already past* that level
at the first check (common at 10:00), the stop sat on the profitable side of the entry. The trade "stopped out"
at a better price on the next bar: a phantom win.

**Fix:** if price is already past z = k + 1, the stop goes 1 sd beyond the entry. This is now in both
`vwap_mp.py` and `grid_vwap.py`.

**After the fix:** the 10:00 fade loses in both periods:
- NQ: t −5.5 → −0.8.
- ES: t −4.6 → −1.5.

The earlier methods table was corrected. Its verdict ("band fade loses") is unchanged, but the old numbers had
flattered it. No other rule in this research had a stop that could sit on the wrong side:
- level touches, pullbacks, ORB and daily breakouts all place the stop beyond the entry by construction;
- the 80% rule already checked for it.

## 5. Daily patterns: 516 settings

The grids:
- **NR-n breakout:** n 3–10 × hold 1–10 days.
- **Inside-day breakout.**
- **Volatility breakout:** k 0.1–1.0 × follow/fade.
- **N down days → buy:** N 2–5 × hold × SMA200 filter.
- **N-day close breakout:** 5–55 days × hold × follow/fade.

| Family | Training pick → unseen | Comment |
|---|---|---|
| **Volatility breakout (follow, k 0.6–0.8)** | NQ t 2.1 → 1.5, ES 1.2 → 0.9, gold 0.8 → 1.9, BTC 2.6 → 0.6 | Positive in both periods on all 4 markets. Top-10 training settings' median unseen t ≈ 0.9–1.0, and rank correlation 0.86–0.98. Small: 0.02–0.07% a trade |
| N down days → buy | Gold (2 down, hold 10, above SMA200) 1.07% a trade unseen vs 0.82% for buying any day; ES and NQ similar | Mostly market drift: beats buying any day by little, and didn't beat the shifted-days luck in training |
| NR-n breakout | BTC NR7: t 3.45 → −0.07 | The in-sample star collapses again |
| N-day close breakout | BTC 20-day follow, hold 10: t 2.2 → 1.7 | BTC trend again |

The volatility breakout ("buy if price rises k × yesterday's range above today's open, exit at the close") is the
only non-BTC pattern that was consistent across markets and periods. It is still below t 2 on unseen data
everywhere. It is a candidate for a future check, not for money.

## 6. Combinations: filter grids on the live strategies (456 settings)

**ORB E** (NQ, ES, gold): volatility filter (ADR length 5/14/30 vs its 50/100/250-day median, above or below, or
none) × daily EMA trend filter (none/20/50/100/200).

**IBS app rule** (NQ, CFD costs): the same volatility filters × 15:50 price vs daily SMA 20–200, above or below.

| Strategy | No filter: train → unseen | Best training filter → unseen | Beats random-subset luck? |
|---|---|---|---|
| NQ ORB E | 0.058% (t 1.6) → 0.087% (t 2.6) | ADR14 > 250-day median: 0.133% (t 2.6) → 0.087% (t 1.8) | No (luck median t 2.8) |
| ES ORB E | 0.057% (t 1.9) → 0.038% (t 1.6) | ADR30 below 50-day median: 0.074% → 0.048% | No |
| Gold ORB E | 0.002% (t 0.1) → 0.024% (t 0.9) | ADR30 below 100-day median + EMA100 trend: 0.075% (t 2.3) → 0.135% (t 2.6), 241 trades | No (luck 95th pct t 2.8). Plateau version t 1.7 unseen |
| NQ IBS app rule | 0.375% (t 2.5) → 0.384% (t 1.8) | **No filter** was best in training | — |

**NQ ORB E:**
- The high-volatility filter improved training under all 9 definitions.
- Unseen, the high-volatility half beat the low-volatility half in only 5 of 9.
- The combinations study's figure (0.134% → 0.152%) depends on that one definition. **Drop the filter; trade E on
  every day as now.**
- Trend filters made ORB E worse in training on every market.

**IBS:**
- Below-SMA filters raised the average trade but cut the number of trades.
- No filter beat the plain app rule in training. **Keep the app rule as is.**

## What this means

1. **Grid searching does not rescue a method without an edge.** Across 72,000 settings, the training-best
   setting was only slightly better than a random choice from the same grid on unseen data. Plateau picking
   didn't help.
2. **The best of a big grid always looks good in training.** Shifted or fake data produced training t-stats of
   2.5–3.5 and Sharpes of 1.1–1.5 just from the number of tries. Real picks rarely beat that.
3. **The only family that passed every check is BTC trend-following**, which the live bot already trades. NQ and
   ES long-only indicator rules almost never beat simply holding the index (4–5% of settings).
4. **Corrections from this study:**
   - drop the ORB E high-volatility filter (fragile);
   - the VWAP band-fade numbers in the methods study were flattered by a stop bug (verdict unchanged).
5. **One weak lead** to re-check in a year: the daily volatility breakout (k ≈ 0.6–0.8), which was consistent
   across markets but small.
6. **Nothing changes the live lineup.**

## Caveats

- **The luck checks are rough.** Indicators used 10 shifted copies of each grid, so "beats the shifted grid"
  means roughly the top 9%, not the top 5%. Levels used 3 fake-level draws, and the 80% rule 3 fake-value-area
  draws.
- **Data and costs are as in the methods study:**
  - NQ/ES/gold intraday data are CFD index quotes (HistData), not futures.
  - VWAP on NQ/ES uses a QQQ volume-by-time profile.
  - Fills at levels assume a touch is a fill.
- **These are hypothesis tests, not trading plans.** The 2023–26 test period was strong for indices and gold
  (buy & hold Sharpe ~1.0–1.3), which flatters every long-only rule. The comparison with buy & hold handles that.
- **Variant count (real settings):**

  | Grid | Settings |
  |---|---|
  | Indicators | 23,664 |
  | Levels | 25,536 |
  | Fibs | 19,600 |
  | VWAP | 1,644 |
  | 80% rule | 324 |
  | Daily patterns | 516 |
  | Filter combinations | 456 |
  | **Total** | **≈ 71,700** |

  On top of that, ≈ 375,000 luck runs on shifted or fake data.
