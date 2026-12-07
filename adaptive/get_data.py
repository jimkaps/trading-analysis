"""Download data for the adaptive-methods study. Run: python get_data.py"""
import io, zipfile, requests, pandas as pd, yfinance as yf
from concurrent.futures import ThreadPoolExecutor
def month(ym, iv="1h"):
    y,m=ym
    u=f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/{iv}/BTCUSDT-{iv}-{y}-{m:02d}.zip"
    r=requests.get(u,timeout=60)
    if r.status_code!=200: return None
    z=zipfile.ZipFile(io.BytesIO(r.content))
    d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=range(6),names=["t","o","h","l","c","v"])
    t=d.t.astype("int64"); unit="us" if t.iloc[0]>1e14 else "ms"
    d.index=pd.to_datetime(t,unit=unit); return d.drop(columns="t")
yms=[(y,m) for y in range(2017,2027) for m in range(1,13) if (y,m)>=(2017,8) and (y,m)<=(2026,11)]
with ThreadPoolExecutor(8) as ex: parts=[p for p in ex.map(month,yms) if p is not None]
b=pd.concat(parts).sort_index(); b=b[~b.index.duplicated()]
b.to_parquet("data/btc_1h.parquet"); print("btc",b.shape,b.index[0],b.index[-1])
with ThreadPoolExecutor(8) as ex: parts=[p for p in ex.map(lambda x: month(x, "15m"),yms) if p is not None]
b=pd.concat(parts).sort_index(); b=b[~b.index.duplicated()]; b.to_parquet("data/btc_15m.parquet"); print("btc 15m",b.shape)
for t in ["QQQ","SPY","TLT","GLD","IWM"]:
    d=yf.download(t,period="max",auto_adjust=False,progress=False)
    d.columns=[c[0] for c in d.columns]; d.to_parquet(f"data/{t}.parquet"); print(t,d.shape,d.index[-1])
