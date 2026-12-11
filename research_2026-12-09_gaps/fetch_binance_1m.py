"""Binance BTCUSDT 1-minute klines from data.binance.vision (monthly zips), first 60 minutes of every 4h bar only
(all the SFP pull-back test needs) -> binance_perp_1m.parquet and binance_spot_1m.parquet (git-ignored).

Perp: Jan 2020 - Nov 2026. Spot: Aug 2017 - Dec 2019. Usage: python fetch_binance_1m.py
"""
import io, os, urllib.request, zipfile
import pandas as pd

HERE = os.environ.get("DATA", os.path.dirname(os.path.abspath(__file__)))
SRC = {"perp": ("https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{}.zip", "2020-01", "2026-11"),
       "spot": ("https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{}.zip", "2017-08", "2019-12")}


def get(kind):
    url, start, end = SRC[kind]
    frames = []
    for m in pd.period_range(start, end, freq="M"):
        for attempt in range(4):
            try:
                z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url.format(m), timeout=120).read()))
                break
            except Exception as e:
                err = e
        else:
            print(kind, m, "missing:", err, flush=True); continue
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(d.iloc[0, 0]).isdigit():          # newer files have a header row
            d = d.iloc[1:]
        d = d.iloc[:, :5].astype(float)
        d.columns = ["t", "open", "high", "low", "close"]
        t = d.t.astype("int64"); t = t.where(t < 1e14, t // 1000)
        d.index = pd.to_datetime(t, unit="ms"); d = d.drop(columns="t")
        d = d[(d.index.hour % 4 == 0)]                  # the first hour of each 4h bar
        frames.append(d.astype("float32"))
        print(kind, m, len(d), flush=True)
    k = pd.concat(frames); k = k[~k.index.duplicated()].sort_index(); k.index.name = "time"
    k.to_parquet(os.path.join(HERE, f"binance_{kind}_1m.parquet")); print(kind, len(k), k.index[0], k.index[-1])


if __name__ == "__main__":
    for kind in SRC:
        get(kind)
