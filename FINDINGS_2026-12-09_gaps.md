# Closing the open gaps (9 Dec 2026)

Every open item in `HANDOFF_2026-12-04.md`, the "What to do with this" list in
`FINDINGS_2026-12-03_liquidity_orderflow.md`, the "Not done" list in `FINDINGS_2026-12-08_80pct_tradingview_check.md`
and the doc gaps (README, skill), checked one by one. Scripts, data and outputs: [`research_2026-12-09_gaps/`](research_2026-12-09_gaps/README.md).

## Verdict

| Gap | Status now |
|---|---|
| 1. Check the real SFP leg (TradingView trades with signal names) | **Closed, in the repo.** A rebuild with the live rules matches 262 of the 298 TradingView trades and labels **161 of them SFP**, the same count as the 4 Dec correction. They made **+$3,665**, positive every year 2023–26. Keep SFP in the bot. **But** random entries with the same trend filter and stop did as well: the profit comes from trend-following, not the SFP trigger. |
| 1b. Test the exact SFP rules on older BTC (liquidity findings) | **Closed.** Live-rules SFP is positive on untouched 2017–19 spot (+0.28R, t 1.1) and 2020–22 perp (+0.30R, t 1.9), and every nearby setting is positive |
| 2. Pine script for BB-B + VOL, compared with Python | **Script written: `btc_bbb_vol.pine`**, with a Python twin (`bbb_vol_4h.py`) that uses the same 4h rules and gives the numbers TradingView should reproduce. **Not yet compiled in TradingView**: run `research_2026-12-09_gaps/LOCAL_CLAUDE_TV_CHECK_PROMPT.md` |
| 3a. Minimum order size for half-size shorts | **Answered.** At $1,000, 20% of VOL shorts (38% in 2025–26) need less than 0.001 BTC and get skipped, and rounding trims the rest by about a quarter. At **$2,000 or more nothing is skipped** |
| 3b. Forward test 1–2 months | **Open, your decision.** Pass mark written below, before the test, as the correction asks |
| 4. Merge to main | **Closed** (8 Dec). Branch `ccr-1177ec3b-z5h09d` (Lucid automation, 1 Dec), the last one unmerged, is now merged into this work |
| New: the reference bot uses the rebuild trailing stop | **Found and flagged.** `execution/bot/sfp_vol_bot.py` trails from the highest high, has no close-vs-EMA200 condition and uses a simple-average ATR. Those are the rebuild rules that make SFP look like 0R. Don't swap it in for the live bot without changing that. **Fixed later on 9 Dec** (section 6) |
| 80% rule "Not done" list (8 Dec) | **Closed** (later on 9 Dec, in `FINDINGS_2026-12-08_80pct_tradingview_check.md`). Python and TradingView agree trade by trade (P&L correlation 0.90–0.96 on matched days); the holiday list is exact; TradingView data was not back-adjusted; the early-close rule changes one trade a run. No edge |
| Later on 9 Dec: reference bot to the live rules | **Done** (section 6). Close vs EMA200, Wilder ATR, stop ratcheted at 4h closes only; signals match the live-rules rebuild on 16,946 of 16,948 checks; 34 bot tests pass |
| Later on 9 Dec: SFP 5 bp pull-back filter on the live rules | **Rejected** (section 7). Skipping unfilled signals loses 0.3–2.5R a year in all three periods; the skipped trades were winners. Only the maker-fee saving of "limit, then market" survives, which the maker-entry module already gives |
| Docs: README, skill, handoff, correction | **Updated** (README start-here table, 4 strategies in use, skill results for 7–9 Dec, open-items list) |

## 1. The SFP leg, checked inside the repo (`sfp_vol_live.py`)

The 4 Dec correction's TradingView figures had no scripts or raw output in this repo. Here they are rebuilt from
public Phemex 4h data (`fetch_phemex_4h.py`) and matched to the TradingView export `sfp_vol_trades.csv`
(298 trades, exit date and P&L only) by exit date (±1 day) and P&L.

| Rules ($10k, 0.5% risk per leg, 0.06% fee) | SFP trades | SFP avg R | VOL trades | VOL avg R | Matched to TradingView | F1 |
|---|---|---|---|---|---|---|
| **Live: close > EMA200, stop ratcheted to close − k·ATR at each 4h close** | 168 | **+0.375** | 110 | +0.577 | **262 / 298** | **0.91** |
| Live trail, no EMA200 condition | 243 | +0.218 | 111 | +0.589 | 271 / 298 | 0.83 |
| Rebuild trail (from highest high), with EMA200 | 177 | +0.057 | 131 | +0.198 | 230 / 298 | 0.76 |
| **4 Dec rebuild: highest-high trail, no EMA200** | 261 | **+0.028** | 132 | +0.213 | 241 / 298 | 0.70 |

F1 counts both missed TradingView trades and extra rebuilt ones. ATR is TradingView's `ta.atr` (Wilder average); a
simple average matched worse (217 vs 255 trades). This reproduces both sides of the correction: 259 rebuild SFP
trades at about 0R there, 261 at +0.03R here.

**The TradingView trades split by leg** (labels from the best match, `sfp_vol_trades_labelled.csv`):

| Leg | Trades | P&L | Per trade | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| SFP | 161 | +$3,665 | +$22.8 (≈ +0.45R) | +$397 | +$726 | +$941 | +$1,601 |
| VOL | 101 | +$4,673 | +$46.3 | +$1,173 | +$1,426 | +$390 | +$1,727 |
| Not matched | 36 | −$367 | −$10.2 | | | | |

**Robustness of the live SFP rules** (`sfp_oos.py`; R per trade before fees, which cost about 0.03–0.06R):

| Period | Trades | Avg R | t | Years positive | Random entries, same trend filter and exits: avg R | Share of random sets as good |
|---|---|---|---|---|---|---|
| Binance spot Aug 2017 – Dec 2019 (untouched) | 88 | +0.279 | 1.12 | 3/3 | +0.443 | 86% |
| Binance perp 2020 – Nov 2022 | 115 | +0.304 | 1.91 | 2/3 | +0.215 | 20% |
| Binance perp Dec 2022 – Nov 2026 | 169 | +0.376 | 2.31 | 5/5 | +0.263 | 12% |
| Phemex Dec 2022 – Nov 2026 (in-sample) | 168 | +0.375 | 2.30 | 5/5 | +0.250 | 8% |

All 9 nearby settings (lookback 15/20/25 × stop 1.5/2.0/2.5 ATR) are positive in every period (+0.13 to +0.44R).
The 4 Dec rebuild rules make +0.10, +0.06, −0.00 and +0.03R over the same four periods.

**What it means.** Keep the SFP leg; the 4 Dec advice to drop it was wrong. The SFP trigger doesn't beat a random
entry in the same trend state on any period by a convincing margin. On the untouched period random entries did
better. What makes money is the EMA trend filter plus a loose stop that ratchets on 4h closes, which is
trend-following. That agrees with the skill's earlier note that the SFP/VOL triggers matched random entries. It also
explains why the exit rule matters so much: trailing from the highest high cuts the trend trades short.

**The reference bot** (fixed later the same day: see section 6). `execution/bot/sfp_vol_bot.py` followed the rebuild (highest-high trail every minute, no
close-vs-EMA200 condition, simple-average ATR). It was written for the maker-entry and stop-handling work, and those
parts are fine. But it is not a copy of the live strategy. Your live bot's code isn't in the repo, so check which
trail it uses: in the Phemex history, a live-rules stop only moves after a 4h close, by close − 2 × ATR (SFP) or
close − 2.5 × ATR (VOL).

## 2. BB-B + VOL in Pine (`btc_bbb_vol.pine`, `bbb_vol_4h.py`)

The script runs both legs on one TradingView strategy: BB-B as in the 4 Dec research, and VOL with the live rules
(trail input switches to the rebuild's highest-high trail). It uses 0.75% risk on longs and 0.375% on shorts, the
3× leverage cap, quantity rounded down to 0.001 BTC, and a 0.06% fee. Two simplifications, both modelled
identically in the Python twin:

- entries are market orders at the next 4h open (the research used a 0.1% limit for 15 minutes, worth roughly
  +0.03% a trade);
- a signal is skipped if the other leg is open the other way, because TradingView can't hold a long and a short at
  once. Both legs follow the EMA200, so this happened twice in six years.

**What TradingView should show** ($1,000, compounding; worst drawdown on closed trades, so expect more marked to market):

| Chart, dates | VOL trail | End | Per year | Worst DD | BB-B | VOL |
|---|---|---|---|---|---|---|
| PHEMEX:BTCUSDT.P, 12 Dec 2022 – 21 Nov 2026 | close (live) | $3,233 | 34.6% | 7.4% | 140 trades, +0.96R | 108, +0.58R |
| PHEMEX:BTCUSDT.P, same | highest high | $2,671 | 28.3% | 7.0% | 140, +0.96R | 130, +0.21R |
| BINANCE:BTCUSDT.P, Sep 2020 – Oct 2026 | close (live) | $3,886 | 24.6% | 7.2% | 215, +0.77R | 186, +0.36R |
| BINANCE:BTCUSDT.P, same | highest high | $3,218 | 20.9% | 6.7% | 215, +0.77R | 223, +0.15R |

The 4 Dec research on 1-minute data with the rebuild VOL leg had $1,000 → $3,835 (24%/yr) for Sep 2020 – Oct 2026;
the 4h twin with the same VOL trail gives $3,218. That gap is about what the market entries and 4h-only stops should
cost. By year (Binance, live VOL): BB-B +$120, +62, +16, +764, +368, +13, +677 (2020–26); VOL +11, −18, +16, +298,
+299, +165, +98. Two-thirds of the profit came in 2023 and 2026, as the 4 Dec caveats warned.

Trade lists for a one-by-one match: `bbb_vol_4h_trades_phemex.csv`, `bbb_vol_4h_trades_binance.csv`.

## 3. Minimum order size for half-size shorts

Quantity each short needs at 0.375% risk, against a 0.001 BTC minimum and step (Phemex and Binance BTCUSDT perps),
Binance perp signals Sep 2020 – Oct 2026 (2025–26 alone in brackets, BTC near $100k):

| Account | BB-B shorts below 0.001 | VOL shorts below 0.001 | Median size cut by rounding (BB-B / VOL) |
|---|---|---|---|
| $500 | 24% (37%) | 70% (99%) | 23% / all |
| $1,000 | 0% (0%) | 20% (38%) | 12% / 24% (19% / 37%) |
| $2,000 | 0% | 0% | 8% / 14% (11% / 23%) |
| $5,000 | 0% | 0% | 3% / 6% |

So half-size shorts work at $2,000 or more. At $1,000, either accept that some VOL shorts are skipped (the script
counts them on the chart), or trade shorts at 0.001 BTC, which means up to twice the intended risk. Binance may also
have a minimum order value per order; check the contract's trading rules before using it.

## 4. Forward test: rules and pass mark, written before it starts

- **What:** `btc_bbb_vol.pine` on PHEMEX:BTCUSDT.P 4h, alerts on, trading a separate Phemex sub-account (or hedge mode)
  next to the live SFP+VOL bot. Use 0.25% risk on longs and 0.125% on shorts, or paper if the account is under $2,000.
- **How long:** 2 months or 12 trades, whichever is later.
- **Pass:** every TradingView signal shows up as an order (no missed or extra trades); average entry within 0.1% of
  the signal-bar close; every stop in place within one minute of the fill and moved only at 4h closes; fees match
  0.06% or better. **This is an execution test, not a profit test**: 12 trades say almost nothing about the edge
  (BB-B makes ~35 a year and went sideways for two years in the backtest).
- **After passing:** move to 0.5% / 0.25%; review after 6 months or 20+ trades as in the 4 Dec plan (in line → full
  size; negative over 6 months → stop).

## 5. What is still open, and why

- **TradingView compile and run of `btc_bbb_vol.pine`.** It can't be run from a cloud session. The prompt for a
  local Claude in your browser is in the research folder.
- **The forward test** (section 4): needs your decision and account.
- **Which trailing rule the live Phemex bot uses** (section 1): needs a look at its code or its stop history.
- ~~The 80% rule check's "Not done" items~~: closed later on 9 Dec (see the 8 Dec findings file).
- **Lost 1 Dec scripts.** Superseded rather than re-created: `sfp_vol.py` / `sfp_checks.py` → `sfp_vol_live.py` and
  `sfp_oos.py` here; `ibs_timing.py` → `ibs-trader/` (15:50 backtester); `multicoin.py` → `altcoins/`;
  `combo_size.py` → the sizing table in `FINDINGS_2026-12-06_cfd_idle_capital.md`. The Polymarket scripts aren't
  re-created (rejected, and its data hosts may be removed from the environment).

## 6. Reference bot switched to the live rules (later on 9 Dec)

`execution/bot/sfp_vol_bot.py` now uses the live TradingView rules from section 1. The order handling (maker entry,
stop placed before the old one is cancelled, watchdog, retries) is unchanged.

| Rule | Before | Now |
|---|---|---|
| Trend | EMA50 vs EMA200 only (shorts whenever not up) | EMA50 vs EMA200 **and** close vs EMA200, both sides |
| ATR | Simple 14-bar average | Wilder (TradingView `ta.atr`) |
| Stop | Trailed every minute from the highest high since entry | Entry −/+ k × ATR, then **at each 4h close** moved to close −/+ k × ATR if tighter; never between closes |
| A stop move that fails | Retried at the next minute's trail | Retried every minute until it goes through (the stop to aim for is kept in the state) |

**Checks.** On Phemex 4h bars Dec 2022 – Nov 2026, the bot's signals (from a 500-bar window, as live) match
`sfp_vol_live.py` on 16,946 of 16,948 bar-and-leg checks. The 2 misses are borderline bars where the shorter window
moves the EMA200 slightly. The bot tests went from 13 to 19 and all 34 bot tests pass (`test_sfp_vol_bot.py`,
`test_maker_entry.py`). The new tests cover the ratchet (tighten only, k per half, short side), no moves between
closes, retries after a failed move, Wilder ATR, and no long when the close is below the EMA200.
This doesn't touch your live bot. It is still a reference: check your own bot's stop rule (section 1).

## 7. SFP 5 bp pull-back filter on the live rules (`sfp_pullback.py`)

The 30 Nov execution replay (old rebuild rules) found that taking SFP only after a 5 bp pull-back within 5 minutes
added about +0.2% a trade. Here it is on the live SFP rules with 1-minute Binance data (`fetch_binance_1m.py`).
- **The filter:** a post-only limit 5 bp (plus 1 tick) better than the signal close. It counts as filled once a
  1-minute bar trades 1 tick through it. If it isn't filled within 5 minutes, the trade is skipped.
- **Fees:** 0.01% maker on a filled limit, 0.06% taker otherwise.
- **The base** reproduces `sfp_vol_live.py` exactly (284 trades, same R).

**Verdict: don't add it.** It makes less in total in all three periods. The trades it skips are not the bad ones.

| Period | Base: trades, net R/trade, R/yr | Filter (skip if not filled): trades, R/trade, R/yr | Change R/yr | Net R of skipped trades | Luck p |
|---|---|---|---|---|---|
| Spot 2017–19 (untouched) | 88, +0.25, 9.1 | 71, +0.30, 8.8 | **−0.3** | +0.23 | 0.60 |
| Perp 2020–22 | 115, +0.28, 10.9 | 98, +0.26, 8.6 | **−2.2** | +1.19 | 0.99 |
| Perp 2022–26 (rules built on) | 169, +0.33, 13.9 | 128, +0.35, 11.4 | **−2.5** | +0.42 | 0.66 |

The luck p is the share of random subsets of the base trades, of the same size, that do as well as the kept trades.
None of the three is close to 0.05.

- **Skipping costs more than the better price saves.** The skipped trades were winners on average in every period.
  In the old rebuild they were losers (−0.3 to −0.6% gross), which is where the +0.2% came from. On the live rules that
  selection doesn't exist.
- **Other skip settings** (0–10 bp, 1–60 minutes; 16 in all): 5 and 10 bp lose in all three periods at 1–15 minutes. At 60 minutes they gain
  only in 2022–26. Only the 1-tick limit (0 bp) is positive in all three, at 3 of 4 windows. It skips just 3–10 trades per
  period, and its luck p is 0.25–0.75: chance.
- **"Limit first, then market" (never skip)** is positive in all three periods at 15 of 16 settings (+0.1 to
  +1.0R a year). With the taker fee charged on fills as well, the main setting is −0.1, +0.2 and +0.0R a year. So the
  gain is the maker fee saving, not a better signal. That is the maker-first entry already in
  `execution/bot/maker_entry.py` (1 tick, 60 s, then market): +0.3, +0.3 and +0.7R a year here. At 1% risk on $10k
  that is about $30–70 a year, in line with the 30 Nov estimate.
- 32 skip/chase settings were run. 18 pass all three periods, but every pass is a chase setting whose gain is the
  fee saving.

## Caveats

- The rebuild matches 262 of 298 trades, not all. 36 TradingView trades (−$367 in total) didn't match. The leg
  labels are the most likely ones, not TradingView's own; an export with signal names would make them certain.
- The live rules were inferred from the correction and STRATEGIES.md, then confirmed by the match. The live Pine
  script itself isn't in the repo.
- 2017–19 is Binance spot (no funding); fees aren't in the R columns of the robustness table.
- About 40 variants were run here: 4 rule variants × 2 ATR types for the match, 9 settings × 4 periods, 4 twin runs.
- `btc_bbb_vol.pine` hasn't been compiled. Pine versions differ in small ways, so send any error message back
  rather than editing the logic.
