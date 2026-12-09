# Exit methods not tested before (9 Dec 2026)

**Verdict: keep every strategy's current exit.** 166 new exit variants were run on five strategies: the three
BTC 4h legs, IBS and NQ ORB E. The methods were swing-structure stops, Parabolic SAR, exits that switch with the
volatility regime, partial profits and break-even stops. None beat the current exit cleanly in every period.
The few that won on profit per trade either made the drawdown worse or won mainly in one period. Fewer of them
passed than chance alone would produce.

Scripts and full tables: [`research_2026-12-09_exits/`](research_2026-12-09_exits/)
(`btc_exits.py`, `ibs_exits.py`, `orb_exits.py`, each with an `_output.txt` and `_results.csv`).

## What was tested and how

The rules and settings were written into each script before it ran.

- **Entries fixed.** Each method is applied to exactly the trades the current exit takes, so the comparison is
  paired: the same trades with a different exit. (An earlier exit could free a leg for an extra trade; that
  effect is ignored.)
- **Costs.** BTC: 0.06% fee a side and 0.01% funding per 8h. IBS: CFD costs (spread, financing, FX). NQ: 1 point
  + $1.24 per MNQ round trip.
- **Fills.** When a stop and a target fall in the same bar, the stop counts first. A gap through the stop fills
  at the open. Trail and break-even moves act from the next bar.
- **Periods.** BTC: Binance spot Aug 2017 – Dec 2019, perp 2020 – Nov 2022, perp Dec 2022 – Nov 2026. IBS (QQQ
  daily): 2001–14 and 2015–26. NQ: 2014–19, 2020–23, 2024–26.
- **Pass mark.** A method has to beat the current exit in **every** period. With no real effect, about 1 in 8
  variants passes three periods by luck.

| Family | What it does | Settings |
|---|---|---|
| Swing trail | Stop ratchets to the last confirmed swing low (high for shorts), minus a small buffer | n = 2–8 bars each side; NQ on 5- and 15-min bars |
| Swing initial stop | First stop at the last swing low instead of the ATR / ADR stop | same |
| Parabolic SAR | Stop follows SAR, started at the normal first stop | step / max 0.01/0.1, 0.02/0.2, 0.03/0.3 |
| Regime: wider or tighter | Volatility vs its 1-year median at entry. Wider stop when volatile and tighter when calm, or the reverse | × 1.1 – 1.75 |
| Regime: switch exit | Add a take-profit, or switch to SAR, only in high- (or low-) volatility regimes | 3R (BTC), 0.5 × ADR (NQ) |
| Partial profit | Take 33% or 50% off at a target, the rest on the normal exit | BTC 1/2/3R; NQ 0.25/0.5/1 × ADR; IBS 0.5/1 × ATR |
| Break-even | Stop to entry + costs once the trade is ahead by a set amount | BTC 1/1.5/2R; NQ 0.25/0.5/1 × ADR |
| Partial + break-even | Both together | |

## 1. BTC 4h legs: SFP, VOL, BB-B (39 variants × 3 legs × 3 periods)

Current exits: SFP 2 × ATR / VOL 2.5 × ATR, ratcheted to close − k × ATR at each 4h close, 60-bar time exit;
BB-B max(1.5 × ATR, middle band), trailed to the middle band, 100 bars.

**Current exit, R per trade after costs** (R = profit ÷ amount risked):

| Leg | 2017–19 | 2020–22 | 2022–26 |
|---|---|---|---|
| SFP | +0.23 (88 trades) | +0.25 (115) | +0.30 (168) |
| VOL | +0.76 (44) | +0.29 (73) | +0.45 (132) |
| BB-B | +1.28 (75) | +0.77 (90) | +0.84 (142) |

**Median change in R per trade vs the current exit, by family:**

| Family | SFP | VOL | BB-B |
|---|---|---|---|
| Swing trail (n 2–8) | −0.12 to −0.16 in 2 of 3 periods | +0.11 / +0.14 / **−0.15** | +0.55 / +0.08 / +0.00 |
| Swing initial stop | −0.01 to −0.29 | −0.04 to −0.18 | −0.45 to −0.63 |
| Parabolic SAR | −0.06 to −0.20 | −0.16 to −0.48 | −0.22 to −0.51 |
| Regime wider when volatile | −0.02 to −0.07 | −0.01 / +0.01 / +0.10 | +0.24 / +0.06 / +0.23 |
| Regime tighter when volatile | −0.00 to −0.11 | −0.13 / +0.01 / −0.13 | +0.04 / −0.25 / −0.23 |
| Regime take-profit or SAR switch | −0.02 to −0.11 | −0.06 to −0.24 | −0.11 to −0.40 |
| Partial profits | −0.05 to −0.10 | −0.09 to −0.18 | −0.19 to −0.35 |
| Break-even at 1–2R | 0.00 (no effect) | +0.00 to +0.02 | +0.02 / −0.00 / **−0.42** |
| Partial + break-even | −0.06 to −0.15 | −0.14 to −0.23 | −0.22 to −0.67 |

**The 9 of 117 variants that beat the current exit in all three periods** (about 15 would by chance), and why
none is adopted:

| Variant | Gain in R per trade | Why not |
|---|---|---|
| BB-B wider stop when volatile, tighter when calm (× 1.25 / 1.5 / 1.75) | +0.03 to +0.47 | The worst drawdown in 2022–26 doubles (11.6R → 23–33R), so profit per unit of drawdown gets worse (10.2 → 5.7–6.2). In the luck check, random regime labels did as well in 2017–19 and 2020–22 (30–38% and 12–16% of draws as good); only 2022–26 stood out |
| BB-B swing trail (n 5, 6, 8) instead of the middle band | +0.55 to +0.67 in 2017–19, then +0.10 to +0.28 and +0.06 to +0.11 | t of the gain 0.3–1.2; n 4 loses in 2022–26; drawdown up and profit per unit of drawdown lower in 2022–26. Mostly one early period |
| VOL wider/tighter × 1.1 | +0.02 to +0.19 | Neighbours (× 1.25–1.75) fail; random regime labels did as well (29%, 11%, 60% of draws) |
| VOL break-even at 1R | +0.01 to +0.02 | Real but tiny: the current ratchet already reaches break-even after a 1R move. Not worth a bot change |

What stands out: **partial profits, SAR and swing initial stops lose on every leg in every period.** They cut the
few large trend trades that make these legs pay. That matches the earlier finding that a chandelier trail lost to
the middle band on BB-B, and that trailing from the highest high made SFP look like 0R.

## 2. IBS app rule (14 variants, QQQ daily, filled at the 16:00 close)

Score = £ a year per £1,000 of worst drawdown, at £2,000 a trade.

| Exit | Score 2001–14 | Score 2015–26 |
|---|---|---|
| **Current: next close** | **743** | **756** |
| Structure stop: signal-day low / 3-day / 5-day low | 95–122 | 492–632 |
| 1–2 × ATR stop, only when volatile | 293–444 | 533–824 |
| 1–2 × ATR stop, only when calm | 677–838 | 641–721 |
| Exit on close > yesterday's high, only when volatile / only when calm | 603 / 229 | 719 / 1,044 |
| Exit on close > yesterday's high, always | 265 | 1,012 |
| Half off at +0.5 / +1 × ATR | 625 / 692 | 647 / 709 |

**None is better in both periods.** Structure stops are the worst: IBS buys near the day's low, so the stop sits
too close and gets hit by normal noise. The "close above yesterday's high" exit repeats the 1 Dec result: it wins
on 2015–26 at the 16:00 close and loses on 2001–14. The app can't see the close anyway.

## 3. NQ ORB preset E

ORB_PLACEHOLDER

## Caveats

- 166 variants in all. At that count, a few pass every period by luck. The pass rate here was below what luck
  would give.
- BTC: Binance prices, not Phemex; fees and funding approximate. The legs are rebuilt (SFP+VOL matches 262 of 298
  TradingView trades). BB-B's starting stop is often the middle band, close to entry, so its R figures are large.
- IBS: daily QQQ filled at 16:00, not the app's 15:50. That overstated profit by about 20% earlier. It is used
  here only to compare exits.
- NQ: Nasdaq-100 index prices (Dukascopy), not futures; ADR from 00:00–21:00 London.
- With fixed entries, an exit that frees a leg earlier can't take an extra trade. That would help the
  tighter exits slightly, but not enough to change any verdict here.
