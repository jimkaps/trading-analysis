# Everything tested so far (to 9 Dec 2026)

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
10. Adaptive parameters (7 Dec)
11. SFP leg and BB-B + VOL Pine twin (9 Dec)
12. Five more ideas as grid searches (9 Dec)
13. Exit methods and chart-level stops/targets (9 Dec)
14. Untested scalps, 10 years, and month-end rebalancing (10 Dec)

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
| 80% rule in TradingView (8 Dec 2026, `FINDINGS_2026-12-08_80pct_tradingview_check.md`): `mp80_rule_strategy.pine`, Deep Backtesting Dec 2023 – Dec 2026, MNQ TPO / Volume / Touch, MES, MGC | MNQ TPO −3.05 pts/trade (PF 0.91), Volume −8.45, Touch +6.07 (all from 2025), MES +0.79, MGC −0.50 | Agrees with Python: no edge. 9 Dec: matched trade by trade (correlation 0.90–0.96, same side on matched days), holidays and back-adjustment checked. **Closed; don't re-test** |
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
| Lucid Flex 50K, prop mode (2/2 MNQ, $1,200 eval cap) | $7,270 typical start; other runs $4,292–7,959 (22 Dec) |
| Lucid Flex 150K 5/2 | $6,533 |
| Lucid Flex 50K 3/3 | $5,958 |
| Lucid Pro 150K 5/2 | $5,444 |
| Lucid Pro 50K 2/2 | $4,443 |
| Lucid Flex 50K 2/1 (plain E) | $3,516 |
| MFFU Pro | Fits worst (news rule) |

Every Lucid plan loses on 2014–19 at matching risk except prop mode. No setup reliably passes
one evaluation and keeps one funded account alive for a year, so budget for several.

## 10. Adaptive parameters (7 Dec 2026, `FINDINGS_2026-12-07_adaptive.md`, `FINDINGS_2026-12-07_adaptive_noedge.md`, `adaptive/`)

| Test | Result | Verdict |
|---|---|---|
| Walk-forward re-optimisation (8 variants) and regime-switched parameters, quarterly, on BTC 1h breakout (81 sets), QQQ IBS (96), NQ ORB around E (45) | Sharpe BTC 0.42–0.98, IBS 0.83–1.18, ORB 0.29–0.72 vs random set each quarter 0.72 / 0.88 / 0.39; 4 of 32 beat 90% of random draws (3.2 expected by chance) | No better than luck |
| Ensemble (all sets, equal weight) | BTC 1.06, IBS 1.35, ORB 0.65 | Blend nearby settings rather than pick one |
| Equity-curve gates, market-regime gates | No consistent gain | Rejected |
| Volatility-scaled size | Helped the BTC breakout only | Use for BTC trend |
| The same battery on 6 dead strategies (BTC 15m fade/breakout, BTC hourly ORB, BTC IBS, NQ 15m fade, NQ NY ORB) | All 30 adaptive variants lost where every setting lost | Adaptation doesn't rescue dead strategies |
| Family-level off-switch (trade only if the whole family made money over 6–12 months) | Turned dead families off (0 trades); trimmed real ones a little (BTC 1.06 → 0.97, ORB 0.65 → 0.48) | Useful as an off-switch, reviewed by hand |

About 115 adaptive variants and 30 gates were tried in total. Don't re-run walk-forward or regime tuning.

## 11. SFP leg and BB-B + VOL Pine twin (9 Dec 2026, `FINDINGS_2026-12-09_gaps.md`, `research_2026-12-09_gaps/`)

| Test | Result | Verdict |
|---|---|---|
| SFP+VOL rebuilt with the live rules (close vs EMA200, Wilder ATR, stop ratcheted to close − k·ATR each 4h close), matched to the 298 TradingView trades | 262 matched (F1 0.91) vs 241 for the 4 Dec rebuild; SFP = 161 trades, +$3,665, positive 2023–26; VOL 101 trades +$4,673 | The 4 Dec "SFP ≈ 0R" was the rebuild's trail |
| Live-rules SFP on other periods, R before fees | Binance spot 2017–19 +0.28R (t 1.1), perp 2020–22 +0.30R (t 1.9), 2022–26 +0.38R (t 2.3); 4 Dec rebuild rules +0.10 / +0.06 / −0.00R | Keep SFP |
| Nearby settings (lookback 15/20/25 × stop 1.5/2/2.5 ATR) | All positive in every period (+0.13 to +0.44R) | Robust |
| Random entries in the same trend state with the same stop | +0.44R (2017–19), +0.22R, +0.26R; 86% / 20% / 12% of random sets as good | Trigger adds little: SFP is a trend-following leg |
| BB-B + VOL Pine twin on 4h bars (market entries, $1,000, 0.75% / 0.375%) | Binance Sep 2020 – Oct 2026 $3,886 (24.6%/yr, DD 7.2% closed); rebuild VOL trail $3,218 vs $3,835 in the 1-min research | Consistent with 4 Dec |
| Half-size shorts vs 0.001 BTC minimum | $1,000: 20% of VOL shorts too small (38% in 2025–26); $2,000+: none | Need $2,000+ or accept skips |

## 12. Five more ideas as full grid searches (9 Dec 2026, `FINDINGS_2026-12-09_new_ideas.md`, `research_2026-12-09_new_ideas/`)

Each was picked on an early period and checked on later ones, with a luck control on the whole grid.

| Test | Result | Verdict |
|---|---|---|
| Crypto momentum between coins: every Binance USDT coin incl. delisted (691 histories), top 20/50 by volume, lookback 7–180 d, top 3/5/10, weekly/monthly, BTC trend filter, long or long-short (1,152 cells) | Long-only best pick Sharpe 1.98 (2018–21) → −0.18 (2022–26), DD −89%; 95% of cells positive 2018–21, 1% after. Long-short best 0.96 → 0.46 (t 1.0) | Rejected; BTC above its 100-day average beat it (+20%/yr 2022–26) |
| Month-end stock/bond rebalancing (VFINX vs VUSTX month-to-date; Nasdaq-100 and S&P 500, CFD costs, 1,500 cells each) | Nasdaq grid best t 2.2, below shuffled-signal median 2.6. Fixed test "long 4 days before to 2 after month-end when stocks lagged bonds": S&P +1.15% / +0.88% / +0.93% a trade (t 3.8 / 1.4 / 2.7) vs +0.16 / +0.19 / +0.11% when they led; shuffle p < 0.001; 76–100% of 50 nearby windows agree. Nasdaq weak (t 1.9 / 1.3 / 1.6) | Real on the S&P 500 only, small (~4 trades/yr, ≈ £430/yr per £10k) |
| Options-expiry week, Nasdaq-100 and S&P 500 1986–2026 (480 cells each) | Nasdaq best t 3.7 → 0.2 / 1.9 (random calendars' picks 0.4 / 1.1); S&P 3.8 → 0.4 / 0.6; "short the week after triple witching" t −0.5 / 0.0 / −0.9 | Rejected |
| BTC CME gap, 441 weekends Dec 2017 – May 2026 (CME 24/7 since then), 320 cells | Gaps revisited within a week 70% vs 57% for placebo windows, but every fade cell lost in 2022–26; best early pick worse than 94% of placebos | Rejected |
| ETH/BTC ratio z-score mean reversion and trend, 4h/1d, plus 14 coin/BTC pairs (768 cells each) | Reversion positive in 1% / 3% of cells; trend 93% → 41%, best pick t 3.6 → −1.5, positive on 1 of 14 other pairs | Rejected |

| Month-end rule vs the IBS app rule, day by day 1999–2026 (`month_end_ibs_overlap.py`) | 19% of month-end days are IBS days, but half the month-end profit is on them (IBS +0.60%/day inside the windows vs +0.21% outside). On IBS-free days: £212 / £130 a year per £10k, Sharpe 0.27 / 0.25; IBS + it on IBS-free days Sharpe 0.69 / 1.05 vs IBS alone 0.63 / 1.05 | Adds little to IBS; closed. Not to be used as an IBS filter |

About 17,000 cells in total. All five are closed: don't re-run these ideas with other settings.

Not tested on purpose: NR7/inside-bar breakouts (covered by the Bollinger and Strat searches) and post-earnings
drift (no earnings data). See the findings file for the reasons.

## 13. Exit methods (9 Dec 2026, `FINDINGS_2026-12-09_exits.md`, `research_2026-12-09_exits/`)

87 variants, entries fixed (paired with the current exit), 3 periods each (IBS 2). Methods: swing-structure trail
and first stop, Parabolic SAR, volatility-regime wider/tighter stops and regime-switched TP or SAR, partial
profits, break-even, partial + break-even.

| Strategy | Result | Verdict |
|---|---|---|
| BTC SFP / VOL / BB-B (2017–19, 2020–22, 2022–26) | 9 of 117 beat the current exit in all periods (≈ 15 by luck). Partials, SAR, swing first stops lose on every leg and period. BB-B wider stop when volatile: +0.03 to +0.47R but drawdown 11.6R → 23–33R in 2022–26, random regime labels as good in 2017–22. BB-B swing trail n 5–8: gain mostly 2017–19, t ≤ 1.2. VOL break-even at 1R: +0.01–0.02R (the ratchet already does it) | Keep current exits |
| IBS app rule (QQQ daily 2001–14 / 2015–26) | 14 variants, none better in both periods; structure stops worst (score 95–122 vs 743 in 2001–14) | Keep next-close exit |
| NQ ORB E (2014–19, 2020–23, 2024–26) | 34 variants, none beats E in all periods ($ or $/DD). 5-min swing trails and SAR cost $5–14k/yr in 2020–26; break-even at 0.5 ADR helps 2014–19 (+$310/yr) but costs later; nothing rescues 2014–19 | Keep E |
| Stops / targets at chart levels: prior-day and prior-week high/low/close, today's open, Fibonacci extensions and retracements, untaken swing highs/lows, equal-high/low pools (40 variants; luck check = level distances shuffled between trades) | Targets cut profit on SFP, BB-B and ORB E almost everywhere. BTC: 3 of 39 pass three periods (≈ 5 by luck), none beats shuffled distances. ORB: none beats E; prior-day target makes 2014–19 ≈ break-even (luck 0.05) but costs $2–3.9k/yr in 2020–26. IBS: signal-day-high target 833 / 681 vs 743 / 756; equal-lows stop +£1–2/yr (rare) | Don't use level-based exits |
| 1h swing stops with bigger buffers: swing n 2/3/5 on 1h bars, buffer 0.5/1/1.5/2 × 1h ATR, as first stop, trail or both (36 per strategy; IBS rebuilt on Nasdaq-100 1-min at 15:50) | BTC 0 of 108 beat the current exit in 3 periods (SFP first stop +0.08R 2017–22, −0.06 to −0.18R 2022–26). ORB: none beats E; trails cost $0.8–5.6k/yr in 2020–26. IBS: first stop cuts 2013–19 drawdown but costs £25–80/yr in 2020–26; only n5 / 0.5 ATR scores better in both, isolated and luck 0.20 / 0.13 | Don't use; keep the current exits |
| SFP 5 bp pull-back entry filter on the live SFP rules (9 Dec, `FINDINGS_2026-12-09_gaps.md` section 7; 1-min Binance, 0–10 bp × 1–60 min, skip vs chase) | Skipping unfilled signals: −0.3 / −2.2 / −2.5R a year (2017–19 / 2020–22 / 2022–26); skipped trades were winners (+0.2 to +1.2R), luck p 0.60–0.99. The old rebuild's +0.2% came from its skipped trades being losers. "Limit, then market" gains only the maker fee | Don't add; keep maker-first with market fallback |

Don't re-test exit families, level-based stops/targets or swing stops on other timeframes on these strategies.


## 14. Untested scalps, last 10 years, and month-end rebalancing (10 Dec 2026, `FINDINGS_2026-12-10_scalping.md`, `research_2026-12-10_scalping/`)

Dukascopy NQ/ES 1-min and Binance BTC 1-min, Dec 2016 – Nov 2026; A = to 2021, B = 2022–26; ~340 variants.

| Test | Result | Verdict |
|---|---|---|
| S1 round numbers, NQ 100-pt levels: fade first touch / trade the break, 9 stop-target settings, control levels offset 37/63 | All lose (best −0.78 / −0.57 pts); no different from control levels | No edge |
| S1 round numbers, BTC $1,000 levels | All lose at 0.10% RT; but breaks beat control levels by +0.07–0.12% (A) / +0.01–0.06% (B), fades at rounds 0.04–0.19% worse, in all 9 settings | Real effect, too small; don't rest limits or stops right at $X,000 |
| S2 CPI/NFP/FOMC first minutes (2020–26 dates only; bls.gov blocked), cont/fade, 4 holds, stops, 68 variants | Signs flip between 2020–22 and 2023–26 | No edge |
| S3 NQ night-session (20:00–02:00) fade to session average, 2018–26 | −1.6 to −4.0 pts/trade, 0/9 years | Loses |
| S4 BTC CME weekend-gap fade, 36 settings | 0/36 positive in 2022–26; gap level touched 80% vs mirror level 81% | Myth |
| S5 NQ options-expiry pinning to 100/50-pt strikes | No difference vs control levels or other Fridays | No edge |
| S6 NQ–ES 1-min spread z-score fade, 9 settings | Gross +0.002–0.008%, net −0.02 to −0.05%, 0/10 years | Loses |
| **U1 month-end rebalancing**: R = SPY − TLT month to date; |R| ≥ 2% → fade it (short Nasdaq if stocks won) from the 4th–6th-from-last close to the last close | Signal from previous close: 12/12 positive, enter 5th-from-last +0.48%/trade t 2.5 (2002–16 +0.54, 2017–21 +0.41, 2022–26 +0.40); 20/20 hold-to-month-end neighbours positive; TLT leg t +2.0; holding into next month loses | **Lead: paper-trade (rule U1-P in the findings)** |

| U1 vs IBS overlap (`u1_ibs_overlap.py`; IBS app rule at 15:50 2016–26, QQQ closes 2002–26) | IBS long on 16% of U1 days (same as any day); conflicts ~5 days/yr; correlation ≈ 0. IBS still wins on conflict days (+0.54%/day), so never filter IBS. Best: U1 half size, no U1 short while IBS long: £267 vs £221/yr (score 1,184 vs 1,004) last 10 y; £215 vs £182 (745 vs 743) since 2002 | Superseded by the US 500 row below |
| U1 on SPY / IWM (`u1_spy_iwm.py`, `u1_spy_1550.py`; signal unchanged) | U1-P with CFD costs 2002–26: QQQ +2.6%/yr (DD −15.5%, month t 1.9), **SPY +3.7%/yr (DD −11%, t 3.3, 20/25 yrs)**, IWM +4.3%/yr but fading (5.3 → 3.8 → 2.1); correlation 0.84–0.92, split no help. 15:50 last 10 y: S&P +2.6%/yr vs NQ +2.0%. Weak 2023–26 | Move U1 to the US 500 (size: see next row) |
| U1 on US 500 + IBS on US Tech 100 overlap (`u1_ibs_overlap_us500.py`) | Conflict days: long Nasdaq + short S&P still +0.27%/day (10 y), +0.08% (2002–26). Skip U1 shorts while IBS long, full size: £301 vs £221/yr, score 1,438 vs 1,004 (10 y); £267 vs £182, 911 vs 743 (2002–26); beats U1 half on US Tech (1,180 / 745). Stack independently nearly as good | **Paper rule: U1 on US 500 at IBS size, no U1 short while IBS long** |
| BTC SFP+VOL and BB-B + VOL on crypto prop firms (`crypto_prop_sim.py`, `FINDINGS_2026-12-10_crypto_prop.md`) | 30/40 setups lose (0.25–1.5% risk × 4 rule sets, unverified); median 12-month result negative in all 24; best +$179/yr | Don't; own account only |

Don't re-run the six scalps. U1 next step: paper log on US 500.

> **Two views on month-end rebalancing.** §12 (9 Dec, another session) found the same effect: real on the S&P 500, weak on the Nasdaq-100, IBS long on ~19% of its days. It closed it: most of the combined gain sits on days IBS already holds, and on IBS-free days it adds only £130–210/yr per £10k; IBS + month-end Sharpe 1.05 → 1.14 (2013–26). §14 (10 Dec) got the same direction (score 1,004 → 1,438 last 10 y; 743 → 911 since 2002) and kept it as an optional, low-priority paper test on the US 500. Both agree it is small and not for the live lineup now. The user decides whether to paper-trade it.

## 15. ORB E stop rule (10 Dec 2026, `FINDINGS_2026-12-10_orb_stop_rule.md`, `research_2026-12-10_scalping/orb_e_stop_rule.py`)

ORB E 1-MNQ daily P&L, Jul 2013 – Nov 2026 (new 2013–16 Dukascopy data): 2013–19 −$3,160, 2020–26 +$60,886.
Four own-account rules fixed in advance, checked monthly, with paper-tracked restarts: A 12-month P&L < 0, B 6-month
< 0, C drawdown > 1 normal yearly swing (250-day stdev × √250), D A and C. On real history every rule cost money
(always on $57.7k; C $51.9k, best of the four). 10-year bootstrap: if the edge is real, C costs $5.9k (24% false alarm
in 2 years); in a 2013–19 replay it saves $13.2k and cuts the worst-10% loss from −$41.8k to −$15.5k. B flips too often
(78% false alarm). If the edge only halves, every rule costs money. Lucid: evaluation-streak rules are useless (median
longest no-payout streak in 10 years is 16 with a real edge; 2020–26 had 12). **Adopted rule: C for own account and
Lucid; swing ≈ $9,300/MNQ in Dec 2026; status at 30 Nov 2026: on (drawdown $539).**

## 16. Stop rules for IBS and BTC SFP+VOL (10 Dec 2026, `FINDINGS_2026-12-10_stop_rules_ibs_btc.md`)

Same four rules as §15. IBS 15:50, £2,000 a trade, Jul 2013 – Nov 2026: £2,517, 13/14 years up (2026 −£42 is the first
losing year); C and D never fired, A fires on 30 Nov 2026. IBS close-decision ^NDX 1986–2013 (optimistic): lost
1986–92; D was off Nov 1988 – Apr 1993 and beat always-on (£5,339 vs £4,730); C stayed off until 1998. BTC SFP+VOL live
rules on Binance spot 4h, Sep 2017 – Nov 2026: 612 trades, +0.37 R/trade net, every year up; every rule cost money
(one 2018 stop missed the Nov 2018 crash short). Monte Carlo: no rule gains on average even with no edge; they only
trim the worst 10%. D has the fewest false alarms (IBS 10%, BTC 18% in 2 years) and costs 3–5% of 10-year profit.
**Adopted: D for IBS and BTC, C for ORB E. Status 30 Nov 2026: BTC at a new high; IBS on watch (12 months −£17, £131
below peak vs a £197 trigger per £2,000).**

## 17. ORB E prop vs own money (10 Dec 2026, `research_2026-12-10_scalping/prop_vs_own.py`, `prop_vs_own.png`)

Jul 2013 – Nov 2026, one continuous Lucid Flex 50K prop-mode run (2 MNQ, $1,200 eval cap): $39,805 cash (87 evaluations
= $7,656 fees, 30 passes, 44 payouts, $47,462 received); worst cash drawdown −$1,056; 2013–19 −$338, 2020–26 +$40,143.
Own money: 1 MNQ $57,724 (worst DD −$7,164), 2 MNQ $115,452 (worst DD −$14,327); 2013–19 on 2 MNQ −$6,319. Prop keeps
about a third of the 2 MNQ profit (payout caps: $2,000 max, 50% of profit, 5 per account) but its downside is fees only.

## 18. One split for everything: train 2018–22, unseen 2023–26 (`FINDINGS_2026-12-09_train_test_split.md`, `split_2018_2023/`)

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

## 19. Fibs, levels, VWAP, 80% rule, EMA/SMA, indicators, daily patterns on the same split (`FINDINGS_2026-12-09_methods.md`)

| Family (NQ, ES, gold, BTC) | Result 2018–22 → 2023–26 | Verdict |
|---|---|---|
| 13 indicator families (MA cross, price vs MA, MACD, RSI, Stoch, Donchian, Keltner, Supertrend, Ichimoku, ADX, BB, HA), 1h/4h/1D/5m, 364 training picks | Beat circular-shift luck: 101 in training, 19 unseen (≈ chance), 5 both: BTC 4h EMA 5/200 and ADX+EMA50 (trend bet), gold 1h RSI14 reversion (tiny) | Rejected as new signals; BTC EMA trend = existing bet |
| Fib retracements (prior day/week, 0.20–0.80 step 0.02 + exact fibs) | Fib levels = neighbours; all lose after costs in training on ES/gold/BTC | Rejected |
| Daily levels (PDH/PDL/PDC, ON H/L, pivots, Camarilla, week/month H/L and opens, round numbers), fade/break | 88 picks, 0 unseen t > 2; BTC upside breaks t 3.1 → ≤ 1.3 | Rejected |
| VWAP (side, bands, pullback, cross; profile-weighted for NQ/ES) | NQ side-at-noon t 2.2 → −2.0; pullback = shifted VWAP | Rejected |
| 80% rule (TPO, 24 versions/market) | No better than fake VAs | Rejected (again) |
| Daily patterns (NR7/NR4/inside/outside, Williams breakout, 3 down days, Turnaround Tuesday, candles) | BTC NR7 t 3.4 → −0.1; ES 3-down-days beats buy-any-day (IBS effect) | Rejected; nothing beyond IBS |

## 20. Combinations on the same split (`FINDINGS_2026-12-09_combinations.md`)

| Combination type | Result 2018–22 → 2023–26 | Verdict |
|---|---|---|
| Indicator trend × timing, trend × trend, votes (3,168) | Combo beats its better part 19% → 14%; 5 of 72 picks beat luck unseen (≈ chance); survivors: BTC 4h trend vote / SMA100+ADX (trend bet), ES 1h Stoch dip-buy with SMA100 (+3.3%/yr) | Rejected; BTC = existing bet |
| 12 confluence filters × 43 intraday setups, singles and pairs (12,859) | Filters that helped in training helped again 50% (NQ/ES/gold), 71% BTC (daily trend filters); 4 of 80 top picks beat random subsets | Rejected |
| ORB E on high-volatility days (ADR14 > 100-day median) | 0.134%/trade t 2.3 → 0.152% t 2.7 on half the trades; low-vol half ≈ 0 | **Dropped** (section 13: fails under 18 other definitions) |
| Blends of top-10 training rules per market | BTC long-only Sharpe 1.30 → 0.95, DD −25%; NQ/ES/gold no better than random blends | BTC trend only |

## 21. Grid search of every method and combination (`FINDINGS_2026-12-09_grid_search.md`, `split_2018_2023/grid_*.py`)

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

## 22. Prop firm only, re-buying blown accounts (`FINDINGS_2026-12-09_prop.md`, `split_2018_2023/prop_grid.py`, `prop_check.py`)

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

## 23. One 50K funded account: which method? (11 Dec 2026, `FINDINGS_2026-12-11_one_funded_account.md`, `research_2026-12-11_one_funded_account/`)

Lucid Flex 50K model with intraday breaches (worst open loss per trade), sizes picked on 2018–22. Net $/yr, median start:
ORB E 2/2 $4,900 → $6,000 (2023–26 worst start $4,600; 20% of 12-month windows lose); ORB15 3/3 $4,100 → $4,600; the user's
211/205 London ORB (rebuilt, matches TradingView: 1,953 trades +$35.3k vs 1,898 / +$36.1k May 2019 – Nov 2026) 3/2 $3,000 → $2,100,
2/1 $1,500 → $2,100, and at its training-best 4/4 −$570 in 2023–26; event fade can't pass the evaluation. All −$40 to −$740/yr in
2013–17 (fees). One account with several methods: noise; separate accounts add up. **Answer given: ORB E at 2/2.**

## 18. Classic trailing stops on every strategy (12 Dec 2026, `FINDINGS_2026-12-12_trailing_stops.md`, `research_2026-12-09_exits/*_trails.py`)

76 variants not covered by the 9 Dec exits work: chandelier (best price − k × ADR/ATR), close-based ATR ratchet at
other k, % trails, profit-activated and profit-tightened trails. ORB E 0/13 beat E in all of 2013–19 / 2020–23 / 2024–26
(tight trails −$3–11k/yr in 2020–26). London 211/205: 2/10 (no target: +$87 / +$156 / +$2,681 a year, t 1.05, mostly
2026; start at +100, trail 150, no target: t 0.75); keep 211/205. BTC: SFP 3/13 and BB-B 4/13 win on R per trade, but
all hold longer and have worse total R / drawdown in 2022–26; VOL 0/13; tightening to 1 ATR after +2–3R loses on every
leg. IBS 0/10 (trailing instead of the next-day exit cuts 2020–26 profit 55–100%). T3 0/4 (5–20% trails).
**Keep every current exit; don't re-test trailing stops.**

## 19. Trailing stops on losing strategies (12 Dec 2026, `FINDINGS_2026-12-12_trailing_stops_on_losers.md`)

The 10 Dec losing scalps (NQ/BTC round numbers, NQ night fade, BTC weekend gap; 76 settings) re-run with identical
entries and 5 trailing exits (1R trail with target; 0.5/1/2R trail without; +1R-activated 1R trail): 0 of 380
combinations profitable in both halves. Trails often shrink losses; the weekend-gap fade turns 2017–21 positive (+1.06%)
but still loses in 2022–26. Random NQ entries: every trail worse than a plain stop. ORB E rules on the S&P 500 are
positive anyway (+$2.39 / +$17 per MES trade); trails don't improve them. **An exit can't create an edge the entry
doesn't have; don't try trailing stops on losing strategies again.**

## Combination and cross-strategy patterns (23 Dec 2026, `FINDINGS_2026-12-23_best_mix.md`)

204 tests of "does B do better or worse when A is in a trade / last lost / is down over 90 days", plus all 511 equal-money mixes. No pattern strong enough
to trade; ORB E is not worse while IBS holds (£1.31 vs £0.42 a trade, luck 30%). Never filter one strategy by another. Suggested mix: IBS, SFP+VOL, ORB E, T3, wick mix.
**Pitfall:** `research_2026-12-10_scalping/pnl_curves.csv` books IBS and month-end on the 15:50 decision day, one trading day before the money is made. Used as
"IBS is holding" it gave ORB shorts a fake t of 7. Shift those columns by one trading day before any day-by-day comparison.

## Suggested five: worst case, split, wick fading (24 Dec 2026, `FINDINGS_2026-12-24_worst_case_split_wick.md`)

Of £5,000: £1,125 each in IBS, SFP+VOL, ORB E, T3 and £500 in the wick mix cut the worst drop by a third in both halves. At half the backtest edge: 7% losing years, 1-in-20 worst drop −£420
(equal money). 1,001 splits tried; loading the wick catcher won 2023–24 and had the worst drops after. Wick catcher: trades down 58% (deep) from 2023–24 to 2025–26, profit per trade
not clearly changed.
