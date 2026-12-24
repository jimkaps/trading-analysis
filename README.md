# Trading research (jimkaps/trading-analysis)

Backtests and live-strategy notes: NQ/MNQ, ES, gold, BTC, QQQ/Nasdaq-100 CFD. Data: Dukascopy 1-minute (2013–26),
Binance and Phemex (BTC), Yahoo (daily). Updated 20 Dec 2026.

**Before testing anything new, check [Already tested](#already-tested-verdicts) below.** About 97,400 strategy versions
have been tested; the full list with numbers is
[`.claude/skills/trading-research/references/results.md`](.claude/skills/trading-research/references/results.md).
If an idea is there marked "don't re-test", don't, even with different settings or a different name.

## Strategies in use

| # | Strategy | Market / account | How it runs | Evidence |
|---|---|---|---|---|
| 1 | NQ ORB, preset E | MNQ, own account / reference | TradingView alert "NQ ORB E" | Weak: +$58.5k on 1 MNQ 2020–26, but −$2.1k on untouched 2014–19 |
| 2 | IBS, phone-app rule | US Tech 100 CFD, Trading 212 | By hand, IBS Assistant Android app | Strongest: £182/yr at £2k a trade, t 3.9, 13 of 14 years positive; held 2001–26 and on SPY/IWM/DIA |
| 3 | BTC 4h SFP + VOL | BTCUSDT perp, Phemex | Automated bot; TradingView alert as a cross-check | Real but trend-following: $10k → +$7,970 Dec 2022 – Nov 2026. Keep both legs |
| 4 | NQ ORB E, Lucid prop mode | Lucid Flex 50K, 2 MNQ | TradingView alert "ORB E prop" (automation built, not live) | Profit depends on Lucid's pricing |

Rules, sizes, alerts and the retired list: [STRATEGIES.md](STRATEGIES.md).

**Candidates (not live):** BB-B 4h breakout next to SFP+VOL (`btc_bbb_vol.pine`, forward test first); IBS + T3 trend
sleeve (paper or half size); **crypto wick catcher mix** (original 2% on ETH + SOL + deep 4% on 16 coins, max 2
open): paper bot on the Pi and two frozen paper tests since 14–20 Dec, see [FINDINGS_2026-12-20_wick_catcher_mix.md](FINDINGS_2026-12-20_wick_catcher_mix.md); QQQ opening-range fade (paper); optional, low priority:
month-end rebalancing on the US 500 next to IBS (paper; the 9 Dec study closed it, the 10 Dec one keeps it as a paper
test, see [FINDINGS_2026-12-10_scalping.md](FINDINGS_2026-12-10_scalping.md)).

**P&L curves of everything that passed testing, with which ones fit a funded account (only ORB E):**
[`research_2026-12-10_scalping/pnl_curves.png`](research_2026-12-10_scalping/pnl_curves.png).

## Open items (the only unfinished work)

| Item | Who | Where |
|---|---|---|
| Run `btc_bbb_vol.pine` in TradingView and compare with the Python twin | You, with Claude in your browser | `research_2026-12-09_gaps/LOCAL_CLAUDE_TV_CHECK_PROMPT.md` |
| BB-B forward test (2 months / 12 trades at 0.25% risk; pass mark written) | Your decision | [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md), section 4 |
| Confirm the Phemex bot's trailing stop: both known trades fit the correct rule; compare the three December trades listed | You, or send the export | [FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md), section 2 |
| Ask Lucid support: does an open loss touching the floor close the account at once, and is TradersPost allowed? | You | [FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md), section 6 |
| Load the early-close ORB scripts into TradingView and recreate the alerts (before 24 Dec 2026) | You | [STRATEGIES.md](STRATEGIES.md) |
| Account and execution to-dos of 1 Dec: maker-first entries and ≤ 3× leverage on the Phemex bot, Lucid cushion before payout, IBS app signing key, Trading 212 £ order box, log every fill, sizes for IBS and BTC, T3 sleeve yes/no | You | [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md) |
| Wick catcher mix and NQ event fade: paper tests running (weekly Saturday update; Pi bot `--status` after crashes); first formal look at ~50 bot trades | Claude (scheduled) / you | [FINDINGS_2026-12-20_wick_catcher_mix.md](FINDINGS_2026-12-20_wick_catcher_mix.md) |
| Optional: QQQ fade paper test | Optional | [STRATEGIES.md](STRATEGIES.md) |
| When you have fills (Phemex, Lucid, Trading 212): Claude matches them trade by trade to the backtests | Send exports | Skill `SKILL.md`, "Checking live results" |
| If Lucid automation is switched on: trade MNQH2027 from 10 Dec 2026 (contract roll) | You | [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md) |

## Already tested: verdicts

| Area | What was tried | Verdict | Details |
|---|---|---|---|
| **NQ opening range breakout** | Presets A–E, NY ORB, your London ORB (411 SL / 205 TP), 432 blends, 300+ add-ons (filters, trails, partials, news days), slippage, Monte Carlo; ES, gold, BTC (1,746 BTC versions) | E is the best found but failed 2014–19; nothing beats E; BTC ORB loses at every hour. **Don't add filters to E**. Stop rule (10 Dec): stop when the 1-MNQ paper ledger is below its peak by more than one normal yearly swing (≈ $9.3k) | [FINDINGS_2026-12-10_orb_stop_rule.md](FINDINGS_2026-12-10_orb_stop_rule.md), [FINDINGS_orb_prop.md](FINDINGS_orb_prop.md), [FINDINGS_2026-11-30_user_orb.md](FINDINGS_2026-11-30_user_orb.md), [FINDINGS_2026-11-24.md](FINDINGS_2026-11-24.md) |
| **Prop firms** | Lucid Flex / Pro, MyFundedFutures, sizes, caps, prop mode, lifecycle simulations | Lucid Flex 50K prop mode fits E best ($2.2k–7.3k/yr 2020–26); every plan loses if the edge is gone; MFFU worst | [FINDINGS_orb_prop.md](FINDINGS_orb_prop.md), [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md) |
| **Stop rules** | Four rules fixed in advance (12-month, 6-month, drawdown > yearly swing, both) on ORB E 2013–26, IBS 2013–26 (+1986–2013 optimistic), BTC SFP+VOL 2017–26, with 10-year simulations | Insurance, not profit. ORB E: drawdown rule; IBS and BTC: 12 months negative AND drawdown. Monthly check in STRATEGIES.md. IBS on watch (Nov 2026) | [FINDINGS_2026-12-10_orb_stop_rule.md](FINDINGS_2026-12-10_orb_stop_rule.md), [FINDINGS_2026-12-10_stop_rules_ibs_btc.md](FINDINGS_2026-12-10_stop_rules_ibs_btc.md) |
| **IBS** | App rule vs 6 textbook/published rules at the real 15:50 decision time; vol sizing, exits, Fridays, shorts, filters (RSI, 200-day, VIX, Bollinger); DAX, FTSE, Hang Seng, BTC; London ETFs; GBP Invest account; Lucid | **Keep the app rule; don't tune it.** Works on US indices only; GBP account loses to the FX fee | [FINDINGS_2026-12-01_ibs_methods.md](FINDINGS_2026-12-01_ibs_methods.md), [FINDINGS_2026-11_patterns_ibs.md](FINDINGS_2026-11_patterns_ibs.md), [ibs-trader/](ibs-trader/README.md) |
| **Idle CFD capital, IBS-free nights and days** | Other indices, T3 as CFDs, buy & hold, trend filters; 7 night fillers; 4 day trades | None beats IBS alone; **trade IBS bigger instead** (sizing table) | [FINDINGS_2026-12-06_cfd_idle_capital.md](FINDINGS_2026-12-06_cfd_idle_capital.md) |
| **Trend-following (ISA)** | T1 10-month, T2 dual momentum, T3 (QQQ/TLT/GLD when 12-month return > 0) | IBS + T3 improved both test periods: candidate | Kernel repo `research/FINDINGS_2026-11_trend.md`; skill results §3 |
| **Bollinger Bands** | Scalps and fades 1–15 min with fib/S-R/VWAP/EMA confluence; 5/15-min breakouts; BTC 60-min breakout (BB60); 11,520-setting breakout grid; smooth-curve re-optimisation | Scalps/fades no edge. BB60 real but decaying (0.1%/trade in 2025–26). **BB-B 4h + EMA200** best breakout: candidate. Re-optimising for smoothness is curve-fitting; shorts at half size helps | [FINDINGS_bollinger.md](FINDINGS_bollinger.md), [FINDINGS_2026-12-04_bb4h.md](FINDINGS_2026-12-04_bb4h.md) |
| **BTC SFP + VOL** | Python rebuilds, live-rules rebuild matched to the TradingView trades, 2017–22 out of sample, random-entry control, 31 alt coins | Keep both legs: SFP = 161 trades, +$3,665. Its edge is the trend filter and the 4h-close trailing stop, not the trigger. **Alt coins: don't add.** Never judge it with a highest-high trail (that rebuild says ~0R). **5 bp pull-back entry filter: rejected** on the live rules (skipped trades were winners) | [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md), [CORRECTION_2026-12-04_sfp.md](CORRECTION_2026-12-04_sfp.md), [FINDINGS_2026-12-03_altcoins.md](FINDINGS_2026-12-03_altcoins.md) |
| **BTC execution and microstructure** | Maker vs taker entries, deep limits, carry, hour of day, funding times, order-flow imbalance, bar-close flow, Phemex vs Binance, selling spikes, wick catcher | **Adopt maker-first entries** (+0.02–0.05%/trade). Only the wick catcher survived, and it's small. Stop searching for short-term BTC signals | [execution/](execution/README.md), [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md) |
| **Gap checks and the crypto wick catcher (8–20 Dec)** | 8 untested areas (paid data, index rebalancing, crypto events, falling markets / shorts, NQ limit entries, carry, stock factors, regimes); wick catcher on 20 coins, 864 settings, Phemex prices, 1-second fill checks, portfolio caps, mixes, flat periods | Wick catcher is the strongest new find: original 2% (ETH + SOL) +0.70%/trade; deep 4% on 17 coins +1.76%/trade but −51% open drawdown at max 5. **Chosen: original + deep max 2** (+$5,340 on $4,000 2023–Nov 2026, −31%; cap picked post hoc). Smaller drops: edge too thin. NQ event fade passed its locked check. Everything else closed | [FINDINGS_2026-12-20_wick_catcher_mix.md](FINDINGS_2026-12-20_wick_catcher_mix.md) |
| **Liquidity grabs, footprint, order flow** | ~3,500 variants on NQ and BTC: sweeps, confluence, delta/CVD, absorption, stacked imbalances, volume profile, open interest, book depth; order-flow entries | No edge; as an entry it's no better than a plain limit order | [FINDINGS_2026-12-03_liquidity_orderflow.md](FINDINGS_2026-12-03_liquidity_orderflow.md) |
| **Chart patterns and courses** | The Strat, Trader Kane, ICT (Silver Bullet etc.), fibs, Chart Champions, 70–80k combined strategies | None beat random entries. **Don't re-test** | [FINDINGS_2026-11_patterns_ibs.md](FINDINGS_2026-11_patterns_ibs.md) (+ kernel repo) |
| **Market Profile / 80% rule** | 6,048 day + 108 weekly versions on NQ, ES, gold with a luck control; TradingView Deep Backtest; trade-by-trade match | No edge; Python and TradingView agree trade by trade. **Closed** | [FINDINGS_2026-12-03_market_profile.md](FINDINGS_2026-12-03_market_profile.md), [FINDINGS_2026-12-03_80pct_rule_grid.md](FINDINGS_2026-12-03_80pct_rule_grid.md), [FINDINGS_2026-12-08_80pct_tradingview_check.md](FINDINGS_2026-12-08_80pct_tradingview_check.md) |
| **Cross-market signals** | 13 markets → QQQ next day; NQ ↔ BTC 15-min, overnight, weekend | None works | [FINDINGS_2026-12-06_cross_market.md](FINDINGS_2026-12-06_cross_market.md) |
| **Calendar and macro ideas** | FOMC drift, VIX term structure, pairs (QQQ/SPY, SPY/IWM, GLD/SLV), Halloween, gold by session, weekdays | None works | [FINDINGS_2026-12-06_new_ideas.md](FINDINGS_2026-12-06_new_ideas.md) |
| **Other asset classes** | Sector and stock momentum/reversal, FX trend/reversal, commodity ETF trend, selling volatility (SVXY) | Nothing beats holding the market or IBS | [FINDINGS_2026-12-06_remaining_ideas.md](FINDINGS_2026-12-06_remaining_ideas.md) |
| **Five more ideas (9 Dec), full grid searches** | Crypto momentum between coins (≈ 700 coins incl. delisted), month-end stock/bond rebalancing, options-expiry week, BTC CME gap fill, ETH/BTC and 14 coin/BTC ratio reversion and trend; ≈ 17,000 cells + luck runs | All rejected and closed. Month-end rebalancing is real on the S&P 500 only, and about half its profit falls on IBS days (£130–210/yr per £10k on IBS-free days), so it adds little. **Don't re-test** | [FINDINGS_2026-12-09_new_ideas.md](FINDINGS_2026-12-09_new_ideas.md) |
| **Adaptive parameters** | Walk-forward, regime switching, equity-curve and market gates, vol sizing, on 3 live and 6 dead strategies | No better than random picks; rescues nothing. Keep: blend nearby settings, BTC vol sizing, a family-level off-switch | [FINDINGS_2026-12-07_adaptive.md](FINDINGS_2026-12-07_adaptive.md), [FINDINGS_2026-12-07_adaptive_noedge.md](FINDINGS_2026-12-07_adaptive_noedge.md) |
| **Exit methods** | Swing-structure stops, Parabolic SAR, volatility-regime exits, partial profits, break-even (87 variants); stops and targets at prior-day/week levels, Fibonacci, swing points and equal-high/low liquidity pools with a shuffled-distance luck check (40 variants); 1h swing stops with 0.5–2 ATR buffers (36 per strategy); on SFP, VOL, BB-B, IBS and ORB E; earlier: fixed/ATR/% TPs and stops, MA/VWAP/chandelier trails, partials and break-even on ORB | **Keep every current exit.** None beats it in every period; partials, SAR and swing stops lose on all the trend strategies. Don't re-test; 12 Dec: 76 classic trailing stops (chandelier, ATR ratchet, %, profit-activated) on ORB E, London 211/205, SFP, VOL, BB-B, IBS, T3: none adopted; 380 trail versions on the losing scalps: none turned profitable | [FINDINGS_2026-12-09_exits.md](FINDINGS_2026-12-09_exits.md) | Trailing stops (12 Dec): keep every current exit; London ORB without its 205 target is a coin toss (t 1.05), [FINDINGS_2026-12-12_trailing_stops.md](FINDINGS_2026-12-12_trailing_stops.md), [losers](FINDINGS_2026-12-12_trailing_stops_on_losers.md) |
| **Polymarket 15-min BTC** | Pair ladder, contrarian, latency (live recorder) | Rejected: profits there come from speed or market-making | Skill results §8 (scripts lost) |
| **More scalps, 10 years (10 Dec)** | Round numbers (NQ, BTC), CPI/NFP/FOMC first minutes, NQ night-session fade, BTC CME-gap fill, expiry pinning, NQ–ES 1-min spread; ~340 variants, Dec 2016 – Nov 2026 | All lose after costs. BTC round-number effect is real but a few bp (use: no limits/stops right at $X,000). New idea **month-end rebalancing** (fade SPY−TLT month-to-date, last 4–6 days): +0.2–0.7%/trade, held 2002–16 / 2017–21 / 2022–26; paper only | [FINDINGS_2026-12-10_scalping.md](FINDINGS_2026-12-10_scalping.md) |
| **BTC strategies on crypto prop firms (10 Dec)** | SFP+VOL and BB-B + VOL on Breakout / HyroTrader / Crypto Fund Trader-style rules (unverified), 0.25–1.5% risk, challenge → funded → breach loop, Sep 2020 – Oct 2026 | Don't: 30/40 setups lose; median 12-month result negative in all 24; drawdowns (20–38 risk units) are too deep for 3–6% limits | [FINDINGS_2026-12-10_crypto_prop.md](FINDINGS_2026-12-10_crypto_prop.md) |

**What's left that could still add money:** better execution (maker entries, logging fills), sizing up the two
robust edges (IBS and BTC trend) in steps, and the T3 trend sleeve. No short-term signal has beaten chance after costs.

## Documents

| Document | What it is |
|---|---|
| [STRATEGIES.md](STRATEGIES.md) | The live strategies: exact rules, sizes, alerts; candidates; retired list |
| [FINDINGS_2026-12-24_worst_case_split_wick.md](FINDINGS_2026-12-24_worst_case_split_wick.md) | **Suggested five (24 Dec):** worst case, money split (half in the wick catcher), wick catcher gets fewer chances |
| [FINDINGS_2026-12-23_best_mix.md](FINDINGS_2026-12-23_best_mix.md) | **Best combination, correlations, "when A runs, B fails" (23 Dec):** 5-strategy mix; no usable pattern in 204 tests |
| [FINDINGS_2026-12-23_1k_each.md](FINDINGS_2026-12-23_1k_each.md) | **£1,000 in each profitable strategy, combined (23 Dec):** 2023–26 P&L, by strategy and year, Lucid kept apart |
| [FINDINGS_2026-12-22_gaps_closed.md](FINDINGS_2026-12-22_gaps_closed.md) | **Gaps closed (22 Dec):** dead-coin rule for the wick catcher, live bot trailing stop, BTC shared risk, T3 funds, IBS Fridays |
| [FINDINGS_2026-12-22_gap_review.md](FINDINGS_2026-12-22_gap_review.md) | **Gaps in the research (22 Dec):** wick catcher on collapsed coins, BB-B overlap with SFP+VOL, missing live evidence, Lucid figures |
| [HANDOFF_2026-12-09.md](HANDOFF_2026-12-09.md) | Where to pick up: state at the end of 9 Dec and what to do next |
| [FINDINGS_2026-12-09_new_ideas.md](FINDINGS_2026-12-09_new_ideas.md) | Latest: five untested ideas run as full grid searches; all rejected |
| [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md) | Every earlier open item checked (SFP leg, BB-B Pine, minimum order sizes, forward-test pass mark); reference bot switched to the live rules; SFP pull-back filter rejected |
| [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md) | What to change in execution and accounts, in order |
| [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md) | Automating the Lucid trades via TradingView alerts and TradersPost |
| [HANDOFF_2026-12-04.md](HANDOFF_2026-12-04.md), [CORRECTION_2026-12-04_sfp.md](CORRECTION_2026-12-04_sfp.md) | History: the 4 Dec BTC handoff and the correction of its "drop SFP" advice |
| Findings files in the table above | One per study; each has its scripts and caveats |
| [ibs-trader/](ibs-trader/README.md) | IBS bot for Trading 212 and the 15:50 decision-time backtester |
| [execution/](execution/README.md) | BTC execution research and the maker-entry module / reference bot (`execution/bot/`; follows the live stop rule since 9 Dec) |
| [FINDINGS_2026-12-11_one_funded_account.md](FINDINGS_2026-12-11_one_funded_account.md) | **One 50K funded account, which method?** Your 211/205 London ORB vs ORB E, ORB15, event fade, vol breakout with intraday breaches: ORB E 2/2 MNQ wins ($4.9k → $6.0k/yr) (`research_2026-12-11_one_funded_account/`) |
| [FINDINGS_2026-12-09_train_test_split.md](FINDINGS_2026-12-09_train_test_split.md) | Every strategy re-tested on one split: train 2018–22, unseen 2023–26 (`split_2018_2023/`) |
| [FINDINGS_2026-12-09_methods.md](FINDINGS_2026-12-09_methods.md) | Fibs, levels, pivots, VWAP, 80% rule, EMA/SMA, indicators, daily patterns on that split (~5,500 versions) |
| [FINDINGS_2026-12-09_combinations.md](FINDINGS_2026-12-09_combinations.md) | Indicator pairs, votes, confluence filters and blends on that split (~16,000) |
| [FINDINGS_2026-12-09_grid_search.md](FINDINGS_2026-12-09_grid_search.md) | Grid search of every method's parameters and filter combinations (~72,000 settings) |
| [FINDINGS_2026-12-09_prop.md](FINDINGS_2026-12-09_prop.md) | Prop firm only, re-buying blown accounts: Lucid Flex vs MyFundedFutures, non-ORB strategies, NQ volatility breakout |
| [FINDINGS_2026-12-09_event_fade_vol_breakout.md](FINDINGS_2026-12-09_event_fade_vol_breakout.md) | NQ event-bar fade and volatility breakout: TradingView builds, 18k-variant grid, Lucid vs own money (`research_2026-12-09_event_fade_vol_breakout/`) |
| Research folders | `adaptive/`, `altcoins/`, `market_profile/`, `research_2026-12_orderflow_bb4h/`, `research_2026-12_cfd_capital/`, `research_2026-12-09_gaps/`, `research_2026-12-09_new_ideas/`, `split_2018_2023/`, `research_2026-12-09_event_fade_vol_breakout/`, `research_2026-12-11_one_funded_account/` |

## Train / unseen split, grid search and prop studies (9 Dec 2026)

12. **Train 2018–22 / unseen 2023–26 re-test of everything** (9 Dec 2026): BTC VOL +0.61R → +0.60R a trade and BB-B +0.97R → +0.86R,
   both beating random entries; IBS app rule +0.38% → +0.38% a trade (£212 → £148/yr at £2k); ORB E $3.3k → $9.6k/yr on 1 MNQ but
   ranked only 37th of 630 ORB settings in 2018–22, and the training-best ORB lost in 2023–26; T3 Sharpe 0.80 → 0.98.
13. **Fibs, levels, VWAP, 80% rule, EMA/SMA/indicators, daily patterns** (9 Dec 2026, ~5,500 versions): 364 indicator picks beat
   luck on unseen data 19 times (≈ chance); fib levels no better than their neighbours; VWAP and the 80% rule no better than shifted/fake
   lines; in-sample stars (BTC NR7 t 3.4, NQ VWAP-at-noon t 2.2) collapsed. Only BTC above-EMA trend rules held.
14. **Combinations of all of the above** (9 Dec 2026, ~16,000): no new edge. BTC trend votes/blends hold (Sharpe ~1.0 unseen, DD −25%
   vs −65% buy & hold) = the existing BTC bet; ORB E on high-volatility days only kept most of E's profit with half the trades (paper-track; *dropped after item 15*).
15. **Grid search of all parameters and combinations** (9 Dec 2026, ~72,000 settings): the training-best setting ranked 57th percentile
   unseen (plateau picks the same); 0 of 24 pooled indicator grids beat the best found on time-shifted data; NQ/ES long-only indicator
   settings beat buy & hold unseen 4–5% of the time; only BTC above-long-MA trend rules held. ORB E high-vol filter fails under other
   definitions (drop it); IBS: no filter beats the app rule; VWAP band-fade stop bug fixed (verdict unchanged).
16. **Prop firm only, re-buying blown accounts** (9 Dec 2026): ORB E 2 MNQ nets $3.1k → $5.5k/yr and ES ORB E 4 MES $4.4k → $8.3k/yr
   (all monthly starts positive, beats random direction 92–100%); going bigger or combining NQ+ES at size blows too many accounts;
   at $88 resets random trading is +$0.3–1.8k/yr, at $250 it is −$2.5k while E stays positive. MyFundedFutures: Builder 50K
   profits in both periods (a little below Lucid Flex), Rapid only in 2023–26, Pro loses in training (avoid).
   Non-ORB intraday candidates (noise-band momentum, ES pivot R1, NQ week-high breakout) lose or break even at both firms
   in 2023–26: they earn too slowly for the $2,000 drawdown, and new stops/targets don't rescue them. A new NQ intraday volatility
   breakout (open ± 0.3 × prior RTH range, stop 0.15 ADR) passed: $4.6k → $3.3k/yr at Lucid 3 MNQ, beat random 20/20 unseen;
   lumpy (2022/2026 carry it) and opposite to E on 49% of days → paper-track at a different firm from E.

## TradingView scripts

| Script | Status |
|---|---|
| `nq_orb_strategy.pine` | **Live** (strategy 1): ORB presets A–E (E default), NY, Custom; alerts and lines |
| `nq_orb_prop.pine` | **Live** (strategy 4): E in Lucid prop mode; optional TradersPost automation, tested by `test_nq_orb_prop_json.py`; early-close exit tested by `test_early_close.py` |
| `monthly_check/` | **Run once a month:** which strategies to keep trading or stop, the T3 signal, and your real trades matched against the rules. Read-only. [monthly_check/README.md](monthly_check/README.md) |
| `orb_bot/` | Click bot for strategy 4: takes the TradingView alert, checks it, then moves the mouse and clicks in Tradovate on a Raspberry Pi (or PC); backup exit, control panel. Practice mode by default; never run on the real Tradovate. Setup: [orb_bot/README.md](orb_bot/README.md) |
| `btc_bbb_vol.pine` | **Candidate**: BB-B + VOL, half-size shorts; not yet run in TradingView |
| `btc_bb_breakout.pine` | Reference: BTC 60-min Bollinger breakout |
| `nq_vol_breakout.pine` | **Paper-track**: NQ intraday volatility breakout (band 0.3, stop 0.15 ADR, last entry 10:30); no alerts |
| `mp80_rule_strategy.pine` | Rejected (80% rule); kept for reference |
| `ibs_long_strategy.pine`, `nq_bb_ema_strategy.pine`, `tv_fixed/` | Retired / reference (see `tv_fixed/README.md`) |

The live "BTC 4h SFP+VOL" TradingView script isn't in this repo; its rules are in STRATEGIES.md.

## Re-running

Market data and result tables (`*.parquet`, `*.pkl`) are git-ignored; re-download with `fetch_data.py` (Dukascopy) and
the fetch scripts in each research folder. Install `pandas numpy numba pyarrow` in a virtual environment.
