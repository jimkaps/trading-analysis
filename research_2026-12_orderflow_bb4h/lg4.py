import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lg import simmany, signals
from lg2 import filters, ema
d = pd.read_parquet(f"{sys.argv[1]}/btc_1h.parquet")
d4 = d.resample('4h').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
o,h,l,c = (d4[x].values.astype(float) for x in ["open","high","low","close"])
F = filters(d4, True)
def book(ref, trend, k=2, hold=24, cost=0.0012):
    L,S = signals(d4,ref); L=L&F[trend][0]; S=S&F[trend][1]; L[-1]=S[-1]=False
    idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
    o_=np.argsort(idx); idx,side=idx[o_],side[o_]
    stop=np.maximum(np.where(side>0,(c[idx]-l[idx])/c[idx],(h[idx]-c[idx])/c[idx]),1e-4)
    r=simmany(o,h,l,c,idx,side,stop,float(k),hold,cost)
    return pd.DataFrame(dict(t=d4.index[idx], i=idx, stop=stop, r=r))
def equity(tr, start=10_000, risk=0.01, maxlev=3.0, one_at_a_time=True, hold=24):
    eq=start; peak=start; mdd=0; rows=[]; busy_until=-1
    for _,x in tr.iterrows():
        if one_at_a_time and x.i <= busy_until: continue
        lev=min(risk/x.stop, maxlev); pnl=eq*lev*x.r; eq+=pnl; peak=max(peak,eq); mdd=max(mdd,(peak-eq)/peak)
        rows.append((x.t, pnl, eq, lev)); busy_until=x.i+hold
    e=pd.DataFrame(rows,columns=['t','pnl','bal','lev']).set_index('t'); return e, mdd
for name,ref,trend in [("NEW: 50-bar grab + EMA200",50,'trend200'),("NEW: 40-bar grab + EMA200",40,'trend200'),("~your SFP leg: 20-bar grab + EMA50/200",20,'ema50>200')]:
    tr=book(ref,trend)
    for per,lo,hi in [("2018-26",'2018','2027'),("2022-26 (test)",'2022','2027')]:
        t=tr[(tr.t>=lo)&(tr.t<hi)]
        e,mdd=equity(t)
        yrs=(e.index[-1]-e.index[0]).days/365.25
        cagr=(e.bal.iloc[-1]/10_000)**(1/yrs)-1
        print(f"{name:<40} {per:<15} trades={len(e):>3} end=${e.bal.iloc[-1]:>8,.0f} CAGR={cagr*100:+5.1f}% maxDD={mdd*100:4.1f}% avg lev={e.lev.mean():.2f}x win={(e.pnl>0).mean()*100:.0f}%")
    if ref==50:
        e,_=equity(tr); print("   yearly $ on $10k compounding:", e.pnl.groupby(e.index.year).sum().round(0).astype(int).to_dict())
a=set(book(50,'trend200').i); b=book(20,'ema50>200').i.values
near=sum(any(abs(x-y)<=6 for y in b) for x in a)
print(f"\nOverlap: {near} of {len(a)} 50-bar-grab signals fire within 24h of a 20-bar SFP-style signal")
