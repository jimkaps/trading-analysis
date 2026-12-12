# Trailing stops on every strategy (12 Dec 2026)

Scripts, outputs and full tables are in `research_2026-12-09_exits/`: `btc_trails.py`, `orb_trails.py` and
`ibs_t3_trails.py`, each with an `_output.txt` and a `_results.csv`.

## Verdict

**Keep every current exit. No trailing stop is worth adopting.** This study ran 76 new variants on 7 strategies.
Earlier studies had already tested swing trails, Parabolic SAR, 9 moving-average and VWAP trails, a chandelier
on BB-B, break-even stops and partial exits (`FINDINGS_2026-12-09_exits.md`, `FINDINGS_orb_prop.md`). This one
added the classic types those studies hadn't covered:
- a stop a fixed distance behind the best price (chandelier);
- a close-based ATR ratchet at other distances;
- a percentage trail;
- a trail that only starts after a profit;
- a trail that tightens after a profit.

| Strategy | Variants | Beat the current exit in every period | Adopt? |
|---|---:|---|---|
| ORB preset E | 13 | 0 | No. Tight trails cost $3–11k a year in 2020–26; loose ones change nothing |
| Your London ORB 211/205 | 10 | 2 (both small; see below) | No, not proven (t ≈ 1) |
| BTC SFP | 13 | 3 on R per trade | No. Each has a worse profit-to-drawdown ratio in 2022–26 and holds trades 40–80% longer |
| BTC VOL | 13 | 0 | No |
| BTC BB-B | 13 | 4 on R per trade | No. Worse profit-to-drawdown in 2 of 3 periods; % trails more than double the 2022–26 drawdown |
| IBS | 10 | 0 | No. Every trail cuts profit, by up to 100% in 2020–26 |
| T3 trend sleeve | 4 | 0 | No |

About 1 in 8 variants would beat the current exit in every period by luck alone. That's about 9 of the 76;
9 did. Every one that did also has a catch, listed below.

## Rules (fixed before running)

- **Entries are unchanged.** Each trailing stop is applied to the strategy's own trades, so only the exit
  differs.
- **Stops:** the stop only ever tightens, the original first stop is kept, and a trail move takes effect from the
  next bar.
- **Fills:** if the stop and the target fall in the same bar, the stop counts first. A bar that opens through the
  stop fills at the open.
- **Costs:** the same as each strategy's earlier tests.
  - NQ: 1 pt + $1.24 per MNQ.
  - BTC: 0.06% a side + 0.01% funding per 8h.
  - IBS: Trading 212 spread, financing and FX.
  - T3: ISA costs.
- **Periods:**
  - NQ: 2013–19, 2020–23, 2024–26.
  - BTC: spot 2017–19, perp 2020–22, perp 2022–26.
  - IBS: 2013–19, 2020–26.
  - T3: 2005–15, 2016–26.

## ORB preset E ($ a year per MNQ)

| Exit | 2013–19 | 2020–23 | 2024–26 |
|---|---:|---:|---:|
| **E: 1 × ADR stop, no trail** | **−486** | **+5,907** | **+12,824** |
| Trail 0.25 / 0.5 ADR behind best price | −634 / −488 | +2,197 / +2,632 | +2,952 / +3,092 |
| Trail 0.75 / 1.0 / 1.5 ADR | −294 / −600 / −495 | +3,012 / +5,539 / +5,889 | +8,135 / +11,898 / +13,133 |
| Same, from 5-min closes (0.25–1.0 ADR) | −677 to −244 | +2,044 to +6,193 | +1,878 to +12,217 |
| Start trailing at +0.5 ADR, trail 0.5 ADR | −185 | +6,972 | +10,608 |
| Start at +0.5 / +1.0 ADR, trail 0.5–1.0 ADR (other 3) | −489 to −416 | +5,681 to +6,372 | +11,603 to +12,155 |

ORB E makes its money on a few trend days. A trail tight enough to matter takes you out of them. "Start at +0.5
ADR, trail 0.5" helps in 2013–19 and 2020–23 but costs $2.2k a year in 2024–26. That's the same pattern as the
break-even stop in the 9 Dec study.

## Your London ORB 211/205 ($ a year per MNQ)

This rebuild gives 1,959 trades and +$33.5k from May 2019 to Nov 2026. The 11 Dec rebuild gave 1,953 trades and
+$35.3k; TradingView gives 1,898 trades and +$36.1k.

| Exit | 2013–19 | 2020–23 | 2024–26 |
|---|---:|---:|---:|
| **Current: 211 stop, 205 target** | **−1,291** | **+5,620** | **+4,164** |
| Trail 100 / 150 / 211 pts, target kept | −1,457 / −1,272 / −1,344 | +1,488 / +2,608 / +5,259 | −1,176 / −1,115 / +2,340 |
| Trail 100 / 150 / 211 / 300 pts, no target | −1,455 / −1,184 / −1,257 / −1,204 | +1,760 / +3,658 / +5,374 / +5,481 | −243 / +672 / +4,136 / +6,280 |
| Start at +100, trail 100 pts, no target | −1,191 | +5,536 | +3,622 |
| Start at +100, trail 150 pts, no target | −1,232 | +6,491 | +4,630 |
| No target, no trail (reference) | −1,204 | +5,776 | +6,845 |

- **Dropping the 205 target** beats the current rule in all three periods, but most of the gain is 2026
  (+$6.9k). The other years are within a few hundred dollars. The t-statistic of the difference is 1.05, the
  2020–23 drawdown is worse ($5.6k vs $4.4k), and before 2018 the target was rarely reached.
- **Start at +100, trail 150, no target** also wins in all three periods, by $59 / $870 / $466 a year (t 0.75).
- Neither is proven. A target also helps with a prop firm's consistency rule. Keep 211/205. If you want to try one
  of them, paper-trade it alongside.

## BTC 4h legs (R per trade, net)

| Leg | Exit | 2017–19 | 2020–22 | 2022–26 | Total R ÷ worst drawdown (3 periods) |
|---|---|---:|---:|---:|---|
| SFP | **Current: close − 2 ATR ratchet** | **0.23** | **0.25** | **0.30** | **1.9 / 3.6 / 6.6** |
| SFP | Close − 3 ATR ratchet | 0.54 | 0.29 | 0.32 | 4.3 / 2.7 / 4.3 |
| SFP | No trail until +1R, then chandelier 3 ATR | 0.28 | 0.34 | 0.34 | 2.1 / 3.8 / 4.6 |
| SFP | No trail until +2R, then chandelier 3 ATR | 0.40 | 0.27 | 0.31 | 3.0 / 2.5 / 2.7 |
| VOL | **Current: close − 2.5 ATR ratchet** | **0.76** | **0.29** | **0.45** | |
| VOL | Best alternative (15% trail) | 1.23 | 0.47 | 0.34 | Loses in 2022–26, as do all 13 |
| BB-B | **Current: middle-band trail** | **1.28** | **0.77** | **0.84** | **16.9 / 8.5 / 10.2** |
| BB-B | Close − 3 ATR ratchet | 1.50 | 0.85 | 0.94 | 13.1 / 8.0 / 9.9 |
| BB-B | 5% / 10% / 15% trail | 1.31–1.48 | 0.82–1.29 | 0.90–1.02 | 7.9–8.9 / 7.0–9.9 / 4.6–8.7 |

- **The wider trails earn more per trade only because they hold longer** (SFP: 25–30 bars vs 17–18). That makes
  the drawdowns deeper, and profit divided by worst drawdown is lower in the live period (2022–26) for every
  winner.
- **The test overstates the wider trails.** It keeps the same entries, so it ignores the trades a longer hold
  would have blocked.
- **Tightening to 1 ATR after a profit is the worst idea on every leg**, costing 0.1–0.7R a trade. As before,
  these legs pay for their losers with a few long runs, and anything that cuts those runs loses.

## IBS (£2,000 a trade, 15:50)

| Exit | £/yr 2013–19 | £/yr 2020–26 | Worst drawdown | Score (£/yr per £1k drawdown) |
|---|---:|---:|---:|---:|
| **Current: next 15:50 close** | **139** | **234** | **£182 / £220** | **764 / 1,060** |
| Trail 0.5–2 ATR from best 15:50 price, max 5 or 10 days | 103–145 | −15 to +66 | £311–378 / £396–609 | 280–466 / −25 to 164 |
| Same, without the Friday exit | 159–295 | 68–103 | £304–491 / £735–843 | 325–973 / 81–141 |

IBS profits from a one- or two-day bounce. Holding on with a trailing stop just gives the bounce back: 2020–26
profit falls by 55–100% and drawdowns double or triple.

## T3 trend sleeve (£2,000)

| Exit | £/yr 2005–15 | £/yr 2016–26 | Score |
|---|---:|---:|---:|
| **Current: monthly 12-month rule** | **171** | **157** | **766 / 609** |
| Also sell on a 5% / 10% / 15% / 20% drop from the peak | 87–163 | 95–136 | 341–689 / 352–458 |

A trailing stop sells after a dip that the monthly rule would have sat through, and it can't buy back until the
next month end. It is worse at every setting.

## Caveats

- The BTC and ORB comparisons keep the same entries. In reality a longer-held trade blocks later signals, which
  would make the wider trails look worse still.
- Data: Dukascopy Nasdaq-100 index (not futures), Binance BTC (not Phemex), Yahoo daily for T3.
- The London rule uses a fixed 211-point stop and 205-point target. NQ has roughly tripled since 2013, so before
  about 2018 those distances were very wide and the target was rarely reached.
