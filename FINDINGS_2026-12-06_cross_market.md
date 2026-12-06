# Cross-market signals: if one market moves, does NQ or BTC follow? (6 Dec 2026)

**Verdict: no cross-market signal works.** 52 daily tests and 10 intraday/overnight tests between the
Nasdaq-100, Bitcoin and 12 other markets. None passed t > 2 in both periods. The only signal with a real
lead (NQ jumps → BTC next 15 minutes) existed in 2018–21, was too small to pay taker fees, and is gone
since 2022.

Script: `research_2026-12_cfd_capital/cross_market.py`, output `research_2026-12_cfd_capital/results/cross_market.txt`.
Data: Yahoo daily (QQQ, SMH, IWM, TLT, GLD, USO, UUP, HYG, EEM, EWY, FXI, BTC-USD, VIX, Nikkei), Dukascopy
1-minute Nasdaq-100 (2013–26) and BTCUSD (May 2017 – Dec 2026). Rules fixed before running. A "big move"
is more than 1 standard deviation (daily, 60-day) or 2 (15-minute, 20-day). Costs: Nasdaq CFD 0.02% a round
trip + 0.5% FX on P&L; BTC Phemex taker 0.12% a round trip (maker 0.02% shown too). Luck check: the same
trades in random directions, 1,000 times.

## A. Daily: a big move in another market → trade QQQ the next day, 09:30–16:00

26 predictors (13 markets, each on its own move and on its move relative to QQQ), two periods (2008–16, 2017–26).
**None had t > 2 in both periods.**

- Best in 2017–26: emerging markets beating QQQ → QQQ up next day, +0.095% a trade (t 2.1), but +0.030%
  (t 0.7) in 2008–16. China (FXI) vs QQQ: +0.088% (t 2.0) vs −0.037%. Bitcoin vs QQQ: +0.066% (t 1.5) vs −0.063%.
  All of these are really "QQQ lagged yesterday → QQQ catches up", QQQ's own short-term reversal.
- Following risk-on moves loses: after a big up day in chip stocks (SMH), small caps (IWM) or a big VIX drop,
  QQQ tended to fall the next day. Fading those moves made money in most periods but weakly: small caps
  +0.076% / +0.036% / +0.066% a trade (2000–07 / 2008–16 / 2017–26, t 1.0 / 0.8 / 1.3), VIX +0.099% / +0.046% /
  +0.046% (t ≤ 1.1). That is the same mean reversion IBS already trades, not a new edge.
- Bonds, gold, oil, the dollar, junk bonds, Korea, Japan's next-morning close: nothing in either period.

## B. Intraday 15-minute lead-lag, 09:45–15:45 New York

| Test | Net per trade 2018–21 (t) | 2022–26 (t) | Verdict |
|---|---|---|---|
| NQ jump → BTC next 15 min, taker fees | −0.075% (−4.7) | −0.113% (−9.5) | Loses |
| Same, maker fees | +0.025% (1.6) | −0.013% (−1.1) | Small lead in 2018–21 (gross +0.045%), gone since 2022 (+0.007%) |
| BTC jump → NQ next 15 min | −0.036% (−4.1) | −0.016% (−2.0) | Loses |

## C. Overnight and weekend

| Test | Net per trade 2018–21 (t) | 2022–26 (t) | Verdict |
|---|---|---|---|
| C1 NQ day > 1% → BTC 16:00 to next 09:30, same direction | +0.128% (0.5) | −0.087% (−0.6) | No |
| C2 BTC weekend > 3% → NQ Monday 09:30–16:00 | +0.130% (0.9) | −0.090% (−0.7) | No |
| C3 BTC overnight > 2% → NQ next day 09:30–16:00 | −0.049% (−0.7) | −0.057% (−0.7) | No |

## Notes

- The Dukascopy Nasdaq-100 feed carries stale Sunday quotes; the daily-anchor tests use weekdays only.
- Markets price each other within minutes. Any lead from NQ to BTC was small in 2018–21 and has been
  traded away since.
