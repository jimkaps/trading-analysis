# Gaps in the research (22 Dec 2026)

**Verdict:** entry signals are covered very thoroughly; don't look for new ones. The gaps are in what happens when a coin
collapses, how much the BTC strategies overlap, and live proof. Based on the main documents and most (not all) findings files,
plus the checks below. Scripts and outputs: [`research_2026-12-22_gap_review/`](research_2026-12-22_gap_review/).

**Update, later on 22 Dec:** most of these gaps have since been tested or closed: [FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md).

## 1. The wick catcher was never tested on a coin that died

The study's list is "large coins of 2022", which leaves out LUNA and FTT. The deep rule (buy 4% below the last 1-minute close,
sell at that close, else after 120 minutes) was run unchanged on Binance perp 1-minute bars, $1,000 a trade
(`wick_outside_coins.py`):

| Test | Trades | Average | Wins | Worst closed / open | Total |
|---|---|---|---|---|---|
| LUNA, May 2022 | 66 | −730 bp | 77% | −80% / −85% | **−$4,821** |
| FTT, Nov 2022 | 50 | −205 bp | 72% | −53% / −74% | −$1,023 |
| SRM, Nov 2022 | 22 | −143 bp | 59% | −34% / −45% | −$315 |
| 30 random other coins, 2023 – Nov 2026 | 1,801 | +113 bp, t 3.2 | 76% | −34% / −72% | +$20,291 |
| Same, 10–11 Oct 2025 only | 44 | −937 bp | 41% | −31% / −72% | −$4,125 |
| Same 30 coins, max 2 open | 798 | **+48 bp** | | closed drawdown −$1,093 | +$3,805 |

- **The edge generalises:** 28 of the 29 random coins that traded had a positive average. But it is weaker than the study's
  +176 to +184 bp, and 2025 was slightly negative (−4.5 bp).
- **A collapse is the real risk:** the rule keeps buying the same coin all the way down. One LUNA is close to the chosen mix's
  whole 2023–26 profit (+$5,340).
- **Needed before real money:** a rule that stops buying a coin that is collapsing, fixed in advance, then tested on these coins.

Limits: Binance, not Phemex; whether Phemex listed these coins was not checked. The collapse rows have no cap on open trades
across coins (one position per coin). LUNA and FTT were picked because they collapsed, so they show the size of the risk, not
how often it happens. The random coins were drawn (seed 1) from the 130 other USDT perps trading in December 2022.

## 2. BB-B is not independent of SFP+VOL

STRATEGIES.md quoted a correlation of +0.07. It was computed on P&L booked on the exact exit day. The same trades usually close
on different days, so the overlap doesn't show (`bbb_correlation.py`, Phemex, Dec 2022 – Nov 2026, closed P&L):

| BB-B against | Day | Week | Month | Quarter |
|---|---|---|---|---|
| SFP+VOL, real TradingView export | 0.08 | **0.55** | **0.62** | 0.72 |
| SFP+VOL, live-rules rebuild | 0.25 | 0.60 | 0.51 | 0.54 |
| VOL leg only | 0.36 | 0.77 | **0.75** | 0.69 |
| SFP leg only | 0.05 | 0.28 | 0.14 | 0.18 |

This agrees with the 9 Dec split test (BB-B and VOL 0.81 a month in 2023–26). Give the three legs one shared risk limit before
starting BB-B.

## 3. Almost no live evidence

The repo has notes on two BTC bot trades and no fill log for any strategy. It is still unknown which trailing stop the live
Phemex bot uses; the wrong one takes SFP from about +0.38R to 0R a trade. Needed: Phemex order history or
`trades_journal.jsonl`, Trading 212 history, Lucid trade history.

## 4. Lucid prop mode: the figures need context

| Prop mode (2/2 MNQ, $1,200 evaluation cap) | Net per year |
|---|---|
| `prop_optimize.py`, 2020–26 (the figure in STRATEGIES.md) | $7,270 |
| Split test, 2018–22 / 2023–26 | $4,292 / $7,959 |
| One continuous account, 2020–26 ($40,143 in total) | ≈ $5,800 |
| 2014–19, prices scaled ×4.5 to today's dollar risk | +$2,728 |
| 2013–19, actual prices | −$338 **in total** |

These models differ (start dates, how intraday losses are checked), so read them as a range. The 11 Dec one-account study
($4,900 → $6,000) is a different plan: no evaluation cap and $115 an evaluation. Payout and breach rules remain unconfirmed.

## 5. Early-close days: fixed in the scripts later on 22 Dec, not yet in TradingView

**Update:** `nq_orb_prop.pine` and `nq_orb_strategy.pine` now close at 12:55 New York on early-close days, and at the first bar
after the reopening if trading stops unexpectedly. Dates match the checked list in `mp80_rule_strategy.pine` and the exchange
calendar for 2023–27; the exit logic passes `test_early_close.py`, which the old logic fails. Not compiled in TradingView yet, and it
takes effect only once the script is pasted in and the alert recreated. What was wrong:

`nq_orb_prop.pine` only exited on a bar that reached 15:55 New York. On early-close days no such bar exists, so the trade stayed
open. Known since November; next on **24 Dec 2026** (13:15 New York). Skip the day, or close by hand and cancel all orders.

## 6. Smaller gaps

- **IBS with Friday trades:** better in 2023–26 (£253 vs £148/yr), little difference in 2018–22. Found after the fact; the
  9 Dec split test suggested a forward test, but it is not on the open-items list.
- **T3 with other funds:** no test found in the repo. A rough, uncosted monthly check (Yahoo, not saved as a script) gave
  2015–26 Sharpe 0.38–0.94 across four other three-fund sets and 0.77 for ten funds, against 0.85 for QQQ/TLT/GLD.
- **Untested because the data costs money:** insider buying, same-day options, earnings straddles, NQ order flow. The 8 Dec
  advice not to pay still looks right.

## Next, in order

1. Before 24 December: paste the fixed ORB scripts into TradingView and recreate the alerts, or skip that day.
2. Match real Phemex fills to the live rules.
3. Write a dead-coin rule for the wick catcher, then test it on LUNA, FTT and the wider coin set.
4. Set one risk limit for SFP, VOL and BB-B before starting BB-B.
