# Findings, 30 Nov 2026: maker vs taker entries for the BTC strategies

Question: can the BTC strategies keep more of their edge by entering with a resting (maker) limit order
instead of a market (taker) order? Phemex base-tier fees are 0.01% maker vs 0.06% taker, so the most a
maker entry can save is 0.05% a trade. The real question is how much of that is lost to adverse selection
(a resting order fills more often on the trades that go wrong) and to missed fills.

- **Data:** Binance BTCUSDT perpetual, every trade Dec 2022 – Oct 2026 (aggTrades, ~2 billion), reduced to
  1-second low/high/close bars; 1-minute klines and funding history from Jun 2022.
- **Strategies (rebuilt from the written rules, `strategies.py`):** BB60 (60-min Bollinger 20/3 breakout,
  `FINDINGS_bollinger.md`), and the two halves of "BTC 4h SFP+VOL" (STRATEGIES.md). The bot's code isn't
  in the repo, so SFP/VOL is an approximation: 108 trades/yr vs 75 in the TradingView export, and the SFP
  half is weaker than the TradingView version. Execution effects carry over; absolute P&L doesn't.
- **Exits** are stops, trails and time exits, i.e. taker in every variant (99% of exits are stops).
  Only the entry changes.
- **Method:** order goes in at the signal bar close (price P0). Taker = next 1-second print + half a 1-tick
  spread. Maker = post-only limit 1 tick better than P0 (+ optional offset), filled **only once a trade
  prints at least 1 tick through the limit** (so queue position can't flatter it; a stricter "2 bp
  through" rule was also run). Unfilled after the timeout → cancel or chase with a market order.
  60 variants per strategy; settings picked on 2023–24 and checked on 2025–26.
- **Scripts:** `fetch_perp_1s.py`, `fetch_perp_1m.py`, `strategies.py`, `maker_vs_taker.py`
  (table: `maker_vs_taker_results.csv`), `funding_cost.py`.

## 1. TradingView fills are realistic on Binance

Taker slippage from the signal close to the fill is 1 bp on BB60 and ~0 on SFP/VOL. The TradingView
backtest (fill at the next 1-minute open) is within 0.01% a trade of a real market order. On Phemex the
book is thinner, so this is a lower bound there.

## 2. Maker entry with a market-order fallback: a small, consistent gain

**Rule: post 1 tick better than the last price at the bar close; if not filled in 60–300 s, send a market order.**

| Gain vs a market order, % per trade (Phemex 0.01 / 0.06) | 2023–24 | 2025–26 | Fill rate |
|---|---|---|---|
| BB60, 60 s / 300 s | +0.017 / +0.024 | +0.020 / +0.023 | 74% / 88% |
| SFP, 60 s / 300 s | +0.043 / +0.048 | +0.035 / +0.033 | 92% / 96% |
| VOL, 60 s / 300 s | +0.017 / +0.021 | +0.037 / +0.038 | 74% / 85% |

- Positive in all 12 strategy × period × timeout cells. Most fills come within 3–4 seconds.
- **Adverse selection is real: it costs about 0.02–0.03% a trade.** Filled trades are worse than missed
  ones (BB60 2023–24: filled +0.17% gross vs missed +0.57%), so out of the 0.05% fee saving, about 0.02–0.04% is kept.
- **The gain depends on the fee gap.** At Binance VIP0 (0.02/0.05, a 0.03% gap) it falls to +0.002–0.028%,
  near zero for BB60. At 0.00/0.04 it is +0.01–0.04%. Rule of thumb: gain ≈ fee gap − 0.025%.
- **Stricter fill rule (2 bp through):** gains shrink to −0.01…+0.03%. The truth is likely between the two rules.

## 3. What doesn't work

- **Cancel instead of chase** (skip the trade if not filled): BB60 −0.07% and SFP −0.08% a trade in 2023–24,
  because the missed trades are the best ones. Its 2025–26 numbers (SFP +0.15%) don't hold in both periods.
  **Always fall back to a market order.**
- **Deeper limits (5–40 bp) with long waits:** the best of these on 2023–24 lost most of their gain on
  2025–26 (BB60 40 bp, 1 h: +0.036 → −0.028). They are entry-timing changes, not execution.
- **One exception to re-test as a signal rule, not execution:** SFP entering only after a 5 bp pull-back
  within 5 minutes (cancel otherwise) beat a market order by +0.26% (2023–24) and +0.22% (2025–26). That's
  a filter on SFP signals, so it needs its own test on the real TradingView SFP rules before use.
  **Tested 9 Dec 2026: rejected** on the live rules (`../FINDINGS_2026-12-09_gaps.md`, section 7).

## 4. What it's worth in dollars

- **SFP+VOL bot, $10k account, 1% risk:** stops are 2–2.5 × the 4h ATR (~1.2% in 2025–26), so a trade is
  only about $3.3–4.2k notional. Gain ≈ 0.035% × ~$3.7k × 75 trades ≈ **$100 a year, about 5% on top of
  the ~$2k/yr backtest.** It scales with account size. (My earlier estimate of ~$1.5k/yr assumed a $20k
  position; at 1% risk the positions are much smaller.)
- **BB60 at the findings' $50k position:** +0.02% × $50k × ~130 trades ≈ **$1.3–1.5k a year**, about a fifth
  of its 2025–26 edge. It doesn't rescue it: in this rebuild BB60 nets −0.04% a trade in 2025–26 with a
  market order and −0.01% with a maker entry.

## 5. Funding (`funding_cost.py`)

Funding costs 0.002% a trade on BB60 (10 h median hold) and ~0.02% on SFP/VOL (33–43 h): longs pay
0.02–0.13%, shorts receive 0.02–0.04%. That's the same size as the maker gain, but it comes with the
signal, so there's nothing to optimize. By-product: in this rebuild, BB60's shorts have zero edge
(−0.003% gross vs +0.40% for longs).

## Recommendation

1. **For the Phemex bot: change entries to post-only at best bid/ask, with a market-order fallback after
   60 s** (300 s is no better). Small but positive in every test. Keep stops as stop-market orders.
2. **Measure it live:** log signal price, order price, fill price/time and fee for every order. Phemex's
   book differs from Binance's, and 30–50 live trades will show whether the ~0.035% holds there.
3. **Fee tier matters more than order tactics:** every 0.01% of fee gap is worth about as much as the whole
   adverse-selection cost. If the bot ever moves exchange, check the maker/taker gap first.
4. Don't build anything on the "skip if not filled" or deep-limit variants.
