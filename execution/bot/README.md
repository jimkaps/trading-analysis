# Maker-first entries for the BTC 4h SFP+VOL bot (Phemex)

| File | What it is |
|---|---|
| `maker_entry.py` | The execution module: post-only limit 1 tick better than the signal close, market fallback after 60 s, never skips a trade. Drop-in for any ccxt Phemex bot. |
| `sfp_vol_bot.py` | A complete SFP+VOL bot using it. Paper mode by default. Since 9 Dec 2026 it follows the **live TradingView rules** as rebuilt in `research_2026-12-09_gaps/sfp_vol_live.py`: trend needs close vs EMA200 as well as EMA50 vs EMA200, ATR is Wilder's (`ta.atr`), and the stop moves only at each 4h close, to close − k × ATR, never backwards ([FINDINGS_2026-12-09_gaps.md](../../FINDINGS_2026-12-09_gaps.md), sections 1 and 6). Before that it trailed from the highest high every minute, which makes the SFP leg ~0R a trade instead of +0.38R. |
| `test_maker_entry.py` | 15 unit tests (fake exchange): full / partial / no fill, post-only rejection, fetch lag, fill during cancel, stale price, out-of-date read after cancel, slow market fill, "rejected" status, cancel errors, unconfirmed orders. |
| `test_sfp_vol_bot.py` | 19 unit tests of the reference bot (fake Phemex): the 4h stop ratchet (tighten only, k per half, no moves between closes) and its failures, Wilder ATR, the close-vs-EMA200 condition, missing-stop watchdog, stop fill logging, failed time exits, zero / unconfirmed fills, timing after the 4h close. |

Run the tests with `python test_maker_entry.py` and `python test_sfp_vol_bot.py` (or `pytest`).
| `../pnl_curves.py` | The backtest P&L curves (`../pnl_rebuild.png`, `../pnl_tradingview.png`). |

`pip install ccxt pandas numpy`

## Option A: keep your bot, swap one call (recommended)

```python
from maker_entry import MakerEntry, EntryUnsettled
entry = MakerEntry(exchange, "BTC/USDT:USDT", timeout=60,
                   params={"posSide": "Long"})            # hedge mode only; omit in one-way mode
try:
    res = entry.enter("buy", qty, ref_price=signal_bar_close)   # was: exchange.create_market_order(...)
except EntryUnsettled as e:            # Phemex wouldn't confirm an order within ~30 s: rare, check by hand
    res = e.result                     # what was confirmed filled; alert yourself
if res.filled > 0:
    stop = res.avg_price - k * atr     # stop from the real fill, not the close
    qty_open = res.filled
```

Log `res.maker_qty`, `res.taker_qty`, `res.improvement_bp()` and `res.events` for every entry.

## Option B: run the reference bot

```bash
python sfp_vol_bot.py --paper --equity 10000                 # paper, live public data, no keys
PHEMEX_API_KEY=... PHEMEX_API_SECRET=... python sfp_vol_bot.py --live --testnet   # Phemex testnet
PHEMEX_API_KEY=... PHEMEX_API_SECRET=... python sfp_vol_bot.py --live            # real money
```

Live mode expects the account in **hedge mode** (posSide Long/Short), so an SFP and a VOL position can't
net each other out; an opposite-direction signal while the other half is open is skipped. Every action
goes to `trades_journal.jsonl`; open positions are kept in `live_state.json` / `paper_state.json` and
survive a restart. Signals from a bar that closed more than 10 minutes before the bot looked are ignored.

## Does it work with the existing SFP+VOL strategy? Checklist

| Point | Status |
|---|---|
| Entry timing | Strategy enters at the 4h close; maker entry adds at most 60 s (median fill 3–4 s in the replay). Tested on 414 rebuilt SFP/VOL entries: fine. The reference bot places the order 3 s after the close (before the 1 Dec fix it was 61 s). |
| Stop placement | **Must use the actual average fill price** (`res.avg_price`), not the signal close. The reference bot does. |
| Position size | Computed from the close before entry; fills are at the close or better, so risk is the same or slightly lower. |
| Partial fills | Handled: the unfilled rest goes as one market order; `res.filled` is the total. |
| Fill confirmation | Handled: after the cancel, waits until Phemex confirms the limit order is finished before sending the market order (an out-of-date read could double the position), and waits for the market order's fill. If Phemex won't confirm within ~30 s, `enter()` raises `EntryUnsettled` (no guessing); `err.result` holds what was confirmed. |
| Stale price after a restart or fast market | Handled: a reference > 30 bp from the mid is ignored and the order joins the best bid/ask instead. |
| Post-only rejection | Handled: re-prices once at the best bid/ask, then market. Both "cancelled" and "rejected" order statuses count. |
| Phemex order-query lag | Handled: `fetch_order` retried for ~10 s. |
| Stops | Stop-market, triggered on **last price** (`triggerType: ByLastPrice`) like the backtest. Phemex's default is mark price, so check this in your bot. |
| Moving the stop (reference bot) | Only at 4h closes, to close − k × ATR if tighter (the live rule). The new stop is placed **before** the old one is cancelled, so a failed request never leaves the position unprotected; on a network error the old stop stays and the move is retried every minute until it goes through. If Phemex refuses a second reduce-only stop, the bot swaps them instead. If price is already through the new level, it exits at market, as the backtest would. Do the same in your bot. |
| Stop watchdog (reference bot) | Every minute it checks each open position has a live stop on Phemex and re-places it if it was cancelled, rejected or never placed. Stop exits are logged at the actual fill price. |
| Exits (reference bot) | A position is dropped from the state, and its stop cancelled, only after the exit order has gone through. A failed time exit keeps the position and its stop and is retried every minute; it no longer blocks new entries on that bar. |
| TradingView cross-check alert | Unchanged; live fills will be ~0.03% better than the TradingView backtest assumes. |
| Rebuilt rules vs your bot | Signals in `sfp_vol_bot.py` match the live-rules rebuild `sfp_vol_live.py` on 16,946 of 16,948 bar-and-leg checks (Phemex Dec 2022 – Nov 2026; the 2 misses are borderline bars where the bot's 500-bar window shifts the EMA200 slightly), and that rebuild matches 262 of 298 TradingView trades. It is still not your production bot (it may lack details such as "smaller in volatile markets"). Prefer option A. |

**Before real money:** run `--live --testnet` for a few entries and check in the journal that orders show
as post-only, fallbacks fire after 60 s, and stops appear with the right trigger and direction. With the
reference bot, also let a stop ratchet once at a 4h close and check the log: a "Phemex refused a second stop" warning means
Phemex won't hold two reduce-only stops, so each move briefly swaps them (safe, but worth knowing). Phemex
parameter names (`timeInForce: PostOnly`, `triggerPrice`/`triggerDirection`, `posSide`) were taken from ccxt
4.5's Phemex adapter source; they couldn't be tested here against an authenticated account.

## Backtest: what it's worth (`../pnl_curves.py`)

Rebuilt SFP+VOL, Binance perp, Jan 2023 – Oct 2026, $10k, 1% risk per trade, Phemex fees and funding included:

| Year | Trades | Market entry | Maker entry | Gain |
|---|---|---|---|---|
| 2023 | 107 | +$2,845 | +$3,001 | +$156 |
| 2024 | 110 | +$571 | +$678 | +$107 |
| 2025 | 101 | −$397 | −$256 | +$141 |
| 2026 (to Oct) | 96 | −$124 | +$23 | +$146 |
| **Total** | 414 | **+$2,895** | **+$3,445** | **+$551** |

87% of entries filled as maker; +$1.33 (0.034%) per trade; max drawdown $1,931 → $1,659.
Your TradingView trades (298, Dec 2022 – Nov 2026): $7,970 → about **$8,367** with the same per-trade gain
(estimate: not replayed trade by trade, since the export has no entry times).
