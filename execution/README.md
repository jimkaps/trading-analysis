# Execution and microstructure research (BTC), 30 Nov – 1 Dec 2026

| Document | What it covers |
|---|---|
| [FINDINGS_2026-11-30_execution.md](FINDINGS_2026-11-30_execution.md) | Maker vs taker entries for BB60, SFP and VOL, replayed on 1-second Binance perp data; funding cost |
| [FINDINGS_2026-11-30_deep_search.md](FINDINGS_2026-11-30_deep_search.md) | 9 more small-trade ideas (carry, funding times, order flow, hour of day, liquidation fades, bar-close flow, Phemex vs Binance, wick catcher) |
| [bot/README.md](bot/README.md) | Maker-first entry module and SFP+VOL reference bot for Phemex, compatibility checklist, P&L curves |
| [../ACTION_PLAN_2026-12-01.md](../ACTION_PLAN_2026-12-01.md) | What to do differently, in order |

Charts: `pnl_rebuild.png` (rebuilt SFP+VOL, market vs maker entries, 2023–26) and `pnl_tradingview.png`
(your TradingView SFP+VOL trades with the estimated maker gain).

## Scripts

| Script | Does |
|---|---|
| `fetch_perp_1s.py` | Binance BTCUSDT perp aggTrades → 1-second bars (`A B k n` runs worker k of n) |
| `fetch_perp_1m.py`, `fetch_spot_1h.py`, `fetch_phemex_1m.py` | 1-minute perp bars + funding; spot 1-hour; Phemex 1-minute (public API) |
| `strategies.py` | BB60, SFP and VOL rebuilt from the written rules → trade list |
| `maker_vs_taker.py` | Replays every entry as a maker order (60 variants), picks on 2023–24, checks 2025–26 |
| `funding_cost.py`, `carry.py` | Funding paid per trade; cash-and-carry returns |
| `intraday_effects.py` | Funding settlements, liquidation fades, order-flow imbalance, hour of day |
| `bar_close_flow.py` | Price and volume in the seconds after 1h/4h closes |
| `wick_catcher.py`, `wick_check.py`, `wick_risk.py` | Wick catcher: grid over 3 periods, 1-second fill check, stops/cooldowns |
| `phemex_vs_binance.py` | Price gap, lead-lag, wick catcher on Phemex's own bars |
| `pnl_curves.py` | The two P&L charts and `pnl_curves_by_year.csv` |

## Re-running

`pip install pandas numpy numba polars pyarrow matplotlib ccxt`. Data goes to `$EXEC_DATA`
(default `/home/user/data/binance`; ~25 GB downloaded, ~3 GB kept). Run from this folder:

    python fetch_perp_1s.py 2022-12 2026-10 0 1
    python fetch_perp_1m.py 2022-06 2026-10
    python fetch_spot_1h.py 2022-06 2026-10
    python fetch_phemex_1m.py 2023-01-01 2026-11-01
    python -c "import pandas as pd, strategies as s, os; d=os.environ.get('EXEC_DATA','/home/user/data/binance'); s.all_trades(pd.read_parquet(d+'/perp_1m.parquet')).to_parquet(d+'/trades.parquet')"
    python maker_vs_taker.py --replay
    python pnl_curves.py ../sfp_vol_trades.csv

`wick_catcher.py`, `wick_check.py` and `wick_risk.py` also need `perp_1m_2019.parquet` (Binance perp
1-minute bars from Jan 2020): fetch 2020-01..2022-05 with the same kline URL as `fetch_perp_1m.py` and
append it to `perp_1m.parquet`.
