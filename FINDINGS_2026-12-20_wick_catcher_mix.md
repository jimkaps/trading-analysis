# Gap checks, wick catcher search and the "original + deep max 2" mix (8–20 Dec 2026)

Excludes IBS, NQ ORB / London breakout and BTC 4h SFP+VOL (as asked). All tests pre-registered, net of costs, free
data; design years 2020–22, test years 2023 to Nov 2026 unless stated. Code, small outputs and logs:
[`research_2026-12-20_gaps_and_wick/`](research_2026-12-20_gaps_and_wick/SUMMARY_gaps_and_deep_search.md) (same layout as the
working folder `~/work/paper-tests`; raw data is not in git: re-download with each folder's `fetch*.py`).

## Status (20 Dec 2026)

| What | State | Where |
|---|---|---|
| Paper test: wick catcher, original rule (ETH + SOL, 2%) | **Running** since 14 Dec, rules frozen; weekly Saturday update | `research_2026-12-20_gaps_and_wick/PAPER_TEST_WICK_CATCHER.md`, `paper_tests/wick_logger.py` |
| Paper test: NQ event fade (1 MNQ, real futures bars) | **Running** since 14 Dec, rules frozen; weekly Saturday update | `PAPER_TEST_EVENT_FADE.md`, `paper_tests/event_fade_logger.py` |
| Paper test: deep wick (4%, 17 coins, max 5) | Plan and logger written and tested, **not started** | `PAPER_TEST_WICK_DEEP.md`, `paper_tests/wick_deep_logger.py` |
| Live paper bot on the Pi: **original + deep max 2** | **Running** since 20 Dec 18:17 UTC, $4,000 paper, no trades yet. 13–20 Dec it ran deep max 5 on 19 coins (no trades; data kept on the Pi in `~/wick_paper_bot/data_deep5_until_20261220/`) | Pi `~/wick_paper_bot`, user service `wick-paper`; code `wick_paper_bot/` |
| TradingView alerts (watch only, no webhooks) | "Wick catcher ETH (watch only)", "Wick catcher SOL (watch only)" (original rule); "Wick catcher DEEP max 2 (watch only)" (16 coins, one alert); "NQ Event Fade v2" (existing) | `tradingview/wick_catcher_alerts.pine`, `tradingview/wick_deep_alerts.pine`, layout "Wick catcher test" |

The Pi bot is paper only: public Phemex trades, no keys, no order code. It never touches the live BTC bot.
Check it: `ssh pi "~/wick_paper_bot/venv/bin/python ~/wick_paper_bot/bot.py --status"` (the PC's WireGuard VPN must be off).

## 1. Gap checks (8–9 Dec)

| Rank | Strategy | Evidence | Catch |
|---|---|---|---|
| 1 | **Crypto wick catcher**: buy limit 2% below the last 1m close, sell at market 60 min after the fill | 2023+: SOL +80 bp/trade t 3.85, ETH +68 bp t 3.0; beats random entries p 0.000 | Lumpy; needs resting orders (a bot) |
| 2 | Commodity carry (63-day roll yield, 31 markets) | Sharpe 0.48 (2007–24), 0.84 (2019+) | Needs ~$500k of full-size contracts; micro subset has no edge |
| 3 | Crypto 4h Bollinger breakout BB(40, 2.0) | 2023+: 9/10 coins positive, +84 bp t 1.99 | Fading; close to BB-B already a candidate |
| 4 | **NQ event-bar fade** (≥ 3× slot-average 5-min bar at 08:30 / 14:00) | Locked check Apr 2024+: +0.2R, t 2.44; real NQ futures 2023–Oct 2025 +0.23R, t 2.6 (82 trades) | Small; ~25 trades a year |

Failed and closed: index rebalancing, short/hedge rules (13,000 backtests, 11 markets), NQ limit entries, crypto events
(unlocks, ETF flows, liquidations, exchange flows), ~200 stock anomalies and 18 factor ETFs, options strategy indices,
Asia-range breakouts, turn-of-month, VIX spike, dealer gamma, futures momentum, single-sector / bond / index / FX carry.
Gold Asia breakout passed its locked check but had no edge 2019–Mar 2024 (gold bull-run regime). Eras: almost everything
published before 2012 decayed; picking 2019+ winners in hindsight overstates returns by ~0.7–1.1%/month.
Details: `research_2026-12-20_gaps_and_wick/SUMMARY_gaps_and_deep_search.md` and each `gaps_check/*/RESULTS.md`, `deep/*/RESULTS.md`.

## 2. Original wick rule on Phemex prices (ETH + SOL, $1,000 a trade, 7 bp cost)

247 trades 2023–Nov 2026, **+$1,736**, 69% wins, +0.70%/trade, t 4.4, profit factor 2.12; by year +$539 / +$531 /
+$336 / +$330. Closed drawdown −$160, with open trades −$408 (10 Oct 2025). Best 10 days = $958. Only $55 since
March 2026. Buying by hand one minute after the alert: +18.5 bp, t 1.2, so **it needs resting orders**.
Page: `research_2026-12-20_gaps_and_wick/wick_catcher_pnl.html`.

## 3. Wider wick search (13 Dec, 864 settings, 20 coins)

Chosen on 2020–22 Binance data, tested 2023–Nov 2026 on 17 coins never used in the design, then on Phemex prices.

- Frozen 2% rule on the 17 new coins: Binance +50 bp, t 2.9, 17/17 coins positive; Phemex +34 bp, t 1.75.
- **Deep rule (pick A)**: buy limit 4% below the last 1m close; from the next minute a sell at that close (the price
  before the drop); else market sell after 120 traded minutes; no stop. **Phemex: +176 bp/trade, t 4.2, 80% wins,
  137 trades/yr, 17/17 coins positive**; passes 2× costs and a 10 bp trade-through (+171 bp, t 4.05). Random entries ≈ −7 bp.
- Rejected: pick B (2.5% below the price 15 min earlier, 1,881/yr): +20 bp, fails 2× costs. 1–1.5% drops: too thin
  after costs. The deep rule on ETH + SOL alone: ~12 trades/yr. **More trades per year come only with a thinner edge.**
- Portfolio, max 5 open ($5,000; the cap was added after seeing results): 332 trades, **+$5,832**, closed drawdown
  −7.6%, **with open trades −50.7%** (10 Oct 2025: −$2,534). Worst single open loss −73.5%.
- Page: `research_2026-12-20_gaps_and_wick/deep_wick_pnl.html`.

## 4. Mixes of the two rules (20 Dec, post-hoc on the test years)

The two rules use different coins (original: ETH, SOL; deep: 17 others), so they never compete for a trade.
Phemex prices, $1,000 a trade, open drawdown at minute lows. Script `deep/wick_search/combo.py`, table `combo.csv`,
page `wick_mixes_pnl.html`.

| Mix | Money | Profit 2023–Nov 2026 | Per year | Worst drop (open trades) | 2026 | Sharpe (daily) |
|---|---|---|---|---|---|---|
| Original only | $2,000 | +$1,736 | 22% | −20% | +$330 | 2.0 |
| Deep only, max 5 | $5,000 | +$5,832 | 30% | −51% | +$1,024 | 2.5 |
| Deep only, max 2 | $2,000 | +$3,604 | 46% | −42% | +$599 | 2.9 |
| **Original + deep max 2 (chosen)** | **$4,000** | **+$5,340** | **34%** | **−31%** | **+$929** | **3.3** |
| Original + deep max 3 | $5,000 | +$6,125 | 31% | −38% | +$1,113 | 3.1 |
| Original + deep max 5 | $7,000 | +$7,568 | 28% | −42% | +$1,354 | 2.9 |

Fewer deep slots give a better ratio of profit to drawdown: the first fills in a crash are the best, later ones add risk.
**Caveat:** the limit of 2 was picked on these same years. The pattern is smooth across 1–5 slots, but it is not a fair test.

## 5. Flat periods (20 Dec)

Original + deep max 2: longest stretch without a new high 95 days (next 77, 67); 38/47 months up; 16/16 quarters up.
The flat look comes from profits arriving on crash days. Adding the frozen NQ event fade (102 trades 2023–Nov 2026,
+0.24R, no new tuning) adds profit (+$2,433 at $100/R) but **makes flat stretches longer** (168 days at $100/R, 183 at
$200/R) because it has its own 3–4-month losing runs. Not adopted for smoothness; it stays a separate paper test.
Script `deep/wick_search/flat.py`.

## 6. Live paper bot (`wick_paper_bot/`)

Follows every public Phemex trade (websocket), 1 s to move or cancel an order (so in a crash a 3rd deep trade can
fill), 120-minute and 60-minute exits priced from the live order book, catch-up from 1-minute bars after an outage.
Costs: 1 bp a resting order, 6 bp a market sell. Not modelled: funding, queue position, exchange outages.
`test_bot.py` replays 5 million Binance trades of the 4 Dec 2026 crash on 12 coins: the original rule matches
`paper_tests/wick_logger.py` trade for trade; the deep rule with no cap matches the 1-minute rule (13 trades); max 2 never
had more than 2 deep trades open; a 10-minute break with 9 trades open closes them the same way. Output `test_bot_output.txt`.

**Bot vs TradingView alerts:** the bot takes the coins that fill first second by second; the alert script has 1-minute
bars and takes same-minute fills in a fixed coin order. On 4 Dec the bot takes DOT + ATOM, the alerts DOT + BNB. The
alert script's history (3 trades FIL / DOT / BNB, −2.80% average, 23 skipped) matches a Python replay on Phemex bars exactly.

## 7. First weeks, live

- 14 Dec 22:33 and 20 Dec 14:00 UTC: 2% drops on ETH and SOL; the original rule would have made 4 trades, about −$6.30
  in total (1-minute Phemex bars; the frozen paper test logs them officially on the Saturday update).
- No 4% one-minute drop on any deep coin 13–20 Dec (largest: NEAR −3.8% on 20 Dec 14:00), so the bot made no trades.

## Open items

- Weekly: Saturday update of the two frozen paper tests (scheduled task); check the Pi bot with `--status` after a crash.
- First formal look at the mix: when the Pi bot has ~50 trades (several months), compare with the backtest.
- Decide later whether to start the frozen deep paper test (`PAPER_TEST_WICK_DEEP.md`) or let the Pi bot stand in for it.
- Research ledger (nq-es-edge-search `ledger.csv`) not updated with these trials (that repo is read-only for this work).
