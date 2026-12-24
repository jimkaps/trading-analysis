# Strategies in use (as of 24 Nov 2026, execution notes 1 Dec 2026, SFP check and BB-B script 9 Dec 2026, corrections 22 Dec 2026)

> **Correction (4 Dec 2026): do not drop the SFP leg on these results.** The weak SFP figures come from a Python rebuild, not the live rules. See [the correction](CORRECTION_2026-12-04_sfp.md).

Four strategies are live or being set up. Everything else has been retired (list at the end).
Backtest details and the tests behind each decision are in [FINDINGS_2026-11-24.md](FINDINGS_2026-11-24.md).
Planned changes: [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md).

| Strategy | Market / account | Code | Alerts |
|---|---|---|---|
| **1. NQ ORB, preset E** | MNQ futures, own account / reference (on Lucid use 4) | `nq_orb_strategy.pine` (TradingView "NQ Opening Range Breakout (A/B/C/D)", version 5) | TradingView alert "NQ ORB E": app, email and pop-up |
| **2. IBS, phone-app rule** | US Tech 100 CFD, Trading 212 (by hand) | Android app "IBS Assistant": repo `jimkaps/android_kernel_samsung_crespo`, branch `claude/sharp-franklin-o9bmsa` | The app's own phone notifications |
| **3. BTC 4h SFP + VOL** | BTCUSDT perpetual, Phemex (automated bot, runs elsewhere) | TradingView "BTC 4h SFP+VOL" version 1; the bot's code is not in this repo | TradingView alert on PHEMEX:BTCUSDT.P 4h: app only (cross-check of the bot) |
| **4. NQ ORB E, Lucid prop mode** | MNQ futures, Lucid Flex 50K | `nq_orb_prop.pine` (TradingView "NQ ORB E - Lucid prop") | TradingView alert "ORB E prop": app, email and pop-up |

## 1. NQ ORB, preset E

- **Rules:** range 07:30–08:30 London; buy-stop at the range high, sell-stop at the low, first fill only;
  stop 1 × 14-day average daily range; no take-profit; flat at 15:55 New York.
- **TradingView:** on the "Unnamed" layout, MNQ1! 5-minute. Version 5 adds alerts (range set, entry filled,
  stop-loss / take-profit / time exit) and plots the open trade's entry, stop and target. Slippage 2 ticks per side.
- **Alert:** "NQ ORB E", condition "Order fills and alert() function calls", message
  `{{strategy.order.alert_message}}`, no expiry. Recreate it if the script is saved again.
- **Backtest, 1 MNQ:** +$55.6k over Jun 2013 – Nov 2026, max drawdown $7.2k. All of it since 2020;
  2013–19 lost $3k and no nearby setting worked then.
- **Lucid:** Flex fits best. 2020–26: Flex 50K 2/1 (eval/funded MNQ) ≈ $3.5k/yr, worst drop $794;
  Flex 50K 3/3 ≈ $6.0k/yr; Flex 150K 5/2 ≈ $6.5k/yr. Every plan loses money on 2014–19.
- **On Lucid, run strategy 4 instead** (same trades, prop-specific management). Plain E stays the reference and
  the version for an own account, where a profit cap would cut the big days that make its money.

## 2. IBS, phone-app rule

- **Rules:** decide 10 minutes before the US close; buy if (IBS today < 0.3 and yesterday < 0.3) or IBS today
  < 0.1 or RSI(2) < 10; never buy on a Friday; exit at the next close unless the signal fires again; no stop.
- **Size:** £500 per trade for a 30-day trial, then £2,000 if real costs are ≤ 0.05% per trade (≈ +£180/yr).
- **Backtest, 1 MNQ equivalent:** +$33.4k over 2013–26 (+$2,487/yr), max drawdown $3.0k, no losing year.
- **At the real 15:50 decision time (1 Dec 2026, Nasdaq-100 1-minute, CFD costs):** £182/yr at £2,000 a trade,
  worst drop −£180, 13 of 14 years positive (2026 −£50), t = 3.9. Best of 7 IBS methods compared
  ([FINDINGS_2026-12-01_ibs_methods.md](FINDINGS_2026-12-01_ibs_methods.md)). Bot + backtester:
  [`ibs-trader/`](ibs-trader/README.md) (can't place CFD orders: keep the app).
- **Not for Lucid:** it holds overnight, and prop accounts must be flat each day.
- **Open items:** the app's signing key is committed publicly (move it to a GitHub secret); confirm whether
  Trading 212's £ order box is position value or margin before the first trade.

## 3. BTC 4h SFP + VOL

- **Rules:** two halves of the risk. SFP: a wick through the 20-bar low (high) that closes back inside, with the
  EMA 50/200 trend. VOL: volume > 2 × its 50-bar average and body > 0.8 × ATR, with the trend. ATR trailing stops
  (2 × and 2.5 ×), 60-bar time exit, 1% risk, max 3× leverage, smaller in volatile markets.
- **Rule details that matter** (confirmed 9 Dec by matching 262 of the 298 TradingView trades,
  [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md)): the trend also needs **close above (below) the EMA200**;
  ATR is TradingView's `ta.atr` (Wilder); the stop starts at k × ATR from entry and is **ratcheted at each 4h close to
  close − k × ATR**, never trailed from the highest high. With a highest-high trail the SFP leg drops from +0.38R to
  ~0R a trade. `execution/bot/sfp_vol_bot.py` follows the live rules since 9 Dec 2026 (it used the highest-high trail
  before).
- **The SFP leg:** 161 of the TradingView trades, +$3,665, positive every year 2023–26: keep it. Random entries with
  the same trend filter and stops do about as well, so think of it as a second trend-following leg (it diversifies
  BB-B: monthly correlation 0.08), not a special pattern.
- **Backtest ($10k, Dec 2022 – Nov 2026, TradingView):** 298 trades, +$7,970, profit factor 1.87,
  max drawdown $822, every year positive. Live since 7 Nov 2026: one trade, −$13.
- **Execution (planned, 1 Dec 2026):** switch entries to maker first: post-only limit 1 tick better than the 4h
  close, market order for the rest after 60 s, never skip a trade (`execution/bot/maker_entry.py`, drop-in;
  `execution/bot/sfp_vol_bot.py` is a full reference bot). Set the stop from the actual fill price; trigger
  stops on last price. Replayed on 1-second data: +$1.33 a trade (0.034%) at 1% risk on $10k, positive every
  year 2023–26; on the TradingView trades $7,970 → ~$8,370. Test on Phemex testnet first, then check after
  ~30 live entries ([execution/bot/README.md](execution/bot/README.md)).

## 4. NQ ORB E, Lucid prop mode

Preset E with the account management optimized for Lucid Flex 50K (`prop_optimize.py`, findings in
[FINDINGS_orb_prop.md](FINDINGS_orb_prop.md), last section). **Same entries, stops and exits as E.**

**How it works**

| | Evaluation | Funded |
|---|---|---|
| Contracts | 2 MNQ | 2 MNQ |
| Daily profit cap | **$1,200**: a take-profit that closes the day's trade once it's up $1,200 after costs | None |
| Why | Lucid needs best day ≤ 40% of total profit. With the cap no day can exceed $1,200 = 40% of the $3,000 target, so one big trend day can't push the pass out to $6,000+. Profit beyond the target is worth nothing in an evaluation anyway. | No consistency rule once funded, so E keeps its big days, which is where its profit comes from. |

**Backtest, Lucid Flex 50K, net per year after all fees** (start dates every 2 months):

| | Plain E (2 eval / 1 funded) | **Prop mode** |
|---|---|---|
| 2020–26, typical start | $3,949 | **$7,270** |
| 2020–26, worst start | $3,455 | **$6,075** |
| 2014–19 (E had no edge), **prices scaled ×4.5 to today's dollar risk** | −$249 | **+$2,728** |
| Evaluations bought 2020–26 | 68 | 96 |

Part of the gain is Lucid's pricing rather than E: with random trade direction the same plan still nets about
+$2.2k/yr in the model ($88 resets, 90% payouts). That holds only while Lucid keeps these rules.

**Read this table with care (corrected 22 Dec 2026, [FINDINGS_2026-12-22_gap_review.md](FINDINGS_2026-12-22_gap_review.md)).** $7,270 is one
estimate, not the expected income. Other runs of the same prop mode gave $4,292/yr (2018–22) and $7,959/yr (2023–26), and
one continuous account made about $5,800/yr over 2020–26. **Plan on roughly $4–8k in years when E works.** The 2014–19
figure is not what the account would have earned then: at actual prices, 2013–19 lost $338 in total. Lucid's payout and
breach rules are still unconfirmed.

**Automated option (1 Dec 2026, not live yet):** the same script can send the orders itself through
TradersPost (market entry with the stop-loss and target attached at the broker, flatten at 15:55 New York),
so the daily steps below happen without you. Input "Send orders to TradersPost" (default off). Setup,
paper test, roll dates and what can go wrong: [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md).

**Process (by hand)**

*Set up (once)*
1. In TradingView, add `nq_orb_prop.pine` ("NQ ORB E - Lucid prop") to an MNQ1! 5-minute chart. Inputs:
   Account phase **Evaluation**, contracts 2 / 2, cap **1200**.
2. Create the alert: condition "Order fills and alert() function calls", message
   `{{strategy.order.alert_message}}`, no expiry. Turn off the plain "NQ ORB E" alert so you don't get two sets.
3. Buy a Lucid Flex 50K evaluation with the coupon (≈ $88). Leave the optional daily loss limit off and the
   consistency at 40%.

*Every trading day*
4. At 08:30 London the "range set" alert gives the levels. Place a buy-stop at the range high and a sell-stop at
   the range low, 2 MNQ each, one-cancels-other, each with its stop-loss (and, in the evaluation, the take-profit
   at the cap level) from the alert.
5. When one side fills, cancel the other. Don't move the stop or target.
6. At 15:55 New York close anything still open (the alert tells you). Lucid flattens at 16:45 New York anyway.
   - **Early-close days: be flat by 12:55 New York** (17:55 London most of the year). CME stops at 13:00 or 13:15 on US
     holidays, the day after Thanksgiving, Christmas Eve and around 4 July. Since 22 Dec 2026 both ORB scripts close the
     trade at 12:55 on these days, and the morning alert starts with "EARLY CLOSE TODAY". Next: **24 Dec 2026**, then
     18 Jan and 15 Feb 2027. One-off closures go in the input "Extra early-close dates".
   - **This works only after you paste the new script into TradingView, save it and recreate the alert.** Until then no exit
     alert comes on these days (seen live on 26 and 27 Nov 2026): skip them, or close by hand and cancel all orders.
   - The new version passes `test_early_close.py` but has not been compiled in TradingView yet.

*Evaluation*
7. Pass = $3,000 profit with best day ≤ 40% (the cap guarantees that part); usually at least 3 trading days.
8. If the balance hits the trailing floor, the evaluation is failed: reset it (≈ $88) and carry on the next day.

*Once funded*
9. Change the input to **Funded** (cap off) and **recreate the alert**: TradingView alerts keep the inputs they
   were created with.
10. Request a payout once there are 5 days of ≥ $150 profit since the last one and the cycle is positive:
    up to 50% of profit, max $2,000, min $500; you get 90%.
11. After 5 payouts Lucid moves the account to live; re-check the live rules before trading it.
12. If the funded account busts: buy a new evaluation, switch the input back to **Evaluation**, recreate the alert.

*When to stop*
13. Monthly: keep a paper ledger of ORB E at 1 MNQ. Stop (own account and Lucid, no new evaluations) when it is
    further below its peak than one normal yearly swing (≈ $9,300 per MNQ in Dec 2026); restart when it wins back
    half the drop. Ignore evaluation streaks: 12–16 in a row without a payout is normal even with a real edge.
    See `FINDINGS_2026-12-10_orb_stop_rule.md`.

## Monthly stop check (all live strategies, 10 Dec 2026)

**Automated since 24 Dec 2026:** `python3 monthly_check/check.py` keeps the ledgers and applies the rules below. On Phemex prices the BTC stop
level is about 22 R (the 27 R below is from Binance prices).

Keep a paper ledger of each strategy at a fixed size (ORB E 1 MNQ, IBS £2,000 a trade, BTC in R) and check it on
the last trading day of each month:

| Strategy | Stop when | Restart when |
|---|---|---|
| ORB E (own account and Lucid) | below peak by more than one normal yearly swing (≈ $9,300 per MNQ) | ledger wins back half the drop |
| IBS | last 12 months negative **and** below peak by more than one yearly swing (≈ £197 per £2,000) | ledger's 12 months positive |
| BTC SFP+VOL | last 12 months negative **and** below peak by more than one yearly swing (≈ 27 R) | ledger's 12 months positive |

Yearly swing = stdev of daily P&L over the last year × √(days in a year); recheck each January. Status 30 Nov 2026:
all on; IBS on watch (12 months −£17, £131 below peak). See `FINDINGS_2026-12-10_orb_stop_rule.md` and
`FINDINGS_2026-12-10_stop_rules_ibs_btc.md`.

## Candidate under test (not live)

**Crypto wick catcher mix, original + deep max 2 (20 Dec 2026)** ([FINDINGS_2026-12-20_wick_catcher_mix.md](FINDINGS_2026-12-20_wick_catcher_mix.md)): original rule on ETH and SOL
(post-only buy 2% below the previous 1-minute close, market sell 60 minutes after the fill) plus the deep rule on 16 other
coins (buy 4% below, sell at the price before the drop, else market after 120 minutes; at most 2 deep trades open);
$1,000 a trade, no stop. Backtest on Phemex prices 2023–Nov 2026: +$5,340 on $4,000, worst drop with open trades −31%.
Running as a paper bot on the Pi (`~/wick_paper_bot`, service `wick-paper`) with TradingView watch-only alerts. Needs
resting orders: by hand, one minute late, the edge is mostly gone. Replaces the 1.5% BTC version below for new work.
**Before real money (22 Dec):** stop buying a coin for 7 days after a trade on it closes 10% or more down, and never add newly listed coins.
The rule halved losses on 84 collapsing coins but did not remove them ([FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md), section 1). The paper tests stay unchanged.

**BTC wick catcher** (`execution/wick_catcher.py`): every minute, a post-only buy 1.5% below the previous
1-minute close; sell at market 15 minutes after a fill; no stop. Positive in 2020–22, 2023–24, 2025–26 and on
Phemex's own data, but lumpy, getting rarer, and single trades have lost 12–17% on crash days. Only as a small
forward test (e.g. $1–2k per trade); stop after ~30 fills averaging under +10 bp. Details in
[execution/FINDINGS_2026-11-30_deep_search.md](execution/FINDINGS_2026-11-30_deep_search.md).

**BTC BB-B 4h breakout** (`research_2026-12_orderflow_bb4h/`, [FINDINGS_2026-12-04_bb4h.md](FINDINGS_2026-12-04_bb4h.md)):
4h Bollinger(30, 2.5); first close outside the band, only with the 4h EMA200 trend; post-only limit 0.1% better for
15 min, then market; stop 1.5 × ATR14(4h) trailed to the middle band; 100-bar time exit; ~35 trades/yr. Backtest
(Binance perp, Dec 2022 – Oct 2026, $100 risk/trade): $3,010/yr, worst drawdown −$1,113.
**Not independent of SFP+VOL (corrected 22 Dec 2026):** the +0.07 correlation quoted before compares P&L by exact exit day,
which hides the overlap. Against the TradingView trades it is 0.08 by day but **0.55 by week and 0.62 by month**; against the
VOL leg alone 0.75 by month (SFP leg 0.14). Treat BB-B as more of the same BTC trend bet: give SFP, VOL and BB-B one shared
risk limit ([FINDINGS_2026-12-22_gap_review.md](FINDINGS_2026-12-22_gap_review.md)). Since Dec 2022 it adds almost nothing
per unit of drawdown. If you add it, use about 0.25% risk on each of SFP, VOL and BB-B ([FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md), section 3), in a separate
sub-account or hedge mode; review after 6 months or 20+ trades.
**Pine script (9 Dec 2026): `btc_bbb_vol.pine`** (BB-B + VOL on one account, 0.75% longs / 0.375% shorts). Its Python
twin gives $1,000 → $3,233 on Phemex Dec 2022 – Nov 2026 and $3,886 on Binance Sep 2020 – Oct 2026. Not yet run in
TradingView. Half-size shorts need $2,000+ (below that some VOL shorts fall under 0.001 BTC). Forward-test rules and
pass mark: [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md), section 4.

**Month-end rebalancing, optional paper test (10 Dec 2026, low priority)** ([FINDINGS_2026-12-10_scalping.md](FINDINGS_2026-12-10_scalping.md)):
on each of the 6th-, 5th- and 4th-from-last trading days at ~15:50 New York, R = SPY month-to-date return minus TLT's.
If |R| ≥ 2%, add one third of an IBS-sized position in the **US 500 CFD**: short if R > 0, long if R < 0. Close everything
at ~15:50 on the last trading day. Don't open or keep a month-end short while IBS is long; never skip an IBS buy for it.
Backtest: +3.7%/yr on SPY 2002–26 (CFD costs, DD −11%); with IBS £301 vs £221/yr per £2k (last 10 years). Weak 2023–26.
The 9 Dec study ([FINDINGS_2026-12-09_new_ideas.md](FINDINGS_2026-12-09_new_ideas.md)) closed it as "IBS already captures
most of it"; paper only, if at all.

**NQ intraday volatility breakout** (`nq_vol_breakout.pine`, TradingView "NQ Volatility Breakout";
[FINDINGS_2026-12-09_prop.md](FINDINGS_2026-12-09_prop.md)):
- **Rules:** at 09:30 New York, a buy stop at open + 0.3 × yesterday's session range and a sell stop at open − 0.3 × it.
  The first fill is the day's only trade. Stop 0.15 × the 14-session average range; target 1 × that average
  (none for MFFU Builder); flat at 15:55.
- **Narrow-day filter (own money):** trade only if yesterday's range was below its 20-session average. That gives
  about 11 trades a month instead of 19.
- **Backtest, 3 MNQ own money, 2018–Nov 2026:** $58.1k with the filter vs $64.0k without. The worst fall was
  −$6.4k vs −$9.6k, and the longest flat spell 359 days vs 634. It held on unseen 2023–26 data.
- **Prop:** turn the filter off and run it at a different firm from ORB E (it trades the opposite way on half the
  days). Lucid Flex 50K ≈ $23k and MFFU Builder ≈ $14k over 2018–26 at 3 MNQ, with dry spells of up to ~2 years.
- **Status:** paper-track first. Checked in TradingView (v3, last entry 10:30): Jan 2024 – Nov 2026, 562 trades +$11,732
  vs Python 556 trades +$11,758. It loses in 2013–17, so the edge is a post-2018 regime
  ([FINDINGS_2026-12-09_event_fade_vol_breakout.md](FINDINGS_2026-12-09_event_fade_vol_breakout.md)). No alerts on it.

## All three together

Backtest, Jun 2013 – Nov 2026 (ORB and IBS at 1 MNQ, SFP+VOL on $10k from Dec 2022): **+$97.0k, max drawdown
$7.5k.** Since Dec 2022 with all three running: +$67.9k, max drawdown $5.7k. ORB and IBS trade different
accounts, so their orders never clash; ORB vs IBS daily correlation is low (+0.09 with the TradingView IBS rule).

## Retired (24 Nov 2026)

| Strategy | Why | What was done |
|---|---|---|
| IBS long (TradingView, NQ) | Weaker than the app's IBS rule ($1,768/yr vs $2,487/yr, twice the drawdown) | Kept as a script with alerts (`ibs_long_strategy.pine`); no alert set |
| NQ ORB combo (prop) | ≈ $4.70/trade at 1 MNQ, about its own costs; lost money in 2026 | Removed from the layout (`tv_fixed/nq_orb_combo_prop_fixed.pine` kept) |
| ORB15 signals (TP/SL) | Untested third ORB | Its TradingView alert is turned off |
| BB Breakout (No Trail / TP-SL-Trail) on Bybit BTC | Profit factor 1.06–1.07 after costs; drawdowns as big as the total gain | Both alerts deleted; scripts deleted from TradingView (fixed copies in `tv_fixed/`) |
| BTC 4H Donchian v7, H4 | Draft scripts on the NQ layout; can't size on MNQ | Removed from the layout (fixed copies in `tv_fixed/`) |
