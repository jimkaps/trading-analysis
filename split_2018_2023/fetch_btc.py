"""Download BTCUSDT spot 1-minute klines from data.binance.vision (monthly zips, then daily for the
current month). Run: python fetch_btc.py  -> data/btc_1m.parquet"""
import io, zipfile, requests, pandas as pd
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
B = "https://data.binance.vision/data/spot/{p}/klines/BTCUSDT/1m/BTCUSDT-1m-{s}.zip"

def get(args):
    p, s = args
    for _ in range(4):
        try:
            r = requests.get(B.format(p=p, s=s), timeout=120)
            if r.status_code == 404: return None
            r.raise_for_status(); break
        except Exception: continue
    else: return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), names=["t","open","high","low","close","volume"])
    t = d.t.astype("int64"); unit = "us" if t.iloc[0] > 1e14 else "ms"
    d.index = pd.to_datetime(t, unit=unit, utc=True); return d.drop(columns="t")

jobs = [("monthly", f"{y}-{m:02d}") for y in range(2017, 2027) for m in range(1, 13) if (2017,12) <= (y,m) <= (2026,11)]
d = date(2026,12,1)
while d <= date(2026,12,8): jobs.append(("daily", d.isoformat())); d += timedelta(1)
with ThreadPoolExecutor(6) as ex: parts = [p for p in ex.map(get, jobs) if p is not None]
b = pd.concat(parts).sort_index(); b = b[~b.index.duplicated()].astype(float)
b.to_parquet("data/btc_1m.parquet"); print(b.shape, b.index[0], b.index[-1])
