# Findings, 30 Nov 2026: deeper search for small-trade edges on BTC

Follow-up to [FINDINGS_2026-11-30_execution.md](FINDINGS_2026-11-30_execution.md). Same data (Binance BTCUSDT
perpetual: every trade Dec 2022 – Oct 2026 as 1-second bars, 1-minute bars Jan 2020 – Oct 2026, funding,
spot 1-hour) plus **Phemex BTCUSDT perpetual 1-minute bars, Jan 2023 – Oct 2026** from its public API.
Method throughout: pick on 2023–24, check on 2025–26; where possible, a third untouched period (2020–22).

## Summary

| Idea | Script | Result |
|---|---|---|
| Cash-and-carry (long spot, short perp, collect funding) | `carry.py` | Real but now below cash rates: 9.1% (2024) → 3.8% (2025) → 2.0% (2026 so far) on capital. Funding filters don't help. **Not worth it now.** |
| Price around funding settlements | `intraday_effects.py` A | With funding > 1 bp, price falls ~4 bp in the 10 min before settlement (2023–24). Smaller than costs; no such funding in 2025–26. **No.** |
| Order-flow imbalance (taker-buy share) | `intraday_effects.py` C | Tiny reversal, < 0.5 bp. **No.** |
| Hour of day | `intraday_effects.py` D | Best 4 hours in 2023–24: +4.3 bp/h, t = 4.2. **Same hours in 2025–26: −0.4 bp/h.** Correlation between periods 0.14. **Pure luck: a textbook warning.** |
| Fading a 1-min liquidation move at its close | `intraday_effects.py` B | +3–4 bp in the next minute after 8σ moves, t 2–3 in both periods, but smaller than costs. Led to the wick catcher. |
| Bar-close bot flow | `bar_close_flow.py` | Real: volume 1.6–2× in the minute after hourly/4h closes, price moves 1–3 bp in the breakout direction within 5–30 s (t 5–23), fading and shrinking each year. **Too small to trade; it's a hidden cost of entering at the bar close** (another reason for maker entries). |
| Phemex vs Binance price gap | `phemex_vs_binance.py` | 99% of minutes within ±6 bp; > 10 bp in 0.5% of minutes. Below 4-leg costs. **No.** |
| Phemex lagging Binance | `phemex_vs_binance.py` | Next-minute correlation 0.035. **No** (at retail speed). |
| **Wick catcher: resting buy 1–2% below the last minute's close** | `wick_catcher.py`, `wick_check.py`, `wick_risk.py` | **Positive in 2020–22, 2023–24, 2025–26 and on Phemex.** Small, lumpy, with crash-day tail risk. **The one candidate.** |

## The wick catcher

**Rule:** every minute, keep one post-only buy limit at (previous 1-minute close) × (1 − d), d = 1–2%.
When it fills, sell at market h minutes later (h = 5–60). No stop. One position at a time.
Fees: 0.01% maker in + 0.06% taker out. Fill only counts if price trades 1 tick through the limit.

Why it might be real: liquidation cascades push the price through thin books for seconds; whoever has
resting bids there is paid to provide liquidity when forced sellers need it. That's a structural reason, not a pattern.

**Net bp per trade (Binance), picked on 2023–24:**

| d / exit | 2020–22 (never seen) | 2023–24 | 2025–26 | Fills/yr 2025–26 | Years positive (of 7) |
|---|---|---|---|---|---|
| 1.0% / 15 min | +5.4 | +17.9 | +20.4 | 30 | 5 |
| 1.5% / 15 min | +16.2 | +61.0 | +23.4 | 10 | 6 |
| 1.5% / 60 min | +32.4 | +62.4 | +22.7 | 9 | 6 |
| 2.0% / 15 min | +26.6 | +74.7 | +90.4 | 3 | 7 |

- **Neighbourhood:** 54 of 216 variants are positive in all three periods; the buy side at 1–3% / 24σ is
  positive almost everywhere. **Sell side (resting sells above) loses in 2020–24**: up-spikes keep going,
  down-spikes snap back.
- **Phemex's own bars, 2023–26:** 1% / 15 min +18.6 bp (t 2.2), 1.5% / 15 min +33.1 (t 1.8), 2% / 15 min
  +81.0 (t 3.2), almost the same as Binance. 80–90% of Phemex's wicks are also on Binance; Phemex trades
  130–240 BTC in those minutes, ample for small orders.
- **Fills check (1-second data, 1.5%, 81 fills 2023–26):** all confirmed. Price went on average 50 bp past
  the limit (median 30), and exiting exactly 15 min after the fill second gives +49.7 bp vs +51.0 in the
  1-minute model. Requiring 20 bp beyond the limit still leaves +32 bp.

**The weaknesses:**

1. **Lumpy.** Without each period's 3 best trades, 2025–26 turns negative for most settings, and 2020–22
   shrinks to +4…+23 bp. A few big wicks are most of the profit.
2. **Getting rarer.** 1.5% fills: 162 (2020), 105 (2021), 49, 30, 32, 15 (2025), 3 (2026 to Oct).
3. **Tail risk.** Worst single trades −12% to −17% (12 Mar 2020, 19 May 2021). Max drawdown ≈ 26–44 × a
   trade's notional in bp terms (e.g. −26% to −44% of one trade's notional).
4. **Stops and cooldowns make it worse** (`wick_risk.py`): a 3–5% stop sells into the cascade before the
   bounce (1.5% / 15 min: +23.5 → −2.2 / +6.0 bp); a 2–6 h cooldown after a fill drops the deeper, better
   fills (+23.5 → +6.6 / +6.3). **Risk has to be controlled by size, not stops.**

**What it's worth:** at 1.5% / 15 min, 2023–26 averaged ~25 fills/yr × ~+40 bp ≈ **10% of one trade's notional a year**.
On $5k per trade: ~$500/yr, worst trade ≈ −$600–850, drawdown ≈ −$1.3–2.2k. At the 2025–26 rate it's nearer
$150–300/yr. Capacity on Phemex is far above that size.

## Recommendation

1. **Wick catcher: forward-test it at a size where one −15% trade doesn't matter** (e.g. $1–2k per trade),
   on Phemex, as an add-on to the existing bot: 1.5% below, exit after 15 min, post-only, no stop, refresh
   every minute. Log every fill. Expect long quiet spells (0–3 fills a month) and judge it after ~30 fills,
   not after a month. A 1% version trades ~3× as often for ~+15–20 bp, which gives a faster read.
2. **Don't run** carry, hour-of-day, funding-settlement, order-flow, cross-exchange or bar-close-flow ideas.
3. The bar-close result supports the maker-entry change from the execution findings: entering at the close
   pays the 1–3 bp of crowd flow on top of the taker fee.
