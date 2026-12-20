# PREREG: limit (maker-first) entries on the NQ strategies (gap 8), written 2026-12-08 before any result

Question: does replacing the market / stop-market entry with a resting limit order (with or without a market
fallback) raise net $ per trade on (a) preset E, (b) the user's own London breakout, (c) IBS-both?
Prior: on the BTC bot, post-only 1 tick better + market after 60 s gave +0.02-0.05%/trade; skipping unfilled
trades LOST 0.07-0.08%/trade because missed trades were the winners (ACTION_PLAN_2026-12-01.md).

## Data and windows
- Dukascopy USATECHIDXUSD 1-minute bid bars (Nasdaq-100 CFD, stand-in for NQ), local read-only copies in
  `~/work/nq-es-edge-search/data/idx/`. Spike filter: a high/low more than 1% from the rolling 11-bar median
  close is clipped to max/min(open, close). IBS signals from Yahoo cash NDX/SPX daily (`data/adaptive/`).
- **Design:** 2020-01-01 .. 2022-12-31. **Validation:** V1 2014-01-01 .. 2019-12-31 (older era) and
  V2 2023-01-01 .. 2023-12-31. 2013 is used only for ADR warm-up.
- **Not read: 2024-01-01 onward.** The quant-edge-lab NQ test window (dates unrecorded, probably from ~Apr 2024)
  is listed as untouched, so this study stops at validation. No pickle for 2024+ is loaded.

## Fill and cost model (MNQ, $2/pt, tick 0.25)
- Commission $0.62 per side. Market and stop orders: 1 tick adverse slippage; a stop gapped through fills at
  the worse of level and bar open.
- **Limit orders: fill at the limit price only if a later bar trades THROUGH it by >= 1 tick** (buy: low <=
  L - 0.25; sell: high >= L + 0.25). Fill checks start at the first bar that begins after the order is
  placed; no intrabar ordering is assumed. 1-minute bars cannot show queue position; this is the conservative
  proxy. Sensitivity: trade-through 4 ticks (1 pt) and fallback slippage 2 ticks.
- Exits are identical for all variants of a strategy (same rule, same costs), so only the entry differs.

## Strategies (baseline = how it is traded now)
- **(a) Preset E:** range 07:30-08:30 London; buy-stop at range high / sell-stop at range low from 08:30
  London to 15:55 NY, first fill only; stop-loss = range level -/+ 1 x ADR14 (mean high-low of the 14 prior
  Globex days, 18:00-17:00 NY); no TP; exit at 15:55 NY (open of the 15:55 bar, 1 tick slippage).
  Both sides in one bar: the side nearer the bar open is taken (flagged).
- **(b) User's London breakout:** range 07:30-08:20 London; first 5-minute bar (London clock, starting
  08:20, until 17:00 London) closing outside the range; baseline = market at the next 1-minute open + 1 tick;
  SL 211 / TP 205 pts from the fill (TP is a limit: needs trade-through 1 tick; SL first if both in one bar);
  flat at 16:00 NY (close of the 15:59 bar, 1 tick).
- **(c) IBS-both:** NDX IBS < 0.20 and SPX IBS < 0.20 (cash daily) -> long at the close; exit at the close of
  the first day with NDX IBS > 0.80 or the 5th day; no overlap. Baseline entry = close of the 15:59 NY bar + 1
  tick; exit = close of the 15:59 bar - 1 tick. Days without a 15:59 bar (half days) are dropped for all.

## Limit variants (fixed grid)
- (a) When the stop would trigger (bar t), rest a limit at range level -/+ k ticks (k = 0, 2, 4, 8; "better"
  = lower for a buy), checks from bar t+1. Fallback after T = 1, 5, 15 bars (market at that bar's close + 1
  tick) or SKIP (limit rests until 15:55 NY, then the day is lost). SL level unchanged. 16 variants.
- (b) At the signal 5m close R, rest a limit at R -/+ k ticks (k = 0, 2, 4, 8) or at the range level
  (retest); checks from the next 1m bar; fallback T = 1, 5, 15 bars or SKIP (rest to 15:55 NY). SL/TP from the
  actual fill. 20 variants.
- (c) At 15:59 NY rest a buy limit at R - k ticks, R = close of the 15:58 bar (k = 0, 2, 4, 8, 16); window to
  16:00 (one bar), 16:05 or 16:15 (data end ~16:14); fallback = market at the window's last close + 1 tick,
  or SKIP (rest to 16:15). Exit unchanged. 20 variants.

## Measures (per variant, per window)
Trades, fill rate, fallback rate, skipped count; mean net $/trade per MNQ for baseline and variant; paired
difference per baseline trade (missed trades count as 0 for the variant) with t; missed-winner effect =
baseline P&L of the unfilled trades vs the filled ones; adverse selection = fallback price vs limit price.

## Primary and selection
- **Primary (no selection), BTC analogue:** limit at the level/reference (k = 0) with fallback after 1 bar
  (a: k0 T1; b: k0 T1; c: k0 window 16:00 with fallback at the close).
- **Secondary:** the never-skip variant with the best design mean difference, validated once. Skip variants
  are reported but adopted only if they also pass.
- **Gate (adopt):** validation pooled (V1+V2) paired mean diff > 0 with one-sided p <= 0.05, >= 50% of the design
  effect, and positive in V1 and in V2 separately. **Don't:** design or validation diff <= 0.
  **Inconclusive:** otherwise. Practical note: under ~$1/trade per MNQ (2 ticks) is not worth the extra
  order handling, whatever the p-value.

## Diagnostic
CFD vs real NQ futures: median 5-minute bar range in 2022-2023 London/NY hours from `nq5m_fut.cv` (back-
adjusted; only ranges are compared) vs the CFD, to show whether the CFD is smoother (which would understate
limit fills).
