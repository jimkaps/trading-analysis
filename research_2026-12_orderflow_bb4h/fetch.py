import sys, json, io, zipfile, requests, pandas as pd
out = sys.argv[1]
H={"User-Agent":"Mozilla/5.0"}
def yahoo(sym, interval, **p):
    r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",params=dict(interval=interval,**p),headers=H,timeout=60).json()["chart"]["result"][0]
    q=r["indicators"]["quote"][0]
    df=pd.DataFrame({k:q[k] for k in ["open","high","low","close","volume"]},index=pd.to_datetime(r["timestamp"],unit="s",utc=True)).dropna()
    return df
yahoo("NQ=F","1d",period1=946684800,period2=1900000000).to_parquet(f"{out}/nq_1d.parquet")
yahoo("NQ=F","1h",range="730d").to_parquet(f"{out}/nq_1h.parquet")
yahoo("^NDX","1d",period1=0,period2=1900000000).to_parquet(f"{out}/ndx_1d.parquet")
frames=[]
for y in range(2018,2027):
    for m in range(1,13):
        if (y,m)>(2026,11): break
        u=f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{y}-{m:02d}.zip"
        r=requests.get(u,timeout=60)
        if r.status_code!=200: print("miss",y,m); continue
        z=zipfile.ZipFile(io.BytesIO(r.content)); d=pd.read_csv(z.open(z.namelist()[0]),header=None)
        t=d[0]; t=t.where(t<1e14,t//1000)  # 2025+ files use microseconds
        frames.append(pd.DataFrame({"open":d[1],"high":d[2],"low":d[3],"close":d[4],"volume":d[5]}).set_index(pd.to_datetime(t,unit="ms",utc=True)))
pd.concat(frames).sort_index().to_parquet(f"{out}/btc_1h.parquet")
for f in ["nq_1d","nq_1h","ndx_1d","btc_1h"]:
    d=pd.read_parquet(f"{out}/{f}.parquet"); print(f,len(d),d.index[0],d.index[-1])
