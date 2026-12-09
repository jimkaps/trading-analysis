# Everything tested so far (to 4 Dec 2026)

> **Correction (4 Dec 2026): do not drop the SFP leg on these results.** The weak SFP figures come from a Python rebuild, not the live rules. See [the correction](../../../../CORRECTION_2026-12-04_sfp.md).

Read this before proposing or testing an idea. Costs are included unless a line says
"gross". "R" = profit as a multiple of the amount risked; "t" = t-statistic (about 2 or more
is the usual bar for a single test, higher for a search). Detailed write-ups are the
FINDINGS files named in each section, in `jimkaps/trading-analysis` unless marked "kernel
repo" (`jimkaps/android_kernel_samsung_crespo`, branch `ccr-8e1b69d6-fr2870` or
`claude/sharp-franklin-o9bmsa`).

## Contents
0. Train 2018–22 / unseen 2023–26 re-test of everything (9 Dec 2026)
1. Opening range breakout (NQ, ES, gold, BTC)
2. IBS and mean reversion
3. Trend-following
4. Bollinger Bands
5. Chart-pattern and course methods
6. BTC microstructure and execution ideas
7. Other coins
8. Polymarket
9. Prop-firm routes

## 1. Opening range breakout (`FINDINGS_orb_prop.md`, `FINDINGS_2026-11-30_user_orb.md`)

| Version | Result (1 MNQ) | Verdict |
|---|---|---|
| Preset E: 07:30–08:30 London, 1 × ADR stop, no TP, flat 15:55 NY | +$58.5k 2020–26, DD −$7.2k; −$2.1k on 2014–19 | Best found; recent regime only |
| User's original A: 07:30–08:20, 205 TP / 211 SL | +$15.2k 2020–26, DD −$7.7k | Superseded |
| User's London ORB: 07:30–08:15, entry on 5-min close outside the range, 411 SL / 205 TP | +$30.1k ($4.4k/yr) vs E +$52.6k on HistData 2020–26; 71% of trades end at the time exit; with no TP +$6.3k/yr | Use E |
| Preset C: 15:00–15:30 London, ±1%, exit 18:30 | +$31.0k 2020–26, 7/7 years, half the profit in 2026 | Superseded by E |
| 432 blends of the user's ORB and E (picked on 2020–23, checked 2024–26) | Best in-sample fell to $5.1k/yr; most stable matched E with a bigger drawdown | None beats E |
| 300+ add-ons to D/E (filters, trailing, partials, news days, etc.) | No improvement | Rejected |
| NQ ORB combo (ORB5, ORB15, opening drive) | ≈ $4.70 a trade, lost in 2026 | Retired |
| ES (1 MES) | E +$23.4k, fragile, 0.67 correlation with NQ | Skip |
| Gold (≈ 1.3 MGC) | E +$31.5k (4/7 years), uncorrelated with NQ (0.05) | Possible small add-on |
| BTC, presets D/E | Loses at 0.12% and 0.05% round-trip fees | Rejected |
| BTC ORB at every hour, 1,746 versions | All lose in both periods; 0 with t > 2 | Rejected |

Robustness checks on E:
- Break-even slippage is about 17 points a round trip.
- In Monte Carlo, a positive year happens 43% of the time even with no edge, so a single
  year proves little. If the edge is weaker than in 2020–26, 1 MNQ needs $15–20k to survive.
- Python and TradingView agree trade by trade (correlation 0.99, Aug–Nov 2026).

## 2. IBS and mean reversion (kernel repo `HANDOFF_FOR_AI_AGENT.md`, `research/`)

| Version | Result | Verdict |
|---|---|---|
| Double-IBS overnight on NQ futures 2000–26 | Robust in and out of sample; also on ES and QQQ | Edge is real |
| QQQ shares, $2k, 2005–26 | +9.7%/yr, DD −17% | Chosen rule (as CFD) |
| App rule (adds RSI(2) < 10 and no Fridays) vs TradingView IBS rule (IBS < 0.2, 0.75 ATR stop) | App: $2,487/yr, DD $3.0k, no losing year; TV: $1,768/yr, DD $5.3k | App rule kept |
| App rule with real 15:50 timing (1 Dec) | 0.32%/trade vs 0.39%, t = 3.4, 3 losing years | Still real, smaller |
| Same, second check with ibs-trader (1 Dec, Nasdaq-100 1-min 2013–26) | 0.35%/trade, t = 3.9, £182/yr at £2k, DD −£180, 2026 only losing year; random entries 0.02% | Edge is real |
| Idle CFD cash next to IBS (6 Dec, `FINDINGS_2026-12-06_cfd_idle_capital.md`): IBS on SPY/IWM/DIA too (split, shared, stacked), T3 as CFDs, buy & hold, 10-month trend | Score 2001–14 / 2015–26: IBS QQQ 525 / 899; 4-index split 536 / 942 (worse 2006–14); T3 CFDs + IBS 1,019 / 792 (2006–14 / 2015–26); others worse | Keep IBS alone; size it up instead |
| 7 fillers on IBS-flat nights only (6 Dec): other-index IBS, overnight drift, turn of month, 200-day trend, gold/bond IBS, short after strong close, pre-holiday | None reached t = 2 in either period; best F3 turn of month t 0.6 / 1.2, F5 gold/bond IBS 0.3 / 1.6 | Rejected |
| 4 day trades on IBS-free days (6 Dec): intraday momentum 15:30–15:50, noise-band momentum, gap fade, afternoon washout (Nasdaq-100 1-min 2013–26, CFD costs) | D1, D3, D4 lose in both periods; D2 noise-band +0.002% (t 0.1) 2013–19, +0.043% (t 1.9) 2020–26, gone at 0.04% cost | Rejected |
| 5 new ideas (6 Dec, `FINDINGS_2026-12-06_new_ideas.md`): FOMC pre-drift, VIX term structure timing, pairs (QQQ/SPY, SPY/IWM, GLD/SLV), Halloween, gold by session; plus weekday effects | FOMC eve +0.07% t 0.4 (2019–26); pairs lose; VIX and Halloween worse than a 200-day filter; gold Asia only in 2020–26; Wednesday +0.10% 2013–26 but zero in 1999–2012 | Rejected |
| Stocks, FX, commodities, vol selling (6 Dec, `FINDINGS_2026-12-06_remaining_ideas.md`): sector momentum/reversal, stock momentum/reversal (survivorship-biased), FX trend/reversal, commodity ETF trend, SVXY (always / VIX timing), CBOE PUT index | FX and commodity rules lose; sector/stock rules ≈ the market (score 61–403 vs IBS 525–899); SVXY −50% in a day (Feb 2018), VIX timing 774 → 37 after 2018; put writing smoother than SPY but not better since 2013 | Rejected |
| Cross-market lead-lag (6 Dec, `FINDINGS_2026-12-06_cross_market.md`): 13 markets → QQQ next day (raw and vs QQQ); NQ ↔ BTC 15-min; NQ day → BTC overnight; BTC weekend → NQ Monday; BTC overnight → NQ day | 0 of 26 daily predictors t > 2 in both periods; NQ → BTC 15-min gross +0.045% 2018–21, +0.007% 2022–26; overnight/weekend tests t < 1. Fading risk-on days ≈ IBS reversal, t ≤ 1.3 | Rejected |
| App rule vs textbook IBS (IBS<.2 → IBS>.8 / close>prev high), band rule, IBS<.2 next close, RSI(2)<10 alone, old app rule, at 15:50 (`FINDINGS_2026-12-01_ibs_methods.md`) | App: score 1,013 (£/yr per £1k DD); next best 688. Textbook won only on QQQ 2015–26 filled at the 16:00 close | Keep the app rule |
| Improvements (vol sizing, exit at open, Friday entries, shorts, Bollinger, 3-down-day, turn of month, 200-day filter, VIX filters, looser thresholds) | None beat the rule in both 2001–14 and 2015–26 | Keep the rule |
| SPY / IWM / DIA | +£183 / +£150 / +£111 a year at £2k (QQQ +£214) | Works on US indices |
| DAX, FTSE, Euro Stoxx, Hang Seng | Lose | Rejected |
| ES same rule | About half NQ's profit; 0.83–0.90 correlation | NQ only |
| BTC same rule | −£129/yr | Rejected |
| London-listed EQQQ / CNX1 (London session) | −3.3%/yr | Rejected |
| QQQ in a GBP Trading 212 Invest account | 0.15% FX each way: +9.7% → −1.3%/yr | Rejected unless USD |
| IBS on Lucid (flat by close) | ≈ break-even per evaluation; overfitted | Rejected |
| Own account NQ/MNQ futures | $2.5–4k/yr per MNQ, DD ≈ $8k | Rejected by user (too risky for £2k) |

## 3. Trend-following (kernel repo `research/FINDINGS_2026-11_trend.md`)

Score = £ a year per £1,000 of worst drawdown. Train 2006–14 / test 2015–26, ISA costs.

| System | Score train / test |
|---|---|
| IBS alone | 698 / 866 |
| **IBS + T3 (⅓ each QQQ, TLT, GLD while 12-month return > 0)** | **1,194 / 1,097** |
| IBS + T1 (QQQ above 10-month average) | 717 / 790 |
| IBS + T2 (dual momentum) | 619 / 484 |
| IBS + buy & hold QQQ | 380 / 797 |
| T3 alone | 889 / 566 |
| IBS + T3 with CFD costs | 847 / 794 |

## 4. Bollinger Bands (`FINDINGS_bollinger.md`)

| Version | Result | Verdict |
|---|---|---|
| Fades / scalps, 1–15 min, 2–5σ, with fib, S/R, VWAP, EMA confluence | No gross edge on BTC, NQ, ES, gold | Rejected |
| Breakouts on 5/15-min bars | Lose after costs | Rejected |
| **BTC 60-min BB(20, 3) breakout, 1.5 ATR stop trailing to the middle band, 50-bar time stop** | +0.30%/trade 2020–26 (≈ $16k/yr on a $50k position, DD $16.6k); passed 2017–19 at +0.79%; all 432 nearby settings profitable | Real but decayed: 1.8% (2017) → 0.1%/trade (2026); same trend bet as SFP+VOL |
| Market-structure filters (HH/HL, BOS, squeeze) | No consistent help | Rejected |
| BB Breakout on Bybit BTC (the user's old alerts), with 0.06% fees | PF 1.06–1.07; DD ≈ the whole gain | Retired |
| BB breakout grid, 11,520 settings (30m–4h, length 10–50, 2–3.5σ, stop 1–3 ATR, mid-band vs chandelier, EMA200, limit entry), 2018–21 → 2022–26 (`FINDINGS_2026-12-04_bb4h.md`) | 4h + mid-band exit + EMA200 is a broad plateau; plateau picks ranked 82–100th percentile out of sample; walk-forward 99R / DD 10.8R vs BB60 123R / DD ~27R | **BB-B (4h, 30, 2.5σ, 1.5 ATR, EMA200, limit) = candidate**: smoother, not more profitable |
| BB-B + VOL smooth-curve search: 450 BB × 288 VOL settings, 648 combos, ensembles, risk rules, Sep 2020–Jun 2023 → Jul 2023–Oct 2026, marked to market (`FINDINGS_2026-12-04_bb4h.md`) | Smoothness picks don't hold (rank corr −0.16 / +0.08 / −0.10); ensembles, overlap cap, vol target, DD brake no better; shorts at half size: Sharpe 1.33 → 1.48 out, DD 17.7% → 14.4% | **Keep settings; shorts half size**; scale by risk per trade (DD ≈ 14% per 1%) |
| BB60 entries: limit 0.1% for 15 min then market | R +0.19 → +0.20 (in), +0.16 → +0.22 (out) | Small gain; order-flow entries no better |

## 5. Chart-pattern and course methods (kernel repo `research/FINDINGS_2026-11.md`, `FINDINGS_2026-11_chart_champions.md`)

| Method | NQ | BTC |
|---|---|---|
| The Strat (2-1-2, 3-1-2, 2-2, 3-2-2; 5m to monthly; FTFC) | No edge (least bad 4h 2-1-2 2R FTFC, not trusted) | No edge |
| Trader Kane "Lab Model" | No reliable edge | All lose |
| ICT (Silver Bullet, sweeps + iFVG, midnight open, PDH/PDL) × 14 filters | Silver Bullet + trend held, but random entries on the same days did as well | Gone after costs |
| 70–80k combined strategies, final period locked | No better than luck | Worse than luck |
| Fibs as confluence | No improvement | Same |
| Chart Champions: Monday range deviation, naked POCs, order-flow delta, funding extremes (QQQ and BTC, daily to 5m) | None beat chance after costs; naked POCs are revisited less than control levels | Same |

| Market Profile / TPO (3 Dec 2026, `FINDINGS_2026-12-03_market_profile.md`): 80% rule (1 and 2 periods), inside-value rotation VAL/VAH → POC, acceptance outside value; 2013–19 and 2020–26 | 80% rule loses 6/7 years in 2013–19, t ≈ 1 after; far side reached 46–59% not 80%; random entries did better. Rotation loses every year | Not tested (futures-session concept) |
| 80% rule grid (3 Dec 2026, `FINDINGS_2026-12-03_80pct_rule_grid.md`): 6,048 day versions (touch or 1–2 × 5/15/30/60-min closes, 6 targets, 5 stops, RTH/24h, 70/80% VA) on NQ, ES, gold + 108 weekly; fake-value-area control | Best t on 2013–19: NQ 1.42, ES 0.69, gold −0.35, no better than fake VAs; 2023–26 winners lost in 2013–19; far side reached 15–57% | Not tested |

Don't re-run these hoping for a different answer.

## 6. BTC microstructure and execution (`execution/FINDINGS_2026-11-30_*.md`)

| Idea | Result |
|---|---|
| Maker-first entry, market fallback after 60 s | +0.02–0.05% a trade in every strategy and period: adopt |
| Skip the trade if the limit doesn't fill | −0.07 to −0.08% a trade: never |
| Deep limits 5–40 bp with long waits | Gains vanished out of sample |
| Cash-and-carry | 9.1% (2024) → 2.0% (2026) on capital, below cash rates |
| Price around funding settlements | Smaller than costs |
| Order-flow imbalance | < 0.5 bp |
| Hour of day | Best hours 2023–24 t = 4.2, lost in 2025–26: luck |
| Bar-close bot flow | Real 1–3 bp, too small; a hidden cost of entering at the close |
| Phemex vs Binance gaps / lag | Below costs; no lag at retail speed |
| Wick catcher (resting buy 1–2% below) | The one survivor; see `strategies.md` |
| Selling up-spikes | Loses |
| Liquidity grabs (prior bar/day, 5–50-bar extremes), NQ daily/1h/4h and BTC 1h/4h (`FINDINGS_2026-12-03_liquidity_orderflow.md`) | All lose after costs; NQ PDH/PDL raids worse than random; NQ 4h grab t 2.2 in-sample → negative |
| Grabs + 8 confluence filters and pairs (~1,100) | BTC 4h 50-bar grab + EMA200 +0.38%/trade at equal size but **flat at 1% risk** (profit only from wide wicks); duplicates SFP |
| Bare SFP proxy (20-bar grab + EMA50/200) at 1% risk, 2018–26 | −35%, DD 36%: the live bot's edge must come from its other rules |
| Order flow: grab + delta/absorption/CVD filters; CVD divergence; absorption/exhaustion bars; footprint stacked imbalances; prior-day volume profile; open interest; book depth | None beats costs out of sample; CVD and OI drops help a little (best ≈ +1.7–3%/yr at 1% risk); absorption curve-fits; footprint/profile levels no better than random |
| Order flow for entry timing (BB60, SFP, VOL, grabs) | ±0.01–0.05R; skipping unconfirmed trades loses; a plain limit order does as well |

## 7. Other coins (1 Dec 2026, rebuild of SFP+VOL, 0.06% fee a side)

| Coin | Avg R a trade | t | R 2023+ |
|---|---|---|---|
| BTC | 0.268 | 3.82 | 0.235 |
| ADA | 0.187 | 3.27 | 0.205 |
| ETH | 0.174 | 3.14 | 0.133 |
| BNB | 0.152 | 2.50 | 0.182 |
| DOGE | 0.127 | 1.69 | 0.043 |
| SOL | 0.090 | 1.55 | 0.018 |
| LTC | 0.076 | 1.53 | −0.005 |
| AVAX | 0.075 | 1.28 | 0.094 |
| LINK | 0.045 | 0.87 | 0.109 |
| TRX | 0.017 | 0.35 | 0.000 |
| XRP | 0.000 | 0.01 | −0.009 |

Every coin is weaker than BTC. The coins crash together (monthly correlation with BTC's
strategy 0.06–0.43), so an 11-coin basket scaled to BTC's drawdown made 10.5%/yr vs 11.5%
for BTC alone. Rejected.

**Re-run 3 Dec 2026 on 31 coins** (`FINDINGS_2026-12-03_altcoins.md`, `altcoins/`; Binance perps
2020–26, 15-min bars, fees + slippage + funding; SFP+VOL and BB60, unchanged rules). Coins picked on
2020–22 did no better than BTC alone on 2023–26 (SFP+VOL 0.033R vs 0.042R; BB60 ETH 0.097R vs BTC
0.109R); all coins together made about zero. BTC-trend filter on alts: worse. BB60 on coins listed
2023–25 (PEPE, WIF, HYPE, TIA, SEI, ARB) made +0.16R (t 2.5), but the same idea on coins listed
2020–22 made −0.05R: seen after the fact, rejected (paper forward test at most). Don't re-run alts.

## 8. Polymarket 15-minute BTC up/down markets (30 Nov – 1 Dec 2026)

- **The "pair ladder" from a social-media post** (buy one side, then the other, to lock a
  pair). Pairs complete 82–87% of the time, but completed pairs are a zero-sum split. It
  loses 0.8–2.2c a pair at 0.5–1c spreads on 16,492 real markets (Jun–Nov 2026).
- **Contrarian signal** (bet against the last 15-min, 1-h and 4-h moves). It made +1.7 to
  +3.6c a trade assuming a 50/50 open. But real pre-open prices already move about 58% of
  the way to the model, and the leftover edge is −0.4 to +0.9c (not significant).
- **Latency:**
  - Quotes up to 60 s older than the BTC price could be traded for +6 to +11c.
  - At 5–60 s after the BTC move, the edge was gone.
  - A live recorder (Coinbase feed plus the Polymarket book) showed latency trades losing
    about 2c a share at every reaction delay down to 0.25 s.
  - Maker fills were picked off at about −3c, against at most +0.5c from the spread.
- **Verdict:** whatever profit such accounts make comes from speed or market-making
  infrastructure, not from the formulas. Rejected.

## 9. Prop-firm routes (`FINDINGS_orb_prop.md`, `prop-firms.md`)

| Plan (preset E, net after all fees, 2020–26) | Per year |
|---|---|
| Lucid Flex 50K, prop mode (2/2 MNQ, $1,200 eval cap) | $7,270 typical start |
| Lucid Flex 150K 5/2 | $6,533 |
| Lucid Flex 50K 3/3 | $5,958 |
| Lucid Pro 150K 5/2 | $5,444 |
| Lucid Pro 50K 2/2 | $4,443 |
| Lucid Flex 50K 2/1 (plain E) | $3,516 |
| MFFU Pro | Fits worst (news rule) |

Every Lucid plan loses on 2014–19 at matching risk except prop mode. No setup reliably passes
one evaluation and keeps one funded account alive for a year, so budget for several.

## 10. One split for everything: train 2018–22, unseen 2023–26 (`FINDINGS_2026-12-09_train_test_split.md`, `split_2018_2023/`)

| Strategy | Train → unseen | Verdict |
|---|---|---|
| BTC VOL (live-like) | +0.61R → +0.60R a trade; random entries same filter +0.30 → +0.27R | Most robust |
| BTC BB-B 4h | +0.97R → +0.86R; random +0.21 → +0.24R; 324-setting BB grid 99% positive unseen | Robust (settings from 2018–21, truly unseen) |
| BTC SFP (live-like, needs close > EMA200) | +0.34R → +0.27R; random +0.30 → +0.21R | ≈ trend filter + trail; diversifier only |
| BTC BB60 | +0.25R → +0.15R, 2025–26 negative | Fading |
| IBS app rule @15:50 | +0.38% → +0.38% a trade, £212 → £148/yr at £2k; all 360 threshold variants positive unseen | Holds; Friday holds +0.59% unseen (post-hoc, forward-test) |
| ORB E | $3.3k → $9.6k/yr on 1 MNQ; ranked 37/630 in training; training-best ORB (NY 10:00–11:00) lost unseen | Hindsight pick; regime bet |
| T3 trend sleeve | Sharpe 0.80 → 0.98, DD −12% → −11% | Holds |
| Wick catcher | +0.36% (108 fills/yr) → +0.25% (15 fills/yr) | Too rare to judge |
| Lucid prop mode on E | median $4.3k → $8.0k/yr | Positive both; less than own account |
| All rejected ideas (gap fade, momentum, noise band, washout, PDH/PDL, OR fade, Silver Bullet, 80% rule, FOMC drift, calendar, VIX, pairs, sectors, cross-market, BTC ORB/IBS/BB fade/hours/Strat/Monday range) | FOMC drift t 3.1 → 1.2; nothing else t > 2 in both | Still rejected |

## 11. Fibs, levels, VWAP, 80% rule, EMA/SMA, indicators, daily patterns on the same split (`FINDINGS_2026-12-09_methods.md`)

| Family (NQ, ES, gold, BTC) | Result 2018–22 → 2023–26 | Verdict |
|---|---|---|
| 13 indicator families (MA cross, price vs MA, MACD, RSI, Stoch, Donchian, Keltner, Supertrend, Ichimoku, ADX, BB, HA), 1h/4h/1D/5m, 364 training picks | Beat circular-shift luck: 101 in training, 19 unseen (≈ chance), 5 both: BTC 4h EMA 5/200 and ADX+EMA50 (trend bet), gold 1h RSI14 reversion (tiny) | Rejected as new signals; BTC EMA trend = existing bet |
| Fib retracements (prior day/week, 0.20–0.80 step 0.02 + exact fibs) | Fib levels = neighbours; all lose after costs in training on ES/gold/BTC | Rejected |
| Daily levels (PDH/PDL/PDC, ON H/L, pivots, Camarilla, week/month H/L and opens, round numbers), fade/break | 88 picks, 0 unseen t > 2; BTC upside breaks t 3.1 → ≤ 1.3 | Rejected |
| VWAP (side, bands, pullback, cross; profile-weighted for NQ/ES) | NQ side-at-noon t 2.2 → −2.0; pullback = shifted VWAP | Rejected |
| 80% rule (TPO, 24 versions/market) | No better than fake VAs | Rejected (again) |
| Daily patterns (NR7/NR4/inside/outside, Williams breakout, 3 down days, Turnaround Tuesday, candles) | BTC NR7 t 3.4 → −0.1; ES 3-down-days beats buy-any-day (IBS effect) | Rejected; nothing beyond IBS |

## 12. Combinations on the same split (`FINDINGS_2026-12-09_combinations.md`)

| Combination type | Result 2018–22 → 2023–26 | Verdict |
|---|---|---|
| Indicator trend × timing, trend × trend, votes (3,168) | Combo beats its better part 19% → 14%; 5 of 72 picks beat luck unseen (≈ chance); survivors: BTC 4h trend vote / SMA100+ADX (trend bet), ES 1h Stoch dip-buy with SMA100 (+3.3%/yr) | Rejected; BTC = existing bet |
| 12 confluence filters × 43 intraday setups, singles and pairs (12,859) | Filters that helped in training helped again 50% (NQ/ES/gold), 71% BTC (daily trend filters); 4 of 80 top picks beat random subsets | Rejected |
| ORB E on high-volatility days (ADR14 > 100-day median) | 0.134%/trade t 2.3 → 0.152% t 2.7 on half the trades; low-vol half ≈ 0 | **Dropped** (section 13: fails under 18 other definitions) |
| Blends of top-10 training rules per market | BTC long-only Sharpe 1.30 → 0.95, DD −25%; NQ/ES/gold no better than random blends | BTC trend only |

## 13. Grid search of every method and combination (`FINDINGS_2026-12-09_grid_search.md`, `split_2018_2023/grid_*.py`)

~72,000 settings. Picks: best training setting and plateau (median of the setting and its grid neighbours). Luck: the whole grid on
shifted or fake data.

| Grid | Result 2018–22 → 2023–26 | Verdict |
|---|---|---|
| Indicators, 986 settings × 3 timeframes × 2 modes × 4 markets (23,664) | Training pick at the 57th percentile unseen (plateau 57th); rank corr 0.26; 0 of 24 pooled grids beat shifted-data luck; long-only settings beating B&H unseen: NQ 4%, ES 5%, gold 29%, BTC 22% | Only BTC above-long-MA trend rules (Sharpe ~1.0–1.2 vs B&H 0.8) = existing bet |
| Levels: stop × target × fade/break × offset × window (25,536) | 17 of 76 level picks beat fake levels in training; none of them had unseen t > 2; real vs fake share with unseen t > 2 about equal | Rejected |
| Fibs 0.20–0.80 × direction × stop × target (19,600) | Exact fib ratios = other ratios; all 8 picks lose unseen | Rejected |
| VWAP (1,644) and 80% rule (324) | All VWAP picks ≤ 0.7 t unseen; 80% rule NQ beat fake VAs in training (t 4.0) but 0.04%/trade t 0.8 unseen | Rejected |
| Daily patterns (516) | Volatility breakout follow k 0.6–0.8 positive both periods on all 4 markets (unseen t 0.6–1.9, 0.02–0.07%/trade); BTC NR7 collapses again | Weak lead only |
| Filters on ORB E / IBS (456) | ORB E high-vol filter: high-vol half beat low-vol half unseen in 5 of 9 definitions; IBS: no filter beat the app rule | Drop the ORB filter; keep IBS as is |

Bug found by the fake-VWAP control: the VWAP band fade (`vwap_mp.py`) put the stop on the profitable side when price was already
past z = k + 1 → phantom wins (fake-line t ≈ 20). Fixed; band fade loses everywhere (verdict unchanged). Lesson: run the fake-line /
shifted-data control on any striking result before believing it.

## 14. Prop firm only, re-buying blown accounts (`FINDINGS_2026-12-09_prop.md`, `split_2018_2023/prop_grid.py`, `prop_check.py`)

Lucid Flex 50K model, intraday worst open loss from 1-min data, run start every month, evaluation cap $600 per MNQ-equivalent.

| Set-up | Net/yr 2018–22 → 2023–26 (median) | Verdict |
|---|---|---|
| ORB E NQ 2 MNQ | $3,140 → $5,550 (worst start $1,990 / $4,600), 13–18 evals/yr; random side $530 / $1,780 | Use |
| ORB E ES 4 MES | $4,420 → $8,280 (worst $2,810 / $5,640); random side $330 / $1,720 | Use after paper/1-account trial |
| Bigger (3 MNQ, 6 MES, NQ 3 + ES 6 combined) | Too many blow-ups; combined goes −$2,010 unseen | No |
| Gold ORB E, daily vol breakout | Lose in training (vol breakout loses everywhere) | No |
| Reset price $150 / $250 | NQ 2 MNQ $4,410 / $2,600; ES 4 MES $7,060 / $5,100; random ≈ 0 / −$2.5k | E holds; $88 partly subsidises |
| MFFU Builder 50K (prop_mffu.py, same engine as prop_firms.py) | NQ 3/2 $2,790 → $4,230; ES 4/4 $4,660 → $4,300; random ≈ $0 | Second choice after Lucid Flex |
| MFFU Rapid 50K | NQ 2/1 $800 → $4,760 (most NQ sizes lose in training); ES 4/4 $1,430 → $5,430 | Only good in 2023–26 |
| MFFU Pro 50K | NQ 2/2 $1,750 → $650; ES loses in training at most sizes | Avoid |
| Lucid Flex 50K, same engine | NQ 3/3 $5,130 → $3,740; ES 4/4 $6,440 → $6,440 | Still first choice |
| Non-ORB intraday under Lucid Flex / MFFU Builder (prop_other.py): NQ noise-band momentum, ES pivot R1 break, NQ week-high break | 2018–22 +$300 to +$1,650/yr → 2023–26 −$1,580 to +$505/yr (best: ES R1 6 MES Lucid $1,650 → $505) | Rejected: too slow for the $2k trailing drawdown; ORB E is the only prop-suitable rule |
| Stop/target grids judged on prop profit (prop_tpsl.py) for noise band, ES R1, NQ week high | Best training picks $0.5–3.4k/yr ≤ random-side grid best ($1.7–3.0k); unseen −$545 to +$1,290 | Rejected |
| **NQ intraday volatility breakout** (09:30 open ± 0.3 × prior RTH range stop orders, stop 0.15 ADR, target 1 ADR or none, flat 15:55) | Lucid 3 MNQ $4,640 → $3,280/yr (random grid best $4,010 train; unseen random median −$555, beaten 20/20); MFFU Builder 3 MNQ $2,440 → $2,440; own account 1 MNQ $2.3k → $2.5k/yr, t 2.4 → 1.7; lumpy (2022, 2026); opposite to ORB E 49% of days, corr 0.05. 2018–26 total at 3 MNQ: own money $64.0k (worst drawdown −$9.6k) vs Lucid $23.2k vs MFFU Builder $14.1k (risk = fees $3.4k / $2.7k). Narrow-day filter (trade only if prior range < 20-day avg, ~11 trades/month) cuts own-money longest flat 634 → 359 days, worst DD −$9.6k → −$6.4k at 3 MNQ, profit $64k → $58k; held unseen (flat 521 → 247 d, beats random skips 92–100%); trend/vol-regime/break-even filters failed. Prop gains less (Lucid $23k → $15k) | Paper-track at a firm without E (own money: use the narrow-day filter) |

