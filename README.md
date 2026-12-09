# nq_orb: trading strategy research

Backtests on Dukascopy 1-minute data (NQ, ES, BTC, gold; Jan 2020 – Nov 2026).

## Strategies in use (24 Nov 2026)

1. **NQ ORB, preset E** on MNQ (Lucid prop account): TradingView alert "NQ ORB E".
2. **IBS, phone-app rule** on the US Tech 100 CFD (Trading 212): the IBS Assistant Android app.
3. **BTC 4h SFP + VOL** on Phemex (automated bot): TradingView alert as a cross-check.

Rules, sizes, alerts and what was retired: [STRATEGIES.md](STRATEGIES.md).
**What to change next: [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md)** (maker-first entries on the BTC bot, fill logging, what not to build).

## Start here

| Document | What it covers |
|---|---|
| [FINDINGS_2026-12-09_prop.md](FINDINGS_2026-12-09_prop.md) | **Prop firm only, re-buying blown accounts** (Lucid Flex 50K model, intraday worst-loss breaches): ORB E at 2 MNQ ($3.1k → $5.5k/yr) or on ES at 4 MES ($4.4k → $8.3k/yr) profits in both periods and beats random direction; bigger sizes, NQ+ES in one account, gold ORB and the daily volatility breakout fail. Cheap $88 resets make even random trading slightly positive; E still profits at $250. **MyFundedFutures:** Builder 50K also profits ($2.8k → $4.2k/yr NQ 3/2; $4.7k → $4.3k ES 4/4), Rapid only in 2023–26, Pro is the worst fit; Lucid Flex stays first. **Non-ORB strategies** (noise-band momentum, ES pivot R1 and NQ week-high breakouts) fail under funded rules: too slow for the $2k drawdown; new stops/targets don't rescue them. **New: NQ intraday volatility breakout** (09:30 open ± 0.3 × prior range, stop 0.15 ADR) $4.6k → $3.3k/yr at Lucid 3 MNQ, beats random 20/20 unseen; lumpy, opposite to E half the time (paper-track, separate firm). 2018–26 at 3 MNQ: own money $64k vs Lucid $23k vs MFFU $14k. Trading only after a narrower-than-average day cuts the longest flat spell from 634 to 359 days (worst fall −$9.6k → −$6.4k) and held on unseen data |
| [FINDINGS_2026-12-09_grid_search.md](FINDINGS_2026-12-09_grid_search.md) | **Grid search of every method's parameters and of filter combinations** (~72,000 settings + ~375,000 luck runs): training-best settings rank only 57th percentile unseen (plateau picks no better); no pooled indicator grid beats shifted-data luck; only BTC trend rules beat buy & hold; drop the ORB E high-vol filter (fragile); VWAP band-fade stop bug found and fixed |
| [FINDINGS_2026-12-09_combinations.md](FINDINGS_2026-12-09_combinations.md) | **Combinations** (~16,000): trend × timing indicator pairs, trend pairs, votes, 12 confluence filters (single and pairs) on 43 intraday setups, blends of top rules. Combos beat their own parts unseen 14% of the time; filters help again ~50% (coin flip); only BTC trend combos held (the ORB E high-volatility filter was later shown to be fragile: see the grid search) |
| [FINDINGS_2026-12-09_methods.md](FINDINGS_2026-12-09_methods.md) | **Fibs, daily levels, pivots, 80% rule, VWAP, EMA/SMA, 13 indicator families and daily patterns**, ~5,500 versions on NQ/ES/gold/BTC, train 2018–22 / unseen 2023–26: nothing new holds; fib levels = any other level; only BTC above-EMA trend rules beat luck (same bet as the BTC bot) |
| [FINDINGS_2026-12-09_train_test_split.md](FINDINGS_2026-12-09_train_test_split.md) | **Every strategy re-tested on one split: train 2018–22, unseen 2023–26.** VOL and BB-B (BTC) and IBS held up; ORB E is a hindsight pick (a training-only ORB choice lost in 2023–26); SFP ≈ random entries in its trend filter; every rejected idea failed again. Scripts: `split_2018_2023/` |
| [HANDOFF_2026-12-04.md](HANDOFF_2026-12-04.md) | BTC handoff of 4 Dec 2026: conclusions, the suggested BB-B + VOL setup, open items. **Its advice to drop SFP is corrected below** |
| [CORRECTION_2026-12-04_sfp.md](CORRECTION_2026-12-04_sfp.md) | **Read before using the 4 Dec BTC results:** the weak SFP leg was a rebuild artefact; keep SFP in the live bot |
| [STRATEGIES.md](STRATEGIES.md) | The three strategies in use, how each one alerts, and what was retired |
| [FINDINGS_2026-11-24.md](FINDINGS_2026-11-24.md) | TradingView script check and fixes, ORB vs IBS, app IBS vs TradingView IBS, ORB combo vs E, combined P&L, Lucid |
| [FINDINGS_2026-11-30_user_orb.md](FINDINGS_2026-11-30_user_orb.md) | The user's own London ORB (07:30–08:15, 411 SL / 205 TP) vs preset E, 432 blends (none beats E), and ORB on BTC at every hour (all lose) |
| [FINDINGS_2026-11_patterns_ibs.md](FINDINGS_2026-11_patterns_ibs.md) | The Strat, Trader Kane, ICT, fibs and 80k-strategy searches on NQ and BTC (no edge), and IBS improvement tests (keep the app rule) |
| [FINDINGS_2026-12-06_cross_market.md](FINDINGS_2026-12-06_cross_market.md) | Cross-market signals (13 markets → NQ, NQ ↔ BTC intraday, overnight and weekend): none works |
| [FINDINGS_2026-12-06_remaining_ideas.md](FINDINGS_2026-12-06_remaining_ideas.md) | Stocks, FX, other commodities and selling volatility: nothing beats holding the market or IBS |
| [FINDINGS_2026-12-06_new_ideas.md](FINDINGS_2026-12-06_new_ideas.md) | Five new ideas not tied to IBS (FOMC drift, VIX term structure, pairs, Halloween, gold sessions): none works |
| [FINDINGS_2026-12-06_cfd_idle_capital.md](FINDINGS_2026-12-06_cfd_idle_capital.md) | Idle cash in the CFD account next to IBS: other indices, T3 as CFDs, buy & hold and trend filters don't beat IBS alone; trade IBS bigger instead (sizing table); 7 strategies for the nights IBS is flat and 4 day trades for IBS-free days all fail |
| [FINDINGS_2026-12-01_ibs_methods.md](FINDINGS_2026-12-01_ibs_methods.md) | Which IBS method is best (app rule vs 6 textbook/published rules, at the real 15:50 decision time): keep the app rule; the ibs-trader bot and backtester |
| [ibs-trader/](ibs-trader/README.md) | IBS bot for Trading 212 (the app rule; Invest/ISA API, manual CFD instructions, paper) and the 15:50 decision-time backtester |
| [mp80_rule_strategy.pine](mp80_rule_strategy.pine) | TradingView version of the 80% rule, with the same settings as the Python grid (trigger timeframe, target, stop, 70/80%, RTH/24h, TPO or real-volume value area). For cross-checking on CME data |
| [FINDINGS_2026-12-03_80pct_rule_grid.md](FINDINGS_2026-12-03_80pct_rule_grid.md) | The 80% rule searched thoroughly: 6,048 day + 108 weekly versions (5–60 min triggers, targets, stops, 70/80% and RTH/24h profiles) on NQ, ES, gold, with a fake-value-area luck control. Nothing holds |
| [FINDINGS_2026-12-03_market_profile.md](FINDINGS_2026-12-03_market_profile.md) | Market Profile / TPO day trading on NQ and ES 2013–26: 80% rule, value-area rotation, acceptance outside value. All fail; the far side is reached 46–59% of the time, not 80% |
| [FINDINGS_2026-12-03_altcoins.md](FINDINGS_2026-12-03_altcoins.md) | The BTC trend strategies (SFP+VOL, 60-min Bollinger breakout) on 31 alt coins: no coin worth adding; the new-listing breakout pattern failed on the older cohort |
| [FINDINGS_orb_prop.md](FINDINGS_orb_prop.md) | NQ opening range breakout (presets A–E), everything tested on top of it, ES/BTC/gold, prop-firm and own-account simulations |
| [FINDINGS_bollinger.md](FINDINGS_bollinger.md) | Bollinger Band scalps, confluence filters and breakouts on BTC, NQ, ES, gold; BTC 60-minute breakout stress test |
| [FINDINGS_2026-12-07_adaptive.md](FINDINGS_2026-12-07_adaptive.md) | Can strategies re-tune themselves? Walk-forward, regime switching, equity-curve gates, vol-scaled size on BTC / QQQ IBS / NQ ORB (`adaptive/`): no method beat random selection; blending settings and BTC vol-scaling held up |
| [FINDINGS_2026-12-07_adaptive_noedge.md](FINDINGS_2026-12-07_adaptive_noedge.md) | Adaptive parameters on six strategies that had no edge (BTC 15m fade/breakout, BTC hourly ORB, BTC IBS, NQ 15m fade, NQ NY ORB): none rescued; a family-level kill switch turns dead strategies off |
| [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md) | What to do differently after the execution research, in order |
| [FINDINGS_2026-12-03_liquidity_orderflow.md](FINDINGS_2026-12-03_liquidity_orderflow.md) | Liquidity grabs (NQ, BTC), grabs + confluence, 7 order-flow tests (delta/CVD, absorption, footprint stacked imbalances, volume profile, open interest, book depth) and order-flow entries on BB60/SFP/VOL: no edge |
| [FINDINGS_2026-12-04_bb4h.md](FINDINGS_2026-12-04_bb4h.md) | BB breakout search (11,520 settings, plateau + walk-forward): **BB-B 4h + EMA200** candidate, and running it with SFP+VOL on $1,000 |
| [research_2026-12_orderflow_bb4h/](research_2026-12_orderflow_bb4h/README.md) | Scripts, result tables and the $1,000 equity-curve chart for the two findings above |
| [execution/](execution/README.md) | BTC execution and microstructure research on Binance/Phemex tick data: maker vs taker entries, 9 small-trade ideas, the wick catcher, and the maker-entry bot for Phemex |

## Headline results

1. **Preset E on MNQ** (London 07:30–08:30 breakout, 1 × 14-day average range stop, flat 15:55 NY):
   +$58.5k on 1 MNQ over 2020–26, −$7.2k worst drawdown, 7 of 7 years profitable. Best strategy found,
   **but it failed on untouched 2014–19 data** (−$2.1k, edge indistinguishable from zero): see the findings.
2. **BTC 60-minute Bollinger breakout** (3σ, stop trailed to middle band): real edge that passes stress
   tests **and its out-of-sample test on 2017–19** (+0.79%/trade, all nearby settings profitable). The most
   robust edge found, but decaying almost every year: 1.8% (2017) → 0.5% (2018–19) → 0.1% a trade (2025–26).
3. **Bollinger scalps / fades and 300+ ORB add-ons:** no edge after costs.
4. **Prop route:** with real Lucid / MyFundedFutures rules, Lucid Flex fits E best: $2.2k–6.5k/yr in 2020–26
   depending on size, but every plan loses (fees) if the edge is gone. MFFU Pro fits worst (news rule).
   No setup keeps a single funded account alive reliably.
5. **Slippage / Monte Carlo:** slippage is not the risk (break-even ~17 pts round trip in 2020–26). The risk is
   the edge itself: if it is weaker than 2020–26, 1 MNQ needs $15–20k to survive, and a year of results
   is weak evidence either way (a positive year happens 43% of the time even with no edge).
6. **Maker-first entries on the BTC bot** (post-only, market fallback after 60 s): +0.02–0.05% a trade in every
   strategy and period, about +5% on SFP+VOL ($7,970 → ~$8,370 on the TradingView trades). Skipping unfilled
   entries instead loses. Code in `execution/bot/`.
7. **Short-term BTC edges at retail speed:** carry, hour of day, funding times, order flow, bar-close flow and
   Phemex–Binance gaps all fail after costs or out of sample. Only the **wick catcher** (resting buys 1.5% below,
   exit after 15 min) held in 2020–22, 2023–24, 2025–26 and on Phemex, but it is small, lumpy and getting rarer.
8. **The app's IBS rule is the best IBS method tested** (1 Dec 2026): at the real 15:50 decision time on
   Nasdaq-100 1-minute data, 2013–26, £182/yr at £2,000 a trade after CFD costs, worst drop −£180, 13 of 14 years
   positive, t = 3.9, and no random-entry set matched it. Six textbook/published IBS rules made at most £10/yr more
   (band rule £192, textbook £187) with 1.5–3× the drawdown.

9. **Liquidity grabs, footprint and order flow** (2–3 Dec 2026): ~3,500 variants on NQ and BTC (sweeps, confluence,
   delta/CVD, absorption, stacked imbalances, volume profile, open interest, book depth). Nothing beats costs at
   1% risk out of sample. As entries for existing strategies, order flow adds nothing over a plain limit order.
10. **BB-B: 4h Bollinger(30, 2.5) breakout with EMA200 trend** (4 Dec 2026): top of an 11,520-setting search, picked
   on 2018–21 by plateau score; out-of-sample 2022–26 MAR 1.8 vs 0.8 for BB60. With SFP+VOL on $1,000 (compounding,
   Dec 2022 – Oct 2026): $4,893 end, worst drawdown 13.9%, correlation +0.07. Walk-forward: smoother than BB60, not
   more profitable. Candidate for a small forward test.
11. **BB-B + VOL for a smooth, scalable curve** (4 Dec 2026): re-optimising either leg for smoothness is curve-fitting
   (in- vs out-of-sample rank correlation −0.16 / +0.08; picks at the 27th percentile). Keep current settings; **shorts at
   half size** improved Sharpe and drawdown in both periods. $1,000 → $5,822 (33%/yr, worst DD 14.4% marked to market),
   drawdown scales ~linearly with risk per trade (0.5% → 7%, 1.5% → 21%).

**Correction to result 11:** it drops SFP because of a Python rebuild that does not match the live rules. See [CORRECTION_2026-12-04_sfp.md](CORRECTION_2026-12-04_sfp.md).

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

- `nq_orb_strategy.pine`: ORB presets A, B, C, D, E (default), NY and Custom; entry/exit alerts and entry/SL/TP lines (TradingView version 5).
- `ibs_long_strategy.pine`: the TradingView IBS long rule with alerts (retired: the phone-app rule is better).
- `tv_fixed/`: fixed copies of the scripts that were on the "Unnamed" layout (see its README).
- `nq_bb_ema_strategy.pine`: NQ Bollinger + EMA200 strategy.
- `btc_bb_breakout.pine`: BTC 60-minute Bollinger breakout (use on a 1-hour BTC chart).
- `nq_orb_prop.pine`: preset E in Lucid prop mode (2 MNQ; $1,200 daily cap in the evaluation). See STRATEGIES.md, strategy 4.

## Re-running

Market data and result tables (`*.parquet`, `*.pkl`) are git-ignored. Re-download with `fetch_data.py`
and install `pandas numpy numba pyarrow` in a virtual environment.
