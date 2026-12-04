"""Binance spot BTCUSDT 1s klines -> hourly footprint: aggressive buy/sell volume per 5-bp price bin."""
import sys, io, zipfile, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
out=sys.argv[1]; LB=np.log1p(0.0005)
def month(ym):
    y,m=ym; f=f"{out}/fp_{y}-{m:02d}.parquet"
    import os
    if os.path.exists(f): return f
    u=f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1s/BTCUSDT-1s-{y}-{m:02d}.zip"
    for a in range(4):
        try:
            r=requests.get(u,timeout=300)
            if r.status_code==404: return None
            r.raise_for_status(); break
        except Exception as e: err=e
    else: print("FAIL",ym,err); return None
    z=zipfile.ZipFile(io.BytesIO(r.content))
    d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,4,5,9])
    t=d[0].astype('int64'); t=t.where(t<1e14,t//1000)
    hour=(t//3_600_000).values; px=d[4].values; vol=d[5].values; buy=d[9].values
    b=np.floor(np.log(px)/LB).astype(np.int64)
    g=pd.DataFrame(dict(hour=hour,bin=b,buy=buy,sell=vol-buy)).groupby(["hour","bin"],sort=True).sum().reset_index()
    g.to_parquet(f); return f
yms=[(y,m) for y in range(2021,2027) for m in range(1,13) if (y,m)<=(2026,10)]
with ThreadPoolExecutor(3) as ex:
    for f in ex.map(month,yms): print(f,flush=True)
