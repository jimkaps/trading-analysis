# Maker-first entries for the BTC 4h SFP+VOL bot (Phemex)

| File | What it is |
|---|---|
| `maker_entry.py` | The execution module: post-only limit 1 tick better than the signal close, market fallback after 60 s, never skips a trade. Drop-in for any ccxt Phemex bot. |
| `sfp_vol_bot.py` | A complete SFP+VOL bot using it (rules from STRATEGIES.md, as rebuilt in `../strategies.py`). Paper mode by default. |
| `test_maker_entry.py` | 9 unit tests (fake exchange): full / partial / no fill, post-only rejection, fetch lag, fill during cancel, stale price. |
| `../pnl_curves.py` | The backtest P&L curves (`../pnl_rebuild.png`, `../pnl_tradingview.png`). |

`pip install ccxt pandas numpy`

## Option A: keep your bot, swap one call (recommended)

```python
from maker_entry import MakerEntry
entry = MakerEntry(exchange, "BTC/USDT:USDT", timeout=60,
                   params={"posSide": "Long"})            # hedge mode only; omit in one-way mode
res = entry.enter("buy", qty, ref_price=signal_bar_close)   # was: exchange.create_market_order(...)
stop = res.avg_price - k * atr                               # stop from the real fill, not the close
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
| Entry timing | Strategy enters at the 4h close; maker entry adds at most 60 s (median fill 3–4 s in the replay). Tested on 414 rebuilt SFP/VOL entries: fine. |
| Stop placement | **Must use the actual average fill price** (`res.avg_price`), not the signal close. The reference bot does. |
| Position size | Computed from the close before entry; fills are at the close or better, so risk is the same or slightly lower. |
| Partial fills | Handled: the unfilled rest goes as one market order; `res.filled` is the total. |
| Stale price after a restart or fast market | Handled: a reference > 30 bp from the mid is ignored and the order joins the best bid/ask instead. |
| Post-only rejection | Handled: re-prices once at the best bid/ask, then market. |
| Phemex order-query lag | Handled: `fetch_order` retried for ~10 s. |
| Stops | Stop-market, triggered on **last price** (`triggerType: ByLastPrice`) like the backtest. Phemex's default is mark price, so check this in your bot. |
| TradingView cross-check alert | Unchanged; live fills will be ~0.03% better than the TradingView backtest assumes. |
| Rebuilt rules vs your bot | Signals in `sfp_vol_bot.py` match the backtest code on 16,798 of 16,800 bar checks (2023–26), but the rebuild is not your production bot: 108 trades/yr vs 75 in your TradingView export, and it doesn't have "smaller in volatile markets". Prefer option A. |

**Before real money:** run `--live --testnet` for a few entries and check in the journal that orders show
as post-only, fallbacks fire after 60 s, and stops appear with the right trigger and direction. Phemex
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
