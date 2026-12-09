# Gap-closing research, 9 Dec 2026

Findings: [../FINDINGS_2026-12-09_gaps.md](../FINDINGS_2026-12-09_gaps.md).

| File | What it does |
|---|---|
| `fetch_phemex_4h.py` | Phemex BTCUSDT perp 4h bars (public API) → `phemex_4h.csv` (Nov 2022 – Dec 2026) |
| `fetch_binance_4h.py` | Binance BTCUSDT perp (2020–26) and spot (Aug 2017–26) 4h bars from data.binance.vision → `binance_perp_4h.csv`, `binance_spot_4h.csv` |
| `sfp_vol_live.py` | SFP+VOL with the live TradingView rules vs the 4 Dec rebuild rules, matched to `../sfp_vol_trades.csv`; writes `sfp_vol_trades_labelled.csv` (each TradingView trade labelled SFP / VOL) and `sfp_vol_rebuilt_trades.csv`. Output: `sfp_vol_live_output.txt` |
| `sfp_oos.py` | Live-rules SFP on 2017–19 spot, 2020–22 perp, 2022–26 perp and Phemex; 9 nearby settings; random entries with the same trend filter and exits. Output: `sfp_oos_output.txt`, `sfp_oos_results.csv` |
| `bbb_vol_4h.py` | Python twin of `../btc_bbb_vol.pine` (same 4h rules): expected TradingView results, trade lists `bbb_vol_4h_trades_*.csv`, and the minimum-order-size table. Output: `bbb_vol_4h_output.txt` |
| `fetch_binance_1m.py` | Binance BTCUSDT 1-minute bars (first hour of every 4h bar only): perp 2020–26, spot Aug 2017–19 → `binance_perp_1m.parquet`, `binance_spot_1m.parquet` (git-ignored, ~15 min to download) |
| `sfp_pullback.py` | SFP 5 bp pull-back filter (and 0–10 bp, 1–60 min, skip vs chase) on the live SFP rules, 1-minute fills, three periods, luck check. Output: `sfp_pullback_output.txt`, `sfp_pullback_results.csv`, `sfp_pullback_selection.csv` |
| `LOCAL_CLAUDE_TV_CHECK_PROMPT.md` | Prompt for a Claude in your own browser to compile and run `btc_bbb_vol.pine` in TradingView and report back |

The 4h price files are small (≈ 3 MB together), so they are committed: the trade match depends on the exact bars.
Re-run: `python fetch_phemex_4h.py 2022-06-01 2026-12-09 && python fetch_binance_4h.py`, then the three scripts
(`pandas numpy` only).
