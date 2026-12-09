"""Download Binance BTCUSDT spot 1-minute klines (monthly zips from data.binance.vision), Aug 2017 - Nov 2026.
Usage: python fetch_btc_binance_1m.py OUT.parquet"""
import io, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests

URL = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{y}-{m:02d}.zip"

def get(ym):
    y, m = ym
    r = requests.get(URL.format(y=y, m=m), timeout=60)
    if r.status_code != 200:
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    df = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    df.columns = ["t", "open", "high", "low", "close", "volume"]
    # Binance switched to microsecond timestamps in 2025
    unit = "us" if df.t.iloc[0] > 1e14 else "ms"
    df.index = pd.to_datetime(df.t, unit=unit, utc=True)
    return df.drop(columns="t")

months = [(y, m) for y in range(2017, 2027) for m in range(1, 13) if (y, m) >= (2017, 8) and (y, m) <= (2026, 11)]
with ThreadPoolExecutor(8) as ex:
    frames = [f for f in ex.map(get, months) if f is not None]
d = pd.concat(frames).sort_index()
d = d[~d.index.duplicated()]
d.to_parquet(sys.argv[1])
print(len(d), d.index[0], d.index[-1])
