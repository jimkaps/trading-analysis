"""Binance BTCUSDT 1h klines from data.binance.vision (monthly zips) -> binance_perp_1h.csv and binance_spot_1h.csv.

Perp: Sep 2019 onward (USDT-M futures). Spot: Aug 2017 onward. Usage: python fetch_binance_1h.py
"""
import io, os, urllib.request, zipfile
import pandas as pd

HERE = os.environ.get("DATA", os.path.dirname(os.path.abspath(__file__)))  # 1h version of ../research_2026-12-09_gaps/fetch_binance_4h.py
SRC = {"perp": ("https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{}.zip", "2019-09"),
       "spot": ("https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{}.zip", "2017-08")}


def get(kind, end="2026-11"):
    url, start = SRC[kind]
    frames = []
    for m in pd.period_range(start, end, freq="M"):
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url.format(m), timeout=60).read()))
        except Exception as e:
            print(kind, m, "missing:", e); continue
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(d.iloc[0, 0]).isdigit():          # newer files have a header row
            d = d.iloc[1:]
        frames.append(d.iloc[:, :6].astype(float))
    k = pd.concat(frames); k.columns = ["t", "open", "high", "low", "close", "volume"]
    t = k.t.astype("int64"); t = t.where(t < 1e14, t // 1000)          # spot switched to microseconds in 2025
    k.index = pd.to_datetime(t, unit="ms"); k.index.name = "time"
    k = k.drop(columns="t"); k = k[~k.index.duplicated()].sort_index()
    k.to_csv(os.path.join(HERE, f"binance_{kind}_1h.csv")); print(kind, len(k), k.index[0], k.index[-1])


if __name__ == "__main__":
    for kind in SRC:
        get(kind)
