# Adaptive parameters: can a strategy re-tune itself as the market changes? (7 Dec 2026)

**Verdict: no.** Across three markets and 32 walk-forward / regime-switching variants, re-picking parameters from recent
performance did no better than choosing parameters at random (4 variants beat 90% of random draws; 3.2 expected by
chance). Two cheaper ideas did hold up: **blend many nearby settings instead of picking one**, and (for the BTC
breakout only) **size positions by volatility**.

Scripts: `adaptive/` (`adaptive_lib.py`, `btc_adaptive.py`, `ibs_adaptive.py`, `orb_adaptive.py`, `get_data.py`).
Data is re-downloaded with `adaptive/get_data.py` (BTC 1h Binance, QQQ etc. Yahoo) and `fetch_data.py` (NQ 1-min Dukascopy).

## Method

Three strategy families, each a grid of settings: BTC 1h Bollinger breakout (81 sets, 2017-26, 0.10% fee),
QQQ daily IBS (96 sets, 1999-2026, 0.05% fee), NQ opening-range breakout around preset E (45 sets, 2013-26, 1.5 pt + $1.24).
Adaptive methods may only use trades that had **closed before the decision date** (quarterly decisions). Compared with:

- **static**: one fixed set. "Hindsight" = the repo's canonical/E set (chosen using 2020-26 data, so flattering); "fair" = best set on the warm-up years only.
- **ensemble**: every set at equal weight, no optimisation.
- **random selection**: same schedule, a random set each quarter (1,000-2,000 draws = the luck band).

Methods: walk-forward re-optimisation (12/24/36-month and expanding windows, by mean and by t-stat); regime-switched parameters
(learn which set was best in high- vs low-volatility / trend regimes, switch to the current regime's best); equity-curve gating
(trade a set only while its last N trades are profitable); market-regime on/off gates; a family-level gate (trade only if
all sets together made money over the last 3/6/12 months); volatility-scaled position size.

## Results (Sharpe ratio on the test period; higher is better)

| | BTC breakout (test 2019-10 → 2026-10) | QQQ IBS (2009 → 2026) | NQ ORB (2017 → 2026) |
|---|---|---|---|
| Static, hindsight (canonical / E) | 0.91 | 0.97 | 1.01 |
| Static, fair (best on warm-up years) | 0.55 | 1.13 | 0.35 |
| **Ensemble of all sets** | **1.06** | **1.35** | 0.65 |
| Walk-forward re-optimise (range over 8 variants) | 0.42 – 0.98 | 0.91 – 1.12 | 0.29 – 0.72 |
| Regime-switched parameters (range) | 0.60 – 0.66 | 0.83 – 1.18 | 0.35 – 0.47 |
| Equity-curve gate on ensemble | 0.50 – 0.78 | 1.17 – 1.28 | 0.38 – 0.58 |
| Family-level on/off gate (3/6/12m) | 0.91 – 0.97 | 1.08 – 1.36 | 0.31 – 0.55 |
| Random set each quarter: median (5th–95th pct) | 0.72 (0.35–1.06) | 0.88 (0.61–1.15) | 0.39 (−0.01–0.79) |

Walk-forward and regime variants that beat 90% of random draws: BTC 0 of 12, IBS 2 of 10 (best 96%), ORB 2 of 10 (best 92%).

## Why it fails

1. **Last year's best setting is not next quarter's best.** Most walk-forward variants landed below the random median.
2. **When the market changes, every setting changes together.** ORB: only 0-4% of the 45 sets made money in 2013-15; 60-89% did in the 2020s. Picking among them cannot help when they all lose.
3. **Performance-based switches are late.** ORB preset E was flat to negative until 2021, then made +$13k (2022), +$23k (2026). Any rule that waits for evidence misses the first year or more, and switches off during the normal drawdowns of a real edge (the equity-curve gates were worse than no gate in 8 of 9 cases).
4. **Preset E's own result is partly hindsight.** It was picked on 2020-26; a fair static pick from 2013-16 scored 0.35.

## What held up

| Idea | Evidence | Caveat |
|---|---|---|
| **Blend nearby settings** instead of picking one | Best Sharpe on BTC (1.06) and IBS (1.35), lower drawdown than any single pick (BTC DD 19.9 vs 24.7, IBS 7.2 vs 9.6) | Not better than hindsight-E on ORB (0.65 vs 1.01), but far better than a fair pick (0.35) |
| **Volatility-scaled size on the BTC breakout** (size ∝ median vol / current vol, 0.25x-2x) | Sharpe up in all three sub-periods: 1.51→1.77, 1.16→1.25, 0.98→1.23 | Mixed on IBS (1.20→1.13, then 1.47→1.55); uses up to 2x leverage; not tested on the real bot |
| Avoid high-volatility regimes on the BTC breakout | High-vol trades earned about a fifth of low-vol (5/6/-3 %/yr vs 30/19/17) in all three periods | Gate itself only +0.12 Sharpe over the blend, worse in one period; direction was chosen after looking, 4 gates tried |

## The BTC decay (why this question matters)

Canonical set, per-trade net at 0.10% fee: 0.50% (2018), 0.36 (2020), 0.30 (2023), 0.13 (2024), 0.02 (2025), 0.00 (2026).
Share of the 81 sets profitable: 93-100% in 2018-19, 2023-24; **47% in 2025, 57% in 2026**. No parameter set rescues it.

## Caveats

- BTC uses hourly bars and spot prices (no funding), an approximation of the repo's 1-minute rule. IBS fills at the signal-day close (optimistic; compare methods, not absolute £).
- Only quarterly decisions and simple regime tags (volatility, trend efficiency, 200-day trend). No HMM, clustering or machine-learning regime models were tried.
- Grids are small (45-96 sets). A larger grid gives selection more chances to overfit, not fewer.
- About 55 adaptive variants were tried in total (32 walk-forward / regime, rest gates and sizing); treat single "wins" as luck unless they repeat across periods.
