# Exit methods not tested before, and stops/targets at chart levels (9 Dec 2026)

**Verdict: keep every strategy's current exit.** 87 new exit variants were run on five strategies (165
strategy-and-variant pairs): the three BTC 4h legs, IBS and NQ ORB E. The methods were swing-structure stops, Parabolic SAR, exits that switch with the
volatility regime, partial profits and break-even stops. None beat the current exit cleanly in every period.
The few that won on profit per trade either made the drawdown worse or won mainly in one period. Fewer of them
passed than chance alone would produce.

**Part 3 (section 5): swing stops on 1-hour bars with bigger buffers** (0.5–2 × 1h ATR, n 2/3/5, first stop / trail / both): 180 strategy-and-variant pairs, none worth using.

**Part 2 (section 4): stops and targets at chart levels** (prior-day / week highs and lows, Fibonacci, swing
points, equal-high/low liquidity pools): 40 more variants. None helps; the few level stops that edged ahead did
no better than the same stop distances given to trades at random.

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

34 variants. $ per year on 1 MNQ after costs; Nasdaq-100 1-minute data, Jun 2013 – 4 Dec 2026.

| Exit | 2014–19 | 2020–23 | 2024–26 | Worst DD 2024–26 | Years positive |
|---|---|---|---|---|---|
| **E: 1 × ADR stop, no TP, flat 15:55 NY** | **−$353** | **+$6,046** | **+$12,827** | $7,164 | 2/6, 4/4, 3/3 |
| Swing trail, 5-min bars (n 2/3/5) | −$558 to −$625 | −$459 to −$1,138 | −$565 to +$583 | | 0–1 of 6, 0–1 of 4 |
| Swing trail, 15-min bars (n 2/3/5) | −$250 to −$603 | −$583 to +$3,980 | −$2,831 to +$7,769 | | |
| Swing first stop (5/15-min, n 2/3/5) | −$563 to −$720 | +$1,411 to +$3,092 | +$2,567 to +$7,246 | $7.5–8.2k | |
| Parabolic SAR, 5-min | −$488 to −$699 | −$885 to +$701 | −$438 to −$1,209 | | |
| Parabolic SAR, 15-min | −$427 to −$755 | +$1,162 to +$2,363 | −$1,259 to +$8,038 | | |
| Regime wider stop when volatile (× 1.25 / 1.5) | −$391 / −$335 | +$6,030 / +$5,867 | +$12,908 / +$12,321 | $6.9k / $6.5k | |
| Regime tighter stop when volatile (× 1.25 / 1.5) | −$611 / −$629 | +$6,049 / +$5,492 | +$11,923 / +$10,051 | | |
| Regime 0.5 × ADR TP, volatile / calm only | −$523 / −$186 | +$4,621 / +$5,582 | +$8,947 / +$11,184 | | |
| Regime SAR, volatile / calm only | −$801 / −$40 | +$886 / +$4,276 | +$2,809 / +$8,809 | | |
| Half off at 0.25 / 0.5 / 1 × ADR | −$463 / −$354 / −$442 | +$4,277 / +$5,101 / +$5,837 | +$8,158 / +$10,065 / +$11,908 | | |
| Break-even at 0.25 / 0.5 / 1 × ADR | −$240 / −$43 / −$331 | +$4,793 / +$5,920 / +$5,864 | +$11,536 / +$12,292 / +$12,853 | | |
| Half off + break-even at 0.25 / 0.5 × ADR | −$406 / −$199 | +$3,650 / +$5,038 | +$7,512 / +$9,798 | | |

**No variant beats E in all three periods**, either in $ a year or in $ a year per $ of drawdown.

- **Swing trails and SAR are the worst.** On 5-minute bars they cost $5–14k a year in 2020–26 (t of the loss
  −2 to −3). They shake E out of the trend days that make all its money, the same way the 9 moving-average trails
  did.
- **Exits that help in 2014–19 cost money in 2020–26.** Break-even at 0.5 × ADR (+$310/yr in 2014–19, t 1.7) and
  SAR only in calm markets (+$313/yr) cut the losses in the bad years. They give back $125–4,000 a year in the good
  years, and 2014–19 still loses. No exit rescues 2014–19.
- **Wider stop when volatile × 1.25** is a coin toss: −$38 / −$16 / +$81 a year vs E (t ≈ 0). Not worth a change.

## 4. Stops and targets at chart levels (daily/weekly levels, Fibonacci, swing points, liquidity pools)

**Verdict: no level-based target or stop is worth using.** 40 more variants, 66 strategy-and-variant pairs.
Targets at prior-day or prior-week highs/lows, Fibonacci extensions, the next untaken swing high/low and
equal-high/low "liquidity pools" cut profit on the trend strategies. The handful of level stops that edged ahead
did no better than the same stop distances assigned to trades at random. On those trades the level itself
added nothing.

Scripts: `btc_levels.py`, `orb_levels.py`, `ibs_levels.py` (each with `_output.txt` and `_results.csv`).

**Rules (written into the scripts before running):**
- Levels come only from data before the entry.
- A target has to sit a minimum distance beyond the entry (BTC 0.5 × ATR, NQ 0.1 × ADR, IBS 0.1 × ATR).
  Otherwise the trade keeps its normal exit.
- A level stop is used only if it's a sensible distance away (BTC 0.5–4 × ATR, NQ 0.1–2 × ADR, IBS 0.1–4 × ATR).
  Otherwise the normal stop is used.
- **Luck check:** each variant is re-run 200 times with the trades' level distances shuffled between trades.
  If the real levels don't beat their own shuffled distances, the level isn't doing the work.

| Level | Targets | Stops |
|---|---|---|
| Daily / weekly | Prior-day high, prior-week high, nearest of prior-day high / close, prior-week high and today's open | Prior-day low, prior-week low (minus a small buffer) |
| Fibonacci | Extensions 1.272 / 1.618 (2.0 on NQ) of the last swing (BTC) or the opening range (NQ); retracements 0.382 / 0.5 / 0.618 of the down leg (IBS) | Retracements 0.618 / 0.786 (BTC), 0.382 / 0.618 into the range (NQ); extensions 1.272 / 1.618 below the down leg (IBS) |
| Peaks and lows | Nearest untaken swing high (BTC 4h, 30 days; NQ 15-min, 5 days; IBS daily, 20 days) | Nearest untaken swing low behind the entry |
| Liquidity pools | Nearest pair of untaken equal highs | Nearest pair of untaken equal lows |

For shorts the levels are mirrored (prior-day low as the target, and so on).

### BTC 4h legs (13 variants × 3 legs × 3 periods)

| Change in R per trade vs the current exit | SFP | VOL | BB-B |
|---|---|---|---|
| Prior-day / prior-week / nearest daily-level target | −0.09 to −0.29 | −0.26 to +0.05 | 0.00 to −0.73 |
| Fib extension targets 1.272 / 1.618 | −0.08 to −0.31 | −0.38 to +0.01 | −0.55 to +0.03 (1.272 used on 2–8% of trades) |
| Swing-high target | −0.13 to −0.34 | −0.15 to −0.31 | −0.11 to −0.73 |
| Equal-highs target | −0.04 to −0.24 | −0.03 to −0.09 | −0.18 to +0.02 |
| Prior-day / prior-week low stop | −0.15 to +0.21 | −0.11 to +0.02 | −0.38 to +0.01 |
| Fib 0.618 / 0.786 stop | −0.03 to +0.11 | −0.04 to +0.17 | −0.15 to −0.39 |
| Swing-low / equal-lows stop | −0.06 to −0.00 | −0.10 to +0.02 | −0.24 to +0.02 |

- **Every target loses** on SFP and BB-B in nearly every period. On VOL, the best target result is a prior-day
  high target in 2020–22 (+0.05R); it loses in the other two periods.
- **3 of 39 beat the current exit in all three periods** (about 5 would by luck):
  - VOL with a fib 0.618 stop: +0.03 / +0.10 / +0.17R on about 77% of trades. But shuffled distances did as well
    27–34% of the time, so the gain comes from the stop distance, not the Fibonacci level.
  - SFP with a fib 0.786 stop: +0.01 to +0.05R, used on only 8–12% of trades.
  - VOL with an equal-lows stop: +0.00 to +0.02R, used on 4–16% of trades.

### NQ ORB preset E (14 variants)

$ per year on 1 MNQ after costs.

| Variant | 2014–19 | 2020–23 | 2024–26 | Luck (share of shuffled draws as good) |
|---|---|---|---|---|
| **E (no target, 1 × ADR stop)** | **−$353** | **+$6,046** | **+$12,827** | |
| Target prior-day high / low | −$13 | +$4,089 | +$8,916 | 0.05 / 0.76 / 0.48 |
| Target prior-week high / low | −$809 | +$5,483 | +$11,589 | |
| Target nearest daily level | −$179 | +$2,606 | +$9,085 | |
| Target fib 1.272 / 1.618 / 2.0 of the range | −$348 / −$715 / −$642 | +$5,900 / +$4,528 / +$917 | +$10,080 / +$7,619 / +$4,170 | |
| Target swing high (15-min) | −$320 | +$4,720 | +$9,495 | |
| Target equal highs | −$240 | +$5,332 | +$13,125 | 0.34 / 0.36 / 0.02 |
| Stop prior-day low / prior-week low | −$247 / −$335 | +$4,868 / +$5,282 | +$8,623 / +$12,777 | |
| Stop fib 0.382 / 0.618 into the range | −$496 / −$385 | +$4,285 / +$1,093 | +$11,304 / +$6,647 | |
| Stop swing low / equal lows (15-min) | −$360 / −$333 | +$2,466 / +$4,351 | +$8,290 / +$8,203 | |

- **None beats E in all three periods.**
- **Prior-day high/low target:** the most interesting result. It turns 2014–19 into roughly break-even
  (+$340 a year vs E). Shuffled distances beat that only 5% of the time, so the prior-day level does matter
  there. But it costs $2,000–3,900 a year in 2020–26, the years that make the money.
- **Equal highs:** −$714 a year in 2020–23, the only period where it lost. It sits close to E, because it's
  only reached on a few days.
- **Everything else** is worse than E in 2020–26.

### IBS app rule (13 variants)

Score = £ a year per £1,000 of worst drawdown, at £2,000 a trade.

| Exit | Score 2001–14 | Score 2015–26 | Luck |
|---|---|---|---|
| **Next close (current)** | **743** | **756** | |
| Target: signal day's high | 833 | 681 | 0.05 / 0.14 |
| Target: high of the day before | 687 | 715 | |
| Target: prior-week high / 5-day high | 732 / 740 | 730 / 698 | |
| Target: fib 0.382 / 0.5 / 0.618 of the down leg | 535 / 614 / 644 | 646 / 682 / 694 | |
| Target: swing high / equal highs | 752 / 743 | 734 / 756 | |
| Stop: prior-week low | 1,025 | 700 | 0.14 / 0.90 |
| Stop: fib 1.272 / 1.618 extension | 456 / 577 | 723 / 632 | |
| Stop: equal lows | 748 | 759 | used on 4–7% of trades |

- **Only the equal-lows stop is ahead in both periods, by £1–2 a year:** it's rarely triggered.
- **Signal day's high as a target** helps in 2001–14 and hurts in 2015–26, so the period decides the result.
  This was my guess for the likeliest winner, and it didn't hold.
- **Prior-week low stop:** best in 2001–14 (it cut the 2008 losses), clearly worse in 2015–26.

## 5. Swing stops on 1-hour bars with bigger buffers

**Verdict: no.** 1-hour swing lows/highs with buffers of 0.5–2 × the 1h ATR don't beat the current exits on any
strategy. That was 36 variants per strategy, 180 strategy-and-variant pairs.

- **BTC:** 0 of 108 beat the current exit in all three periods.
- **NQ ORB:** none beats E.
- **IBS:** a stop cuts the 2013–19 drawdown but costs profit in 2020–26. The one variant with a better score in
  both periods earns less in 2020–26 and fails the luck check.

Scripts: `btc_swing1h.py`, `orb_swing1h.py`, `ibs_swing1h.py`, each with `_output.txt` and `_results.csv`.
BTC 1h data: `fetch_binance_1h.py`.

**Rules (written into the scripts before running):**
- **Swing:** a 1h bar whose low (high) is the lowest (highest) of n bars each side, usable once confirmed. n = 2, 3, 5.
- **Buffer:** k × ATR14 of the 1h bars, k = 0.5, 1.0, 1.5, 2.0. Typical NQ 1h ATR is about 89 points, against an
  ADR of about 478.
- **First stop:** the first stop goes at the most recent confirmed 1h swing low below the entry, minus the buffer.
  It is used only within sensible bounds (BTC and NQ: 0.25–3 × the normal stop; IBS: 0.2–3 × the daily ATR).
- **Trail:** the stop ratchets to the last 1h swing low minus the buffer at every 1h close.
- **First + trail:** both together.
- **Luck check:** first-stop variants are re-run 100 times with stop distances shuffled between trades.

**How each strategy was simulated:**
- **BTC:** entries fixed, simulated on Binance 1h bars. The 1h simulation reproduces the 4h results of the
  current exits to ±0.002R.
- **NQ:** minute by minute.
- **IBS:** rebuilt on Nasdaq-100 1-minute data at the real 15:50 decision time, with stops checked overnight.
  It reproduces the 1 Dec result: 0.36% per trade, t 4.3, 26 trades a year, vs 0.35%, t 3.9. After a stop-out
  the rule can buy again at a later 15:50.

### BTC 4h legs: change in R per trade vs the current exit (median across the 12 settings, then min to max)

| Leg | Mode | 2017–19 | 2020–22 | 2022–26 |
|---|---|---|---|---|
| SFP | First stop | +0.08 (−0.31 to +0.27) | +0.08 (−0.16 to +0.31) | **−0.10 (−0.18 to −0.06)** |
| SFP | Trail | −0.15 | −0.19 | −0.20 |
| SFP | First + trail | −0.11 | −0.18 | −0.19 |
| VOL | First stop | −0.06 | −0.09 | −0.11 |
| VOL | Trail | −0.55 | −0.06 | −0.22 |
| VOL | First + trail | −0.56 | −0.18 | −0.22 |
| BB-B | First stop | −0.54 | −0.32 | −0.38 |
| BB-B | Trail | −0.49 | −0.50 | −0.45 |
| BB-B | First + trail | −0.89 | −0.57 | −0.65 |

- **0 of 108 variants beat the current exit in all three periods**, and none had a better total R per unit of
  drawdown in all three.
- **SFP first stop is the closest.** It helps in 2017–22 but loses in every setting in 2022–26, the period the
  live rules were checked on.

### NQ ORB preset E: change in $ a year on 1 MNQ vs E

| Mode | 2014–19 | 2020–23 | 2024–26 |
|---|---|---|---|
| E ($ a year) | −$353 | +$6,046 | +$12,827 |
| First stop (12 settings) | −$65 to −$688 | −$1,963 to +$462 | −$3,239 to +$612 |
| Trail | −$597 to +$215 | −$781 to −$4,159 | −$2,212 to −$5,555 |
| First + trail | −$590 to +$226 | −$319 to −$3,880 | −$2,385 to −$5,393 |

- **None beats E in all three periods**, either in $ or in $ per unit of drawdown.
- **Trailing a 1h swing low costs $800–5,600 a year** in 2020–26. The bigger buffers lose least, but still lose.
- **The luck check is mixed.** In 2020–26 the real 1h swing levels beat randomly assigned distances (luck often
  0.00–0.20), so the swing does place the stop better than a random distance would. It just doesn't place it
  better than E's plain 1 × ADR stop.

### IBS app rule (15:50, Nasdaq-100 1-minute)

£2,000 a trade.

| Mode | £/yr 2013–19 | £/yr 2020–26 | Worst drawdown 2013–19 / 2020–26 | Score 2013–19 / 2020–26 | Trades stopped |
|---|---|---|---|---|---|
| **No stop (current)** | **£93** | **£277** | **£310 / £194** | **300 / 1,430** | 0% |
| First stop (12 settings) | £80–108 | £196–252 | £119–235 / £163–248 | 386–869 / 828–1,548 | 24–37% |
| Trail | £21–62 | £16–134 | £80–160 / £159–286 | 201–553 / 61–602 | 74–93% |
| First + trail | £19–62 | £18–138 | £80–160 / £165–281 | 180–567 / 72–630 | 74–93% |

- **A 1h swing first stop cuts the 2013–19 drawdown by up to two-thirds.** All 12 settings scored better there.
- **But every setting earns less in 2020–26**, by £25–80 a year at £2,000 a trade.
- **Only n 5 with a 0.5 ATR buffer scores better in both periods** (869 / 1,548 vs 300 / 1,430). Its neighbours
  don't, and shuffled stop distances did as well 20% and 13% of the time. Any stop of a similar size would do the
  same; the swing level adds nothing.
- **Trailing stops close 74–93% of trades early** and wipe out most of the edge (t 0.4–2.3 in 2020–26, vs 4.1
  with no stop).
- This matches the earlier finding: a stop on IBS trades profit for a smaller drawdown in some periods. Keep the
  rule without a stop. If a smaller drawdown matters more than profit, size down instead.

## Caveats

- 165 strategy-and-variant pairs in all. At that count, a few pass every period by luck. The pass rate here was below what luck
  would give.
- BTC: Binance prices, not Phemex; fees and funding approximate. The legs are rebuilt (SFP+VOL matches 262 of 298
  TradingView trades). BB-B's starting stop is often the middle band, close to entry, so its R figures are large.
- IBS: daily QQQ filled at 16:00, not the app's 15:50. That overstated profit by about 20% earlier. It is used
  here only to compare exits.
- NQ: Nasdaq-100 index prices (Dukascopy), not futures; ADR from 00:00–21:00 London.
- With fixed entries, an exit that frees a leg earlier can't take an extra trade. That would help the
  tighter exits slightly, but not enough to change any verdict here.
