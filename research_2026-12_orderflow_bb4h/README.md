# Research, 2–4 Dec 2026: liquidity grabs, order flow, BB breakout search

Write-ups: [`FINDINGS_2026-12-03_liquidity_orderflow.md`](../FINDINGS_2026-12-03_liquidity_orderflow.md) and
[`FINDINGS_2026-12-04_bb4h.md`](../FINDINGS_2026-12-04_bb4h.md).

## Re-running

Install `pandas numpy numba pyarrow requests matplotlib`. Data is git-ignored; download it into a folder and pass it
as `DATA` (and an output folder as `OUT`).

```bash
python fetch.py DATA          # NQ=F daily/hourly (Yahoo), BTCUSDT 1h (Binance)
python fetch2.py DATA         # Binance spot + perp 1m klines with taker-buy volume, perp OI metrics, book depth
python fetch_fp.py DATA/fp    # Binance spot 1s klines -> hourly footprints (5 bp levels), 2021-26
```

| Script | What it does |
|---|---|
| `lg.py` | Plain liquidity grabs on NQ daily/1h/4h and BTC 1h/4h, random-entry control (`python lg.py DATA nqd nqh btc`) |
| `lg2.py`, `lg3.py` | Grabs + 8 confluence filters and pairs; neighbourhood check of the BTC 4h grab + EMA200 cluster |
| `lg4.py`, `lg5.py` | The same setup at 1% risk (equity, drawdown, overlap with SFP), and the split by stop width |
| `of.py` | Shared order-flow framework: bars with delta/CVD from 1m klines, R-based simulator, random control |
| `of_t123.py`, `of_t3b.py` | Tests 1–3: grab + order-flow filters, CVD divergence, absorption / exhaustion |
| `of_t4.py` | Test 4: footprint stacked imbalances (`stack`) and daily volume profile (`profile`) |
| `of_t5.py` | Test 5: order flow for entry timing on grab signals |
| `of_t67.py` | Tests 6–7: open interest (`oi`) and order-book depth (`depth`), perp |
| `of_entry.py` | Order-flow entry rules on BB60 / SFP / VOL / GRAB50 (uses `../execution/strategies.py`) |
| `bbopt.py` | 11,520-setting BB breakout grid (`MKT=spot` or `perp`), writes `bbopt_<mkt>.pkl` |
| `bbana.py`, `bbcheck.py` | Plateau selection, out-of-sample ranks, parameter effects, walk-forward, neighbourhood maps |
| `bbperp.py`, `combo.py` | Candidates on perp data; combined with the TradingView SFP+VOL export (`../sfp_vol_trades.csv`) |
| `combo1k.py`, `curves.py` | $1,000 account, compounding, each alone / together; the equity-curve chart |
| `merge.py`, `merge_check.py` | SFP+VOL and BB-B merged into one strategy (one position, reversal, confluence filters) |
| `bbvol.py` | BB-B + VOL without SFP on $1,000, and its equity-curve chart |
| `smooth_grid.py`, `smooth_pick.py` | Smooth-curve search: 450 BB × 288 VOL settings (trade lists), plateau picks, 648 combinations, in vs out of sample |
| `smooth_ens.py`, `smooth_risk.py`, `smooth_final.py`, `smooth_scale_chart.py` | Ensembles, risk rules (overlap cap, vol target, drawdown brake, short size), marked to market; scaling table and chart; curves by risk level |

Results: `results/*.csv` (`bbopt_spot.csv` is the full grid; `smooth_*_settings.csv`, `smooth_combos.csv` the smooth-curve search), `equity_curves_1000.png` / `.csv`.
