# nq_orb: trading strategy research

Backtests on Dukascopy 1-minute data (NQ, ES, BTC, gold; Jan 2020 – Nov 2026), plus Binance, Phemex and Yahoo data where noted.

## Strategies in use (9 Dec 2026)

1. **NQ ORB, preset E** on MNQ (own account / reference): TradingView alert "NQ ORB E".
2. **IBS, phone-app rule** on the US Tech 100 CFD (Trading 212): the IBS Assistant Android app.
3. **BTC 4h SFP + VOL** on Phemex (automated bot): TradingView alert as a cross-check. Keep both legs
   ([gaps check, 9 Dec](FINDINGS_2026-12-09_gaps.md)).
4. **NQ ORB E, Lucid prop mode** on Lucid Flex 50K (2 MNQ): TradingView alert "ORB E prop"; optional automation in
   [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md) (not live).

Candidates: BB-B 4h breakout next to SFP+VOL (`btc_bbb_vol.pine`, forward test first), IBS + T3 trend sleeve, BTC wick catcher, QQQ opening-range fade (paper).

Rules, sizes, alerts and what was retired: [STRATEGIES.md](STRATEGIES.md).
**What to change next: [ACTION_PLAN_2026-12-01.md](ACTION_PLAN_2026-12-01.md)** (maker-first entries on the BTC bot, fill logging, what not to build).

## Start here

| Document | What it covers |
|---|---|
| [FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md) | **Latest (9 Dec):** every open item checked. SFP leg rebuilt with the live rules and matched to the TradingView trades (161 SFP trades, +$3,665, every year positive: keep it; its edge is trend-following, not the trigger); BB-B + VOL Pine script with a Python twin; minimum order sizes; forward-test pass mark; the reference bot's trailing stop differs from the live rules |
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
| [FINDINGS_2026-12-08_80pct_tradingview_check.md](FINDINGS_2026-12-08_80pct_tradingview_check.md) | The 80% rule run in TradingView (Deep Backtesting, MNQ/MES/MGC, Dec 2023 – Dec 2026): no demonstrated edge; matched trade by trade with Python on 9 Dec (same rules, same verdict), holiday list and data checked. **Closed** |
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
| [research_2026-12-09_gaps/](research_2026-12-09_gaps/README.md) | Scripts, 4h data and outputs for the 9 Dec gaps check; prompt for a TradingView run of `btc_bbb_vol.pine` |
| [LUCID_AUTOMATION.md](LUCID_AUTOMATION.md) | Automating the Lucid prop trades (strategy 4) with TradingView alerts and TradersPost: setup, paper test, contract rolls, risks |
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

12. **Adaptive parameters** (7 Dec 2026): walk-forward re-optimisation, regime switching and equity-curve gates did no
   better than picking settings at random on BTC, QQQ IBS and NQ ORB, and rescued none of six dead strategies. What held up:
   blending nearby settings, volatility sizing on the BTC breakout, and a family-level off-switch for dead strategies.
13. **SFP leg checked in the repo** (9 Dec 2026): the live rules (close > EMA200, stop ratcheted to close − 2 × ATR at each
   4h close) reproduce the TradingView trades (262 of 298 matched) and give SFP +0.38R a trade (t 2.3) on 2022–26, and
   +0.28 / +0.30R on untouched 2017–19 and 2020–22. Random entries with the same trend filter and exits do about as
   well, so SFP is a trend-following leg. The rebuild rules give ~0R. **Keep SFP.**
14. **BB-B + VOL in Pine** (9 Dec 2026): `btc_bbb_vol.pine`; its 4h Python twin gives $1,000 → $3,886 on Binance
   Sep 2020 – Oct 2026 (24.6%/yr). Half-size shorts need $2,000+ to clear the 0.001 BTC minimum. Not compiled in
   TradingView yet; forward-test rules are in the findings.

## TradingView scripts

- `nq_orb_strategy.pine`: ORB presets A, B, C, D, E (default), NY and Custom; entry/exit alerts and entry/SL/TP lines (TradingView version 5).
- `ibs_long_strategy.pine`: the TradingView IBS long rule with alerts (retired: the phone-app rule is better).
- `tv_fixed/`: fixed copies of the scripts that were on the "Unnamed" layout (see its README).
- `nq_bb_ema_strategy.pine`: NQ Bollinger + EMA200 strategy.
- `btc_bb_breakout.pine`: BTC 60-minute Bollinger breakout (use on a 1-hour BTC chart).
- `btc_bbb_vol.pine`: BTC 4h BB-B + VOL candidate (two legs, half-size shorts, % risk sizing). Use on a 4-hour BTC perp chart. See FINDINGS_2026-12-09_gaps.md.
- `mp80_rule_strategy.pine`: the Market Profile 80% rule (rejected; kept for reference).
- `nq_orb_prop.pine`: preset E in Lucid prop mode (2 MNQ; $1,200 daily cap in the evaluation). See STRATEGIES.md, strategy 4.
  Pine version 6; optional "Send orders to TradersPost" mode automates the orders ([LUCID_AUTOMATION.md](LUCID_AUTOMATION.md));
  `test_nq_orb_prop_json.py` checks its order messages against TradersPost's webhook spec.

## Re-running

Market data and result tables (`*.parquet`, `*.pkl`) are git-ignored. Re-download with `fetch_data.py`
and install `pandas numpy numba pyarrow` in a virtual environment.
