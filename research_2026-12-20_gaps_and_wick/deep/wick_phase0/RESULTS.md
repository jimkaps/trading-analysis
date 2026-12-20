# Wick catcher Phase 0: fill check (2026-12-09) — PASS

Plan: `PAPER_TEST_WICK_CATCHER.md` section 3. Rule: post-only buy 2% below the previous 1m close, exit at market
60 min after the fill minute, 7 bp round trip. Fills: 2023-01 to 2026-11.

## 1. Binance USD-M, trade-by-trade (aggTrades daily files, data.binance.vision)

Each of the 1-minute model's fills re-checked on every trade in that minute: order placed `lat` seconds after the
minute opens; rejected if price is already below the limit (post-only); filled if a trade prints >= 1 bp through.

| Group | Model fills | Confirmed (1 s latency) | Net per confirmed fill | t | Median USDT traded below the limit |
|---|---|---|---|---|---|
| **ETH + SOL (scored)** | 262 | **261 (100%)** | **+77.5 bp** | 5.06 | $10.0M |
| ETH | 103 | 103 | +67.9 bp | 3.01 | $29.8M |
| SOL | 159 | 158 | +83.8 bp | 4.06 | $4.9M |
| BTC (logged) | 32 | 32 | +69.3 bp | 1.80 | $84M |

- Latency 0 / 2 / 5 s gives the same answer (260-262 confirmed). The limit is first crossed ~37 s into the minute.
- **Pass marks (>= 70% confirmed, >= +40 bp): PASS.**

## 2. Phemex, own 1-minute prices (public kline API)

Same rule run on Phemex's own ETHUSDT / SOLUSDT perp 1m bars.

| | Fills | Per year | Net per fill | t | Worst fill | Same minute (±1) as a Binance fill | By year (net bp) |
|---|---|---|---|---|---|---|---|
| ETH | 96 | 25 | +74.1 bp | 3.22 | -7.5% | 84 / 96 | 2023 +58, 2024 +88, 2025 +42, 2026 +130 |
| SOL | 151 | 39 | +67.8 bp | 3.13 | -8.4% | 125 / 151 | 2023 +58, 2024 +76, 2025 +72, 2026 +87 |

Positive in every year on both coins. Phemex books are much thinner than Binance (ETH ~85 ETH a minute in 2024), and
there is no free Phemex trade-level history, so fills at more than small size are not confirmed there.

## 3. Clustering (Binance fills, ETH + SOL)

- 40 minutes had fills on both coins; 66 of 166 fill days had 2+ fills.
- Worst day 2024-04-13: **-16.4%** (sum of fill %), most of the pooled worst drawdown of -17.5%. Worst single fill -8.4%.
- Top 10 fills = 34% of total profit.
- **The plan's early stop (-15% cumulative before fill 40) would be hit by one day like 2024-04-13.** See the proposed
  amendment in the plan.

Not checked: exit slippage at the 60-minute market exit (modelled as 6 bp taker at the 1m close), funding (1-hour holds).
Files: `fills_1m.csv`, `check_rows.csv`, `binance_check_summary.csv`, `phemex_*_m1.pkl`, scripts `fills.py`, `check.py`,
`phemex_fetch.py`, `score.py`, `cluster.py`; logs `check.log`, `score.log`.
