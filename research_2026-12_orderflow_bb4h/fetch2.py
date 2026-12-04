import sys, io, zipfile, requests, pandas as pd, numpy as np
from concurrent.futures import ThreadPoolExecutor
out=sys.argv[1]; B="https://data.binance.vision/data/"
def get(u):
    for a in range(4):
        try:
            r=requests.get(B+u,timeout=120)
            if r.status_code==404: return None
            r.raise_for_status(); z=zipfile.ZipFile(io.BytesIO(r.content)); return z.read(z.namelist()[0])
        except Exception as e: err=e
    print("FAIL",u,err); return None
def kl(raw):
    d=pd.read_csv(io.BytesIO(raw),header=None)
    if not str(d.iloc[0,0]).isdigit(): d=d.iloc[1:].astype(float)
    t=d[0].astype('int64'); t=t.where(t<1e14,t//1000)
    return pd.DataFrame({"open":d[1],"high":d[2],"low":d[3],"close":d[4],"volume":d[5],"trades":d[8],"buy":d[9]}).astype(float).set_index(pd.to_datetime(t,unit="ms",utc=True))
months=[(y,m) for y in range(2018,2027) for m in range(1,13) if (y,m)<=(2026,10)]
for mkt,path,first in [("spot","spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{y}-{m:02d}.zip",(2018,1)),("perp","futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{y}-{m:02d}.zip",(2020,1))]:
    ms=[x for x in months if x>=first]
    with ThreadPoolExecutor(8) as ex: raws=list(ex.map(lambda x: get(path.format(y=x[0],m=x[1])), ms))
    df=pd.concat([kl(r) for r in raws if r]).sort_index(); df=df[~df.index.duplicated()]
    df.to_parquet(f"{out}/{mkt}_1m.parquet"); print(mkt,len(df),df.index[0],df.index[-1],flush=True)
days=pd.date_range("2020-01-01","2026-10-31",freq="D")
for name in ["metrics","bookDepth"]:
    p="futures/um/daily/{n}/BTCUSDT/BTCUSDT-{n}-{d}.zip"
    with ThreadPoolExecutor(16) as ex: raws=list(ex.map(lambda d: get(p.format(n=name,d=d.strftime('%Y-%m-%d'))), days))
    fr=[pd.read_csv(io.BytesIO(r)) for r in raws if r]
    df=pd.concat(fr); df.to_parquet(f"{out}/{name}.parquet"); print(name,len(df),df.columns.tolist(),df.iloc[0].tolist(),df.iloc[-1].tolist(),flush=True)
