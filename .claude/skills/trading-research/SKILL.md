---
name: trading-research
description: Full context, rules and working method for the user's own trading research and live strategies. That covers the NQ/MNQ opening range breakout (preset E, Lucid prop mode), the IBS mean-reversion rule on the US Tech 100 CFD (Trading 212, IBS Assistant Android app), the BTC 4h SFP+VOL bot on Phemex, prop-firm accounts (Lucid Flex, MyFundedFutures), their TradingView Pine scripts and alerts, and the jimkaps/trading-analysis repo. Use this skill whenever the user asks about any of their strategies, bots, backtests, live trade results, position sizing, prop-firm payouts or drawdown, Phemex fees or execution, TradingView scripts, historical market data, or wants a new strategy tested or "something better" found, on NQ, ES, BTC, gold, QQQ, other crypto or prediction markets. Use it even if they don't name the skill, the repo or the strategy.
---

# Trading research

This skill holds everything learned across the user's trading sessions up to 9 Dec 2026. Read
this file first, then only the reference file the task needs. The human-readable summary is the
user's doc "Trading Research — Consolidated Analysis"
(https://claude.ai/artifact/SxrHCUjB211pgMSHM45xf2). The repos listed below hold the code and
findings files and are the source of truth.

## Working with this user

- They are a UK retail trader who thinks in £ for Trading 212 and in $ for futures and crypto.
  They are not a programmer, so use plain language and give steps one at a time.
- Lead with the verdict, then a small table of the key numbers, then honest caveats. They
  respond well to blunt findings like "this loses money because of the FX fee".
- Confirm before anything that places real orders, changes a live bot or spends money.
- Never ask for TradingView, exchange or prop-firm passwords. Instead, ask for exports (CSV,
  screenshots), or suggest Claude in Chrome or desktop computer use in their own browser.
- Account sizes and balances change, so ask for current figures rather than reusing old ones.

## Current lineup (9 Dec 2026)

| # | Strategy | Market / account | How it runs | Evidence |
|---|---|---|---|---|
| 1 | NQ ORB preset E | MNQ, own account / reference | TradingView alert "NQ ORB E" | Weak: +$58.5k on 1 MNQ in 2020–26, but failed on 2014–19 |
| 2 | IBS, phone-app rule | US Tech 100 CFD, Trading 212 | By hand, IBS Assistant Android app | Strongest: held 2001–26 and on SPY/IWM/DIA |
| 3 | BTC 4h SFP+VOL | BTCUSDT perp, Phemex | Automated bot (code not in any repo) at 0.001 BTC | Real, but it is a trend-following bet |
| 4 | NQ ORB E, Lucid prop mode | Lucid Flex 50K, 2 MNQ | TradingView alert "ORB E prop" | Profit depends on Lucid's pricing |

Candidates: the IBS + T3 trend sleeve in an ISA, a BTC wick catcher forward test, a QQQ
opening-range fake-breakout fade (paper only), and the BTC BB-B 4h breakout beside SFP+VOL
(`FINDINGS_2026-12-04_bb4h.md`; Pine script `btc_bbb_vol.pine`, not yet run in TradingView). Lucid
automation via TradersPost is built but not live (`LUCID_AUTOMATION.md`). The exact rules, sizes and alert setup for each
are in `references/strategies.md`.

**SFP correction:** do not drop the live SFP leg on the 3-4 Dec rebuild results; see `CORRECTION_2026-12-04_sfp.md`.
Checked inside the repo on 9 Dec (`FINDINGS_2026-12-09_gaps.md`): the live rules ratchet the stop to close − k × ATR at
each 4h close and need close vs EMA200. Any Python rebuild of SFP+VOL must use those rules (`research_2026-12-09_gaps/sfp_vol_live.py`),
not `execution/strategies.py`, which trails from the highest high. `execution/bot/sfp_vol_bot.py` uses the live rules since 9 Dec.

**Five more ideas rejected on 9 Dec** (crypto momentum, month-end rebalancing, opex week, CME gap, ETH/BTC ratio):
`FINDINGS_2026-12-09_new_ideas.md`. Only month-end rebalancing showed a real signal (S&P 500), and IBS already captures most of it. All closed.

**10 Dec** (`FINDINGS_2026-12-10_scalping.md`, `FINDINGS_2026-12-10_crypto_prop.md`): six more untested scalps over
2016–26 (round numbers, CPI/NFP/FOMC minutes, NQ night fade, CME gap, expiry pinning, NQ–ES spread) all lose; BTC
round numbers are a real but tiny effect (don't rest limits/stops right at $X,000). Month-end rebalancing re-tested
independently: same answer as 9 Dec; kept only as an optional paper test (rule U1-P: US 500 CFD, IBS size, thirds on
the 6th/5th/4th-from-last day, fade SPY − TLT month to date if |R| ≥ 2%, no U1 short while IBS long). BTC strategies
on crypto prop firms: rejected (drawdowns too deep for 3–6% limits). Only ORB E fits a funded account. P&L curves of
all passing strategies: `research_2026-12-10_scalping/pnl_curves.png`. ORB E stop rule (`FINDINGS_2026-12-10_orb_stop_rule.md`): stop when E's 1-MNQ paper ledger is below its peak by more than one normal yearly swing (≈ $9,300/MNQ), restart after half the drop is won back; ignore evaluation streaks. IBS and BTC (`FINDINGS_2026-12-10_stop_rules_ibs_btc.md`): stop only if 12 months are negative AND drawdown > one yearly swing (IBS ≈ £197 per £2,000, BTC ≈ 27 R); IBS is on watch as of 30 Nov 2026.

**22 Dec** (`FINDINGS_2026-12-22_gap_review.md`): gap review. BB-B is mostly the same bet as VOL (0.75 monthly), not
independent; the deep wick catcher lost $4,821 on LUNA; Lucid prop mode is roughly $4–8k/yr when
E works, not a flat $7,270; almost no live fills are logged. Both ORB scripts now exit at 12:55 New York on early-close
days, but only once the user has pasted them into TradingView and recreated the alerts.

**Gaps closed, 22 Dec** (`FINDINGS_2026-12-22_gaps_closed.md`): dead-coin rule for the wick catcher passed narrowly (7-day pause after a −10%
trade); the live BTC bot's two known trades fit the correct trailing rule; IBS Friday trades rejected (better only in 2023–26); T3's QQQ/TLT/GLD ranks
3rd and 12th of 120 fund sets; no shared-risk version for SFP+VOL+BB-B passed, so use about 0.25% each if BB-B is added.

**Exits tested on 9 Dec** (`FINDINGS_2026-12-09_exits.md`): swing stops, Parabolic SAR, volatility-regime exits,
partials, break-even, and stops/targets at prior-day/week levels, Fibonacci, swing points and equal-high/low pools
(127 variants on SFP, VOL, BB-B, IBS, ORB E), plus 1h swing stops with 0.5–2 ATR buffers (180 pairs). None beats the current exits; targets hurt the trend strategies. Closed.
Also 9 Dec: the SFP 5 bp pull-back entry filter, re-tested on the live rules with 1-minute data, is rejected (it
skips winners; `FINDINGS_2026-12-09_gaps.md` section 7), and `execution/bot/sfp_vol_bot.py` now uses the live rules.

**Open items and where every earlier gap stands:** `FINDINGS_2026-12-09_gaps.md` and `references/data-and-repos.md`.

## Before proposing or testing anything new

About 97,000 strategy versions have already been tested (`references/results.md`; the repo README's
"Already tested" table is the one-page version with links). Read that file
before suggesting an idea, so you don't re-run a search that already failed. When the user
asks for "something better" or "faster money", give the honest answer the evidence supports.
No short-term signal beat chance after costs. The levers that remain are better execution,
logging fills, sizing up the two robust edges (IBS and BTC trend) in steps, and the T3 trend
sleeve. If they still want a new idea tested, test it to the standards below and report it
plainly, including when it fails.

## Backtest standards

These rules come from real mistakes caught in earlier sessions. Follow them on every test; the
full checklist and the cost model for each market are in `references/backtest-standards.md`.

1. **Only use information that exists at decision time.** The IBS backtest that bought at the
   16:00 close using the 16:00 bar overstated profit by 25%, because the app decides at 15:50.
2. **Include realistic costs for the market**, including financing and FX where they apply.
3. **Choose settings on one period and check them on another.** Where possible, also check a
   third, untouched period. Preset E looked great on 2020–26 and failed on 2014–19.
4. **Compare against luck.** Use random entries with the same filters and exits, or scrambled
   outcomes for large searches. ICT setups and the SFP/VOL triggers only matched random entries.
5. **When stop and target fall in the same bar, count the stop first.** Count trades from
   entry to exit, not nights held.
6. **Report:** profit per trade, year by year, worst drawdown, t-stat, years positive, and
   how nearby settings did. Say how many variants were tried.

## Checking live results against the backtest

Ask for the real fills: Phemex order history or closed positions, the bot's
`trades_journal.jsonl`, Lucid trade history, or Trading 212 history. Rebuild the expected
trades from the written rules for the same dates and match them one by one:

- entry candle and price;
- exit reason (stop, trail, time exit) and exit price;
- fees and funding.

A trade that doesn't match points to a bug, a missed signal or a rule difference, so name it.
An example is the Nov 2026 check, where both bot trades matched and a 9 Nov VOL short was
not taken.

**Monthly check:** when the user says "run the monthly check" or sends broker exports, convert the exports to
`monthly_check/my_trades.csv` (columns in `my_trades_example.csv`, UK times; ask which strategy a trade belongs to if unclear), run
`python3 monthly_check/check.py`, report verdict first, then commit only `monthly_check/ledger/`. The repo is public: never commit their
trades or the reports. See `monthly_check/README.md`.

## Where things live, and saving work

| What | Where |
|---|---|
| Research code, findings, TradingView scripts | `jimkaps/trading-analysis` (main) |
| Execution research, maker-entry bot, action plan | `jimkaps/trading-analysis` main: `execution/`, `ACTION_PLAN_2026-12-01.md` |
| IBS app, desktop assistant, IBS / trend / pattern research | `jimkaps/android_kernel_samsung_crespo`, branch `ccr-8e1b69d6-fr2870` (`HANDOFF_FOR_AI_AGENT.md` is the IBS brief) |
| IBS bot (Trading 212 API / manual CFD / paper) and 15:50 decision-time backtester | `jimkaps/trading-analysis` main: `ibs-trader/` (FINDINGS_2026-12-01_ibs_methods.md) |

- If `trading-analysis` isn't attached to the session, attach it (push access is needed to
  commit). It is public, so a read-only clone works for reading.
- Save each piece of work as `FINDINGS_YYYY-MM-DD_<topic>.md` plus its scripts in
  `trading-analysis`. Update `README.md` ("Start here" and the headline results) and
  `STRATEGIES.md` whenever the lineup changes.
- Never leave results only in the session scratchpad. Three sessions' findings were lost when
  they were archived.
- Market data is git-ignored, so re-download it with the fetch scripts
  (`references/data-and-repos.md`).

## Reference files

| File | Read it when |
|---|---|
| `references/strategies.md` | Explaining, sizing, alerting or checking any live strategy or candidate |
| `references/results.md` | Before proposing or testing an idea; when asked what has been tried |
| `references/backtest-standards.md` | Writing or reviewing any backtest; cost assumptions per market |
| `references/prop-firms.md` | Lucid or MFF rules, payouts, drawdown, evaluations, prop simulations |
| `references/execution.md` | Phemex fees, maker entries, the bot's order and stop handling |
| `references/data-and-repos.md` | Finding or re-downloading data; repos and branches; the open-items list |
| `scripts/lucidflex_sim.py` | Simulating a Lucid Flex 50K evaluation and funded account from daily P&L |
