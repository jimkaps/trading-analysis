"""Binance USD-M 1m monthly bars -> data/<coin>.npz (t seconds, o h l c float64, v>0 only). Public data, no key."""
import io,os,sys,zipfile,urllib.request,urllib.error,time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))
COINS='BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX MATIC BTC ETH SOL'.split()
MONTHS=[f'{y}-{m:02d}' for y in range(2019,2027) for m in range(1,13) if '2019-09'<=f'{y}-{m:02d}'<='2026-11']
def one(a):
    c,m=a; u=f'https://data.binance.vision/data/futures/um/monthly/klines/{c}USDT/1m/{c}USDT-1m-{m}.zip'
    for k in range(5):
        try:
            raw=urllib.request.urlopen(u,timeout=60).read(); break
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2+3*k)
        except Exception: time.sleep(2+3*k)
    else: raise RuntimeError('failed '+u)
    z=zipfile.ZipFile(io.BytesIO(raw)); t=z.read(z.namelist()[0]).decode()
    s=1 if t[0]=='o' else 0
    x=np.loadtxt(io.StringIO(t),delimiter=',',skiprows=s,usecols=(0,1,2,3,4,5),ndmin=2)
    return x
for c in COINS:
    f=f'{H}/data/{c}.npz'
    if os.path.exists(f): continue
    with ThreadPoolExecutor(12) as ex: r=list(ex.map(one,[(c,m) for m in MONTHS]))
    have=[m for m,x in zip(MONTHS,r) if x is not None]; x=np.concatenate([y for y in r if y is not None])
    x=x[np.argsort(x[:,0],kind='stable')]; x=x[np.r_[True,np.diff(x[:,0])>0]]; n=len(x); x=x[x[:,5]>0]
    t=(x[:,0]//1000).astype(np.int64); gaps=np.diff(t)
    np.savez_compressed(f,t=t,o=x[:,1],h=x[:,2],l=x[:,3],c=x[:,4])
    missing=[m for m in MONTHS if have[0]<=m<=have[-1] and m not in have]
    print(c,have[0],have[-1],'bars',len(t),'no-volume dropped',n-len(t),'gaps>10min',int((gaps>600).sum()),'missing months',missing,flush=True)
print('DONE')
