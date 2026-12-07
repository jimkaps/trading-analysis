# Adaptive parameters on strategies that had no edge (7 Dec 2026)

**Verdict: adaptation did not rescue any failed strategy.** In the three families where every setting lost, all 30
adaptive variants lost too. Where adaptation beat random picks, it was only avoiding the fast, fee-heavy settings,
and a fixed pick made on the early years did as well. One side-use held up: a family-level "has this whole strategy
made money over the last 6-12 months?" switch turned dead strategies off.

Follows [FINDINGS_2026-12-07_adaptive.md](FINDINGS_2026-12-07_adaptive.md) (same method and battery).
Script: `adaptive/noedge_adaptive.py` (output `adaptive/noedge_out.txt`, summary `adaptive/noedge_adaptive_summary.csv`).
BTC 15-min data: Binance spot klines, same download as `adaptive/get_data.py` with interval `15m`.

## Families (all failed as fixed rules in earlier research)

| # | Family | Sets | Costs |
|---|---|---|---|
| 1 | BTC 15m Bollinger fade (target middle band) | 81 | 0.10% RT |
| 2 | BTC 15m Bollinger breakout (stop trails to middle band) | 81 | 0.10% RT |
| 3 | BTC ORB at every hour (15m bars, 8 h hold) | 96 | 0.10% RT |
| 4 | BTC daily IBS (same grid as the QQQ study) | 96 | 0.10% RT, no funding |
| 5 | NQ 15m Bollinger fade | 81 | 1.5 pt + $1.24 per MNQ |
| 6 | NQ New York-open ORB (09:30-10:00 starts, 5-30 min ranges) | 54 | 1.5 pt + $1.24 per MNQ |
| control | BTC 1h Bollinger breakout (real edge) | 81 | 0.10% RT |

Test periods: BTC Oct 2019 - Oct 2026, NQ 2017 - Nov 2026, quarterly decisions, earlier years as warm-up.
Adaptive battery per family: walk-forward x8 (12/24/36-month/expanding windows, by mean and t-stat) and regime-switched
parameters x2 (volatility), judged against a random set each quarter (1,000 draws). Gates: equity-curve and family-level.

## Results (Sharpe on the test period)

| Family | Sets profitable in test | Fixed fair pick | Blend of all | Adaptive median (best) | Adaptive > 0 | Beat 95% of random | Random median |
|---|---|---|---|---|---|---|---|
| 1 BTC 15m fade | 0/81 | −2.87 | −5.59 | −2.52 (−1.67) | 0/10 | 5/10 | −3.31 |
| 2 BTC 15m breakout | 8/81 | 0.91 | −2.66 | 0.88 (1.00) | 10/10 | 10/10 | −1.63 |
| 3 BTC ORB every hour | 0/96 | −0.54 | −3.86 | −0.69 (−0.50) | 0/10 | 0/10 | −1.11 |
| 4 BTC daily IBS | 73/96 | 0.19 | 0.28 | −0.05 (0.23) | 3/10 | 0/10 | 0.17 |
| 5 NQ 15m fade | 0/81 | −0.98 | −2.02 | −1.29 (−0.89) | 0/10 | 0/10 | −1.28 |
| 6 NQ NY ORB | 43/54 | 0.47 | 0.29 | 0.28 (0.45) | 10/10 | 0/10 | 0.13 |
| control BTC 1h breakout | 78/81 | 0.53 | 1.06 | 0.58 (0.97) | 10/10 | 0/10 | 0.73 |

## What this shows

1. **Choosing among losers gives a loser.** Families 1, 3, 5: no setting made money in the test, so no selection rule could.
2. **"Beating random" was cost avoidance, not adaptation.** In family 2 the adaptive methods locked onto one slow
   corner: the expanding-window version picked BB(100, 3.0) with a 3-ATR stop and 96-bar hold in all 28 quarters, the
   same set the fixed fair pick chose. That is roughly a 25-hour band, i.e. the known hourly BTC trend edge, and it
   decays the same way (+0.48%/trade 2019, +0.44 2020, ~0 in 2024-25). Rank correlation of set quality, warm-up vs
   test, was 0.52: slow-beats-fast persists because of fees; nothing about the market was being tracked.
   Family 1 is the same story at a loss: adaptive variants chose less-bad sets but still lost (Sharpe −1.7 to −3.1).
3. **When a family's fortunes swing, adaptive picking lags.** NY ORB: 0-4% of sets profitable in 2013-17,
   78-93% in 2021-24, 43-57% in 2025-26 (same shape as London preset E). Adaptive median 0.28 vs a fixed pick 0.47.
4. **BTC daily IBS** has a small positive blend (0.28) at spot fees, but walk-forward made it worse (median −0.05),
   and earlier research showed it loses with CFD costs (−£129/yr). Still rejected.

## The one useful side-use: a family-level kill switch

Rule: at each month start, average the result of every setting's trades closed in the last 6 or 12 months; trade
this month only if that average is positive.

| Family | Without | With 12-month family switch |
|---|---|---|
| BTC 15m fade | Sharpe −5.6 (blend) | **switched off, 0 trades** |
| BTC ORB every hour | −3.9 | **switched off, 0 trades** |
| NQ 15m fade | −2.0, DD 123% | −0.36, DD 3.7% (on in 2 of 10 years) |
| NQ NY ORB, fixed pick | 0.47, DD $7.1k | 0.57, DD $5.7k |
| BTC 1h breakout (real edge) | 1.06 | 0.97 (costs a little) |
| QQQ IBS (real edge) | 1.35 | 1.36 (no change) |
| NQ London ORB E family | 0.65 | 0.48 (costs some) |

It does not find edges and it trims real ones a little, but it reliably stops a strategy that has died. That is the
practical, honest use of "adaptive" for this account: an automatic off-switch, reviewed by hand, not a parameter tuner.

## Caveats

- Rebuilds, not the exact earlier scripts: BTC on Binance spot bars (no funding), NQ is the Nasdaq-100 index.
- Not rebuilt: The Strat, ICT, Trader Kane, the 80k-strategy searches (their rules are in the kernel repo, not here).
  Given points 1-2, there is no reason to expect a different answer.
- 60 adaptive variants and 30 gate variants tried in this file, on top of ~55 in the first adaptive study.
