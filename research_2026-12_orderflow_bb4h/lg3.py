import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lg import simmany, signals
from lg2 import filters
d = pd.read_parquet(f"{sys.argv[1]}/btc_1h.parquet")
d4 = d.resample('4h').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
o,h,l,c = (d4[x].values.astype(float) for x in ["open","high","low","close"])
F = filters(d4, True); yr = d4.index.year.values
def trades(ref,k,hold,cost=0.0012,buf=0.0):
    L,S = signals(d4,ref); L=L&F['trend200'][0]; S=S&F['trend200'][1]; L[-1]=S[-1]=False
    idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
    stop=np.maximum(np.where(side>0,(c[idx]-l[idx])/c[idx],(h[idx]-c[idx])/c[idx]),1e-4)+buf
    return idx, side, simmany(o,h,l,c,idx,side,stop,float(k),hold,cost)
print("Grab of N-bar extreme + close vs EMA200 trend, BTC 4h, net % per trade after 0.12% (in 2018-21 | out 2022-26)")
print("N    " + "  ".join(f"{k}R/{hd:<3}".ljust(22) for k,hd in [(1,12),(2,24),(3,48),(2,60)]))
for ref in [10,20,30,40,50,60,80,100]:
    row=f"{ref:<4} "
    for k,hd in [(1,12),(2,24),(3,48),(2,60)]:
        idx,side,r = trades(ref,k,hd); a = d4.index[idx] < pd.Timestamp('2022-01-01',tz='UTC')
        row += f"{r[a].mean()*100:+.2f} | {r[~a].mean()*100:+.2f} (n={(~a).sum():>3})".ljust(24)
    print(row)
print("\nN=50, 2R/24 by year (net %/trade, trades, sum %):")
idx,side,r = trades(50,2,24)
df = pd.DataFrame(dict(y=yr[idx], side=side, r=r*100))
print(df.groupby('y').r.agg(['mean','count','sum']).round(2).T.to_string())
print("\nby side:", df.groupby('side').r.agg(['mean','count']).round(3).to_dict())
for cst in [0.0004,0.0008,0.0012,0.002]:
    _,_,rr=trades(50,2,24,cst); print(f"cost {cst*100:.2f}%: all-period net {rr.mean()*100:+.3f}%/trade")
