"""Binance BTCUSDT spot 1-hour klines (for the perp-spot basis). Usage: python fetch_spot_1h.py 2022-06 2026-10"""
import sys
import pandas as pd
from fetch_perp_1s import DATA, months
from fetch_perp_1m import get

k = []
for ym in months(*sys.argv[1:3]):
    d = get(f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{ym}.zip").iloc[:, :6]
    d.columns = ["t", "open", "high", "low", "close", "volume"]
    k.append(d)
k = pd.concat(k)
t = k.pop("t").astype("int64")
t = t.where(t < 1e14, t // 1000)                     # spot switched to microseconds in 2025
k.index = pd.to_datetime(t, unit="ms")
k.sort_index().astype(float).to_parquet(f"{DATA}/spot_1h.parquet")
print(len(k), k.index[0], k.index[-1])
