# Findings, 2–3 Dec 2026: liquidity grabs, confluence and order flow

> **Correction (4 Dec 2026): do not drop the SFP leg on these results.** The weak SFP figures come from a Python rebuild, not the live rules. See [the correction](CORRECTION_2026-12-04_sfp.md).

**Bottom line:** no liquidity-grab, footprint, order-flow, open-interest or order-book setup is worth trading
on BTC or NQ at retail timeframes (15 min – 1 day). About 3,500 variants were tested. Order flow carries a little
information (CVD divergence and OI drops push results in the right direction), but never enough to beat costs.
Using order flow to time entries on existing strategies adds nothing over a plain limit order.

Scripts and result tables: [`research_2026-12_orderflow_bb4h/`](research_2026-12_orderflow_bb4h/README.md).

## Data

- **NQ:** Yahoo `NQ=F` daily 2000–2026 and hourly Jul 2024 – Dec 2026 (continuous contract, roll gaps).
  Dukascopy was rate-limiting (HTTP 429) in this session, so the usual `fetch_data.py` source wasn't used.
- **BTC:** Binance spot 1-minute klines 2018 – Oct 2026 and USDT-M perp 1-minute klines 2020 – Oct 2026.
  Each kline carries the **taker-buy volume**, so delta (aggressive buys − sells) is exact per minute.
  Binance spot 1-second klines 2021 – Oct 2026 (≈ 150 M bars) reduced to hourly footprints (buy/sell volume
  per 5 bp price level). Perp open interest / long-short ratios (5-min, Sep 2020 on) and order-book depth
  snapshots (±0.2–5%, 2023 on).
- **Costs:** BTC 0.12% round trip (taker both sides) unless stated; NQ 0.02% (daily) / 1.6 pt (hourly).

## Method (every test)

- Settings chosen on an early period, judged on a later one (BTC 2018–21 → 2022–26 unless the data starts later).
- Entry at the signal bar's close; stop at the sweep extreme (or a stated ATR buffer); 1R/2R/3R target or time exit.
  Stop and target in the same bar = stop.
- **Random-entry control**: same number of trades, same side, same stop distance, on random bars that pass the
  same filters (300–500 draws).
- **Results in R per trade** (net of costs ÷ stop distance) and CAGR / drawdown **at 1% risk per trade**, one
  position at a time. Lesson learned on 3 Dec: averaging % per trade at equal size hid that tight-stop trades
  lose. The 4h grab + EMA200 setup showed +0.38% a trade but was flat (−0.1%/yr) once sized at 1% risk.

## 1. Plain liquidity grabs (`lg.py`)

A grab = a bar trades through a level and closes back inside it. Levels: prior bar, prior day, 5/20/24/50-bar extremes.

| Market | Periods | Result |
|---|---|---|
| NQ daily, 12 variants | 2000–12 / 2013–26 | Flat to negative in both; best out-of-sample +0.004% a trade |
| NQ 1h, US hours, prior-day high/low | 2024–25 / 2025–26 | **Worse than random**: −0.08% a trade (t −2.8); raids of PDH/PDL kept going |
| NQ 4h, prior 4h candle swept | same | +0.07%/trade, t 2.2, beat 100% of random in-sample → −0.02% out-of-sample |
| BTC 1h / 4h, 24 variants | 2018–21 / 2022–26 | All lose after 0.12%; best gross +0.02–0.08%, below fees |

## 2. Grabs + confluence (`lg2.py`, `lg3.py`, `lg4.py`, `lg5.py`)

8 filters (EMA200 trend, EMA50/200, volume 2×, rejection wick ≥ 60%, RSI(14) extreme, high volatility,
session 07–20 UTC, prior-day level) and all pairs, × 4 exits: ~1,100 combinations.

- BTC 1h: 0% net-positive out-of-sample. NQ daily: 48% (coin flip); picks didn't beat random under the same filters.
- BTC 4h **50-bar grab + EMA200 trend**: +0.38% a trade out-of-sample at equal size, 20–60-bar lookbacks all positive,
  7 of 9 years. **But at 1% risk it was flat** (2018–26 −0.1%/yr, 2022–26 −0.5%/yr; 40-bar +0.8%/yr). All profit came
  from wide-wick grabs (widest quarter +0.58R, tightest −0.17R); risk sizing puts the largest size on the losers.
- 127 of its 135 signals fire within 24 h of an SFP-style signal: it duplicates the SFP leg.
- A bare SFP proxy (20-bar grab + EMA50/200, 1% risk) **lost 35% over 2018–26** (DD 36%). Any edge in the live
  SFP+VOL bot must come from its other rules (VOL leg, ATR trails, volatility sizing), so test the exact Pine rules on 2018–21.

## 3. Order flow (`of.py`, `of_t123.py`, `of_t3b.py`, `of_t4.py`, `of_t5.py`, `of_t67.py`)

| # | Test | Result | Verdict |
|---|---|---|---|
| 1 | Grab + order-flow filters (aggression into the level, recovery delta after the extreme, absorption bar, heavy volume beyond the level, CVD divergence, trend); ~1,000 variants, 4h and 1h | 1h: 0% positive out-of-sample. 4h best: grab20 + trend + CVD divergence, 3R/48: +0.23R (t 1.5), beat 96% of random, **+1.7%/yr, DD 11%** | ❌ |
| 2 | CVD divergence at new 10/20/50-bar extremes vs price-only | All negative; divergence always less negative than price-only (carries information, not enough) | ❌ |
| 3 | Absorption / exhaustion bars (4h, 1h, 15m) | In-sample up to +1.2R (t 3.0) → negative out-of-sample; rank correlation in vs out −0.6 to −0.75 (curve-fit) | ❌ |
| 4a | Footprint stacked imbalances (≥ 3 levels of 3:1 diagonal imbalance), limit entry on the retest within 24 h, 2021–23 / 2024–26 | −0.36R to −0.47R a trade; **worse than random zones** of the same width in both periods | ❌ |
| 4b | Prior-day volume profile POC / VAH / VAL, fade on first touch next day, 2018–21 / 2022–26 | All negative; no better than random levels at the same distance (VAH/VAL worse) | ❌ |
| 5 | Order flow to time entries on grab signals (wait for delta, pullback + delta) | Pullback-only +1.1–1.9 bp out-of-sample (t 2–4); adding delta ≈ +0.5 bp, inconsistent; delta alone ≈ 0 | Only the pullback helps |
| 6 | Open interest (grab + OI drop, liquidation-flush fade, OI-build follow, long/short crowding), 2020-09–22 / 2023–26 | Best 4h grab10 + OI drop ≥ 1–2% + trend: +0.12 to +0.27R, t ≈ 1, ~+2.5–3%/yr. Crowding lost heavily | ❌ |
| 7 | Order-book depth imbalance (±1/2/5%), as a signal and as a grab filter, 2023–24 / 2025–26 | Quintile spreads flip sign between periods; one 25-trade fluke as a filter | ❌ |

## 4. Order flow as the entry for existing strategies (`of_entry.py`, results `of_entry.csv`)

Strategies from `execution/strategies.py` (BB60, SFP, VOL) plus 4h GRAB50 + trend; signals and exits unchanged.
12 entry rules (limit 1 tick / 0.1% for 15 or 60 min; delta confirm; pullback + delta; dip then delta turn;
absorption), each with market fallback and with skip. Perp 1m, 2020–22 / 2023–26, maker 0.02% / taker 0.06%.

| Strategy | Market entry R (in / out) | Best entry rule | Verdict |
|---|---|---|---|
| BB60 | +0.19 / +0.16 (CAGR 22% / 18%) | **Limit 0.1% for 15 min, then market: +0.20 / +0.22 (26%/yr out)**. Absorption-and-skip, best in-sample, fell to +0.01 | Small gain, from a plain limit order |
| VOL | +0.12 / +0.27 | Pullback + delta 60m +0.15 / +0.29 | ±0.02R, noise |
| SFP | +0.09 / **−0.05** | −0.03 to +0.05 | Not rescued |
| GRAB50 + trend | +0.28 / +0.05 | +0.06–0.07 | Not rescued |

- Entry tweaks move results by about 0.01–0.05R. They can't turn a losing signal into a winner.
- Skipping trades that don't confirm usually loses: BB60 out-of-sample dropped from ~18% to 3–13%/yr.
- Waiting 60 min hurts breakouts (BB60 is momentum).
- Conclusion matches the 1 Dec action plan: maker-first entry with market fallback; order flow adds nothing on top.

## What to do with this

- Don't build liquidity-grab, footprint, volume-profile, OI or depth strategies.
- Keep the maker-first entry change for the BTC bot.
- Test the exact "BTC 4h SFP+VOL" Pine rules on 2018–21 BTC: the bare SFP pattern loses on its own.
  **Done 9 Dec** ([FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md)): with the live rules SFP made +0.28R on
  2017–19 and +0.30R on 2020–22, about the same as random entries with the same trend filter and exits.
- NQ footprint data (CME, paid) isn't worth buying given the BTC results.
