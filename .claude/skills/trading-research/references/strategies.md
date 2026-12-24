# Strategies: exact rules, sizes and alerts (as of 1 Dec 2026)

> **Correction (4 Dec 2026): do not drop the SFP leg on these results.** The weak SFP figures come from a Python rebuild, not the live rules. See [the correction](../../../../CORRECTION_2026-12-04_sfp.md).

Source files: `STRATEGIES.md` and `ACTION_PLAN_2026-12-01.md` in `jimkaps/trading-analysis`,
and `HANDOFF_FOR_AI_AGENT.md` in `jimkaps/android_kernel_samsung_crespo`. Check those first in
case the user has changed something since this was written.

## Contents
1. NQ ORB preset E
2. IBS, phone-app rule
3. BTC 4h SFP+VOL
4. NQ ORB E, Lucid prop mode
5. Candidates (T3 trend sleeve, wick catcher, QQQ fade; SFP pull-back filter rejected)
6. Sizing the robust edges
7. All strategies together

## 1. NQ ORB preset E

- **Rules:**
  - The range is 07:30–08:30 London time.
  - Place a buy-stop at the range high and a sell-stop at the low, and take the first fill only.
  - The stop is 1 × the 14-day average daily range (ADR), with no take-profit.
  - Be flat at 15:55 New York time, or 12:55 on CME early-close days (US holidays, day after Thanksgiving, Christmas
    Eve, around 4 July). Both ORB scripts do this since 22 Dec 2026 (`test_early_close.py`). Not yet compiled in
    TradingView: ask whether the user has pasted the new version and recreated the alerts. The old one never exits on those days.
- **TradingView:**
  - Script `nq_orb_strategy.pine` (version 5, presets A, B, C, D, E (default), NY and Custom),
    on an MNQ1! 5-minute chart, "Unnamed" layout.
  - Slippage is 2 ticks per side.
  - Alert "NQ ORB E": condition "Order fills and alert() function calls", message
    `{{strategy.order.alert_message}}`, no expiry. Recreate it whenever the script is saved
    again or its inputs change, because alerts keep the inputs they were created with.
- **Backtest, 1 MNQ:**
  - 2020 – Nov 2026: +$58.5k, worst drawdown −$7.2k, 7 of 7 years positive. About a third
    of it came in 2026.
  - 2013–19: −$3.1k. On untouched 2014–19 data the edge was indistinguishable from zero
    (t = 0.8 vs 2.9 in 2020–25), and 0 of 36 nearby settings made money.
- **Stop size:** typically 291 points, 484 in 2026, and up to 1,000 (≈ $1.9k per MNQ). Check
  it against the drawdown room before each trade on a prop account.
- **Run it on an own account only.** On Lucid, run strategy 4 instead.

## 2. IBS, phone-app rule

- **IBS** = (close − low) / (high − low) of the US regular session (09:30–16:00 New York),
  computed on QQQ.
- **Buy** about 10 minutes before the US close if any of these is true:
  - IBS today < 0.30 **and** IBS yesterday < 0.30;
  - IBS today < 0.10;
  - RSI(2) < 10, using Wilder smoothing (alpha 0.5) on QQQ daily closes, with today's live
    price as the last close.
- **Never buy on a Friday, and sell any held position on Friday** (no weekend holds).
- **Exit** at the next day's close, unless the signal fires again that day (then keep holding).
- **No stop and no target.** Every SL/TP tested was worse; a 4% stop was the least bad.
- **Trade it by hand** on the Trading 212 US Tech 100 CFD. 1 unit = $1 per point.
- **Size:** units = exposure_gbp × GBPUSD / index level, rounded to 0.01.
  - Run a 30-day trial at £500 a trade.
  - Move to £2,000 if real costs are ≤ 0.05% a trade and there have been at least 3
    complete trades.
- **Frequency:** about 26 complete trades a year, 65% winners, in the market about 10% of days.
- **Evidence:**
  - Original backtest: +$2,487/yr per MNQ-equivalent, 2013–26.
  - Re-run on 1 Dec 2026 with the app's real 15:50 decision time: 0.32% a trade instead of
    0.39%, t = 3.4. It had 3 losing years (2016, 2018, 2026) and lost about $1k in 2026,
    mostly on the 17–20 Nov trade.
  - At £2,000 a trade that is about £135/yr after costs and financing.
  - Second 15:50 check, 1 Dec 2026 (ibs-trader, Nasdaq-100 1-minute, 2013–26): 0.35% a trade, t = 3.9,
    £182/yr at £2,000, worst drop −£180, one losing year (2026, −£50); 16:00 gives £195/yr. The first
    re-run's script isn't in any repo, so the two can't be reconciled. Best of 7 IBS methods
    (`FINDINGS_2026-12-01_ibs_methods.md`).
- **Not for prop accounts:** it holds overnight, and those accounts must be flat each day.
- **Open items:**
  - The app's signing key is committed publicly; move it to a GitHub secret.
  - Confirm whether Trading 212's £ order box means position value or margin. If you type
    £500, about 0.02 units means value; about 0.47 units means margin.

## 3. BTC 4h SFP + VOL (Phemex bot)

- **Two signals, each with half the risk:**
  - SFP: a wick through the 20-bar low (or high) that closes back inside, in the direction
    of the EMA 50/200 trend.
  - VOL: volume > 2 × its 50-bar average and body > 0.8 × ATR, with the trend.
- **Exits:** ATR trailing stops (2 × and 2.5 ×) and a 60-bar time exit.
- **Exact live details (9 Dec, matched to 262 of 298 TradingView trades, `FINDINGS_2026-12-09_gaps.md`):** trend =
  EMA50 vs EMA200 **and** close vs EMA200; ATR = `ta.atr` (Wilder); the stop starts k × ATR from entry and is ratcheted
  at each 4h close to close − k × ATR. A highest-high trail (the 4 Dec rebuild, and `execution/bot/sfp_vol_bot.py`
  before its 9 Dec fix) takes SFP from +0.38R to ~0R a trade.
- **SFP leg alone:** 161 TradingView trades, +$3,665, every year 2023–26 positive. Live-rules rebuild +0.28R on
  Binance spot 2017–19, +0.30R on perp 2020–22, +0.38R on 2022–26; all 9 nearby settings positive; random entries
  in the same trend state with the same stop about as good. Keep it, as a trend-following leg.
- **Risk:** 1% per trade, maximum 3× leverage, smaller in volatile markets. It skips a new
  signal on the same half while a position is open.
- **TradingView backtest** (PHEMEX:BTCUSDT.P 4h, $10k, Dec 2022 – Nov 2026): 298 trades,
  +$7,970, profit factor 1.87, 37% winners, worst drawdown $822. By year: 2023 +$2,395,
  2024 +$1,766, 2025 +$809, 2026 +$2,893.
- **Untouched test** (rebuilt from the rules, Sep 2017 – Nov 2022): profitable every year,
  +0.29R a trade, 5.8% worst drawdown at 1% risk. All 729 nearby settings were profitable,
  and it survives fees up to 0.15% a side.
- **The catch:** random entries with the same trend filter and trailing stop made +0.24R.
  So the profit is trend-following, the same bet as the BTC 60-min Bollinger breakout.
  It went 541 days without a new equity high, and the best 5% of trades make all the
  profit. Don't skip trades or override it.
- **Live (since about 7–10 Nov 2026, 0.001 BTC):**
  - Trade 1: VOL short, 10 Nov 16:00 @ 73,288 → 20 Nov 20:00 @ 58,525 (time exit), +$14.80.
  - Trade 2: SFP short, 27 Nov 08:00 @ 61,647 → 29 Nov 18:28 @ 60,830 (trailing stop), +$0.76.
  - Both matched the rules. A VOL short at 00:00 on 9 Nov was not taken; check whether the
    bot was running then.
  - Leverage is about 5×; it should be 3× or lower.
- **Planned change:** maker-first entries (see `execution.md`).

## 4. NQ ORB E, Lucid prop mode (`nq_orb_prop.pine`, alert "ORB E prop")

- **Trades:** the same entries, stops and exits as E.
- **Evaluation:** 2 MNQ, with a $1,200 daily take-profit. This keeps every day under 40% of
  the $3,000 target (Lucid's consistency rule).
- **Funded:** 2 MNQ, no cap.
- **Daily process:**
  1. At 08:30 London the "range set" alert gives the levels.
  2. Place a buy-stop and a sell-stop, 2 MNQ each, one-cancels-other. Each has its
     stop-loss, and in the evaluation the cap take-profit.
  3. When one side fills, cancel the other. Don't move the stop or target.
  4. Be flat by 15:55 New York, 12:55 on early-close days (Lucid flattens at 16:45).
- **Automated option (built 1 Dec 2026, not live yet):** `LUCID_AUTOMATION.md`. Input "Send orders
  to TradersPost" turns the alert messages into TradersPost webhook orders: market entry when
  TradingView fills the breakout, with the stop-loss (and evaluation take-profit) attached at the
  broker, and exit plus cancel at 15:55 New York (12:55 on early-close days). Messages that start with INFO aren't orders.
  Tradovate's API is closed to prop accounts, which is why a relay service is needed. Lucid
  allows automation (third-party summaries; Lucid's own page couldn't be read). It pauses itself
  8 days before contract expiry (switch the chart to the next contract, e.g. MNQH2027, and
  recreate the alert), when it can't identify the contract, or when chart data is delayed.
  Before going live: about 2 weeks on TradersPost's paper broker. Drop it if fills average more
  than about 2 points worse than the signal price over 20 entries.
- **Click bot (built 22 Dec 2026, not live, never run on the real Tradovate or on Windows):** `orb_bot/`. The user doesn't want TradersPost. TradingView
  alert → bot on their Raspberry Pi (private screen, `pi_setup.sh`; not yet run on a real Pi) → mouse and keyboard in Tradovate. It checks the screen before and after each click, exits by itself if the alert
  doesn't come, and starts in practice mode. Next: calibration and practice runs; Lucid's written OK.
- **Switching phases:** after passing, set the input to Funded and **recreate the alert**.
  After a bust, buy a new evaluation (≈ $88 with the coupon), set the input back to
  Evaluation, and recreate the alert.
- **When to stop (10 Dec 2026):** Stop when ORB E's 1-MNQ paper ledger is further below its peak than one normal yearly swing (stdev of daily P&L over 250 days × √250; ≈ $9,300 per MNQ in Dec 2026); restart when the ledger wins back half the drop. Checked monthly; covers own account and Lucid (stop buying evaluations too). The old "5–6 evaluations without a payout" rule is dropped: a 16-evaluation streak is normal with a real edge (`FINDINGS_2026-12-10_orb_stop_rule.md`).
- **Backtest, Lucid Flex 50K, net per year after all fees** (start dates every 2 months):
  - 2020–26: $7,270 for a typical start, $6,075 for the worst start. Plain E made $3,949.
  - 2014–19: +$2,728 (plain E: −$249), but with prices scaled ×4.5 to today's dollar risk. At actual prices one
    continuous account lost $338 in total over 2013–19.
  - **Quote a range, not $7,270 (22 Dec 2026):** other runs of the same plan gave $4,292/yr (2018–22), $7,959/yr (2023–26)
    and about $5,800/yr for one continuous account in 2020–26. Plan on roughly $4–8k in years when E works.
  - About +$2.2k/yr survives even with random trade direction. That comes from Lucid's $88
    resets and 90% payouts, not E, and lasts only while Lucid keeps those rules.
- **Run both Lucid accounts on the same strategy.** The user's own London ORB is opposite
  to E on 13% of days, which prop firms usually ban as cross-account hedging.

## 5. Candidates (not live)

- **T3 diversified trend sleeve beside IBS:**
  - The rule: a third each in QQQ, TLT and GLD, each held only while its own 12-month
    return is positive. Check at each month end and trade at the next close, about 3 trades
    a year.
  - Hold it as UCITS ETFs (EQQQ, IDTL, SGLN) in an ISA. CFD financing removes most of the gain.
  - IBS + T3 made £350/yr vs £204 for IBS alone (2015–26), with a worst drawdown of −£319
    vs −£235. It is the only idea that improved both test periods.
  - It is in the Android app (Trend card, month-end check, 08:30 UK reminder). Suggest
    paper-tracking first or starting at half size.
- **BTC wick catcher:**
  - The rule: every minute, keep a post-only buy 1.5% below the previous 1-minute close.
    Sell at market 15 minutes after a fill. No stop, one position at a time.
  - Net +16 bp a trade on untouched 2020–22, +61 in 2023–24, +23 in 2025–26 and +33 on Phemex.
  - **The later multi-coin deep rule (4% drop) loses badly on a collapsing coin (22 Dec 2026):** −$4,821 on LUNA in May 2022 at $1,000 a
    trade, about the chosen mix's whole 2023–26 profit. 28 of 29 random other coins were positive, but at a weaker +113 bp. Rule
    tested the same day: no buys on a coin for 7 days after a trade closes at −10% or worse. It halved losses on 84 other collapsing coins (−$20.2k →
    −$9.4k, a narrow pass) and kept 99% of normal profit. Use it before real money; the frozen paper tests stay unchanged (`FINDINGS_2026-12-22_gaps_closed.md`).
  - Lumpy: fills fell from 162 (2020) to 3 (2026 to Oct), and the worst trades lost 12–17%.
  - Size it at $1–2k a trade. Stop after about 30 fills averaging under +10 bp.
- **QQQ opening-30-min fake-breakout fade:** +0.046% a trade net on only 53 trades (60 days
  of 5-min data). The 2-year hourly version lost. Paper only.
- **BTC BB-B 4h breakout (4 Dec 2026, `FINDINGS_2026-12-04_bb4h.md`):**
  - The rule: 4h Bollinger(30, 2.5); first close outside the band, only with the 4h EMA200 trend; post-only limit
    0.1% better for 15 min, then market; stop 1.5 × ATR14(4h) trailed to the middle band; 100-bar time exit.
  - About 35 trades a year. Perp, Dec 2022 – Oct 2026, $100 risk: $3,010/yr, DD −$1,113.
  - **Not independent of SFP+VOL (22 Dec 2026):** closed-P&L correlation 0.08 by day, 0.55 by week, 0.62 by month; 0.75 by
    month with VOL alone. The old +0.07 compared exact exit days. Give SFP, VOL and BB-B one shared risk limit.
  - $1,000 with SFP+VOL, compounding: $4,893 (50%/yr, DD 13.9%) at full size each; $2,309 (DD 7.2%) at $500/$500.
  - Weak spots: 2023 ≈ half the profit, 2025 flat/negative, one trade +31% of the account.
  - **Pine script (9 Dec): `btc_bbb_vol.pine`**, BB-B + VOL (live VOL rules) on one account, 0.75% longs / 0.375% shorts,
    market entries, quantity rounded to 0.001 BTC. Python twin `research_2026-12-09_gaps/bbb_vol_4h.py`: $1,000 →
    $3,233 Phemex Dec 2022 – Nov 2026, $3,886 Binance Sep 2020 – Oct 2026 (24.6%/yr, DD 7.2% closed trades).
    Not compiled in TradingView yet: prompt `research_2026-12-09_gaps/LOCAL_CLAUDE_TV_CHECK_PROMPT.md`.
  - Half-size shorts need $2,000+: at $1,000, 20% of VOL shorts (38% in 2025–26) are under 0.001 BTC.
  - Forward test (pass mark written 9 Dec): 2 months or 12 trades at 0.25% / 0.125% risk; pass = every signal
    becomes an order, entries within 0.1% of the signal close, stops placed within a minute and moved only at 4h
    closes. An execution test, not a profit test.
  - Suggested (22 Dec 2026): about 0.25% risk on each of SFP, VOL and BB-B, separate sub-account or hedge mode; since Dec 2022 BB-B adds almost
    nothing per unit of drawdown. Review after 6 months or 20+ trades.
- **SFP 5 bp pull-back filter: rejected on 9 Dec.** On the live SFP rules with 1-minute data it loses 0.3–2.5R a
  year in all three periods, because the trades it skips were winners (`FINDINGS_2026-12-09_gaps.md`, section 7).
  The +0.2% a trade came from the old rebuild only.

## 6. Sizing the robust edges (backtest 2018–26, IBS and BTC trend in one account)

| IBS position (× account) | BTC risk per trade | Return/yr | Worst drawdown | Worst day | $10k → |
|---|---|---|---|---|---|
| 0 | 1% (today) | 11.5% | 8.5% | −1.0% | $26,440 |
| 0.5 | 1% | 15.6% | 8.3% | −4.8% | $36,360 |
| 1 | 1% | 19.5% | 11.3% | −9.4% | $48,810 |
| 1 | 1.5% | 25.7% | 12.2% | −9.5% | $76,833 |
| 1 | 2% | 32.0% | 16.1% | −9.6% | $118,604 |
| 2 | 2% | 39.8% | 21.9% | −18.7% | $198,403 |
| 3 | 3% | 60.4% | 31.7% | −28.1% | $676,138 |

- The monthly correlation between IBS and BTC trend is −0.09.
- IBS 1× with BTC at 1.5% is the sensible step. At 2–3× IBS, one crash-day gap (like March
  2020) costs 19–28% of the account.
- Plan on about half these numbers, because both edges have weakened since 2024.
- Before giving exact sizes, ask for each account's size and the biggest drop the user
  would accept.

## 7. All strategies together

ORB E and IBS at 1 MNQ, and SFP+VOL on $10k:
- Jun 2013 – Nov 2026: +$97.0k, worst drawdown $7.5k.
- Since Dec 2022: +$67.9k, worst drawdown $5.7k.

IBS carried 2013–19 while ORB lost; ORB drives everything since 2020. The daily correlation
between ORB and IBS is low (+0.09), and they trade different accounts, so their orders never
net off.

## Monthly stop check (10 Dec 2026)

- ORB E: stop when its 1-MNQ paper ledger is below its peak by more than one normal yearly swing (≈ $9,300/MNQ); restart after half the drop is won back.
- IBS and BTC SFP+VOL (10 Dec 2026, `FINDINGS_2026-12-10_stop_rules_ibs_btc.md`): stop only when the last 12 months are negative AND the paper ledger is below its peak by more than one normal yearly swing (IBS ≈ £197 per £2,000 trade size; BTC ≈ 27 R); restart when the ledger's 12 months turn positive. Status 30 Nov 2026: BTC on (new high); IBS on but on watch (12 months −£17, £131 below peak).
- Yearly swing = stdev of daily P&L over the last year × √(days in a year); recheck each January.
