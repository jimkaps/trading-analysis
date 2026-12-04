"""Test 5: order flow for entry timing. Signals: 4h/1h grabs (all, and trend-aligned) + 4h 'SFP-proxy'.
For each signal, compare the entry price of different timing rules vs a market order at the bar close.
Positive bp = better price for the trade. Every rule always ends up filled (fallback = market at the deadline)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of import *
m=load_1m("spot"); mt=m.index.values; mc=m.close.values; mo=m.open.values; md=m.delta.values; mv=m.volume.values
def sigs(b,N,trend):
    h,l,c=b.high.values,b.low.values,b.close.values
    rh=b.high.rolling(N).max().shift(1).values; rl=b.low.rolling(N).min().shift(1).values
    L=(l<rl)&(c>rl); S=(h>rh)&(c<rh); X=L&S; L&=~X; S&=~X
    if trend: L&=c>b.ema200.values; S&=c<b.ema200.values
    idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
    return idx,side
rows=[]
for rule in ["4h","1h"]:
    b=bars(m,rule); dur=pd.Timedelta(rule)
    for N,trend in [(20,False),(20,True),(50,True)]:
        idx,side=sigs(b,N,trend)
        T=np.searchsorted(mt,(b.index[idx]+dur).values)   # first minute after the signal bar
        ok=T+61<len(mc); idx,side,T=idx[ok],side[ok],T[ok]
        ref=mo[T]  # market order at the close ~ open of the next minute
        res={}
        for W in [5,15,30,60]:
            res[f"wait {W}m"]=side*(ref-mc[T+W-1])/ref*1e4
            pxp=np.empty(len(T))
            for t,(s,a) in enumerate(zip(side,T)):
                better=np.where(s*(ref[t]-mc[a:a+W])>0)[0]; pxp[t]=mc[a+better[0]] if len(better) else mc[a+W-1]
            res[f"pullback only within {W}m"]=side*(ref-pxp)/ref*1e4
            for th in [0.0,0.2]:
                px=np.empty(len(T))
                for t,(s,a) in enumerate(zip(side,T)):
                    dd=s*md[a:a+W]/np.maximum(mv[a:a+W],1e-9)
                    hit=np.where(dd>th)[0]
                    px[t]=mc[a+hit[0]] if len(hit) else mc[a+W-1]
                res[f"delta>{th} within {W}m"]=side*(ref-px)/ref*1e4
                px2=np.empty(len(T))
                for t,(s,a) in enumerate(zip(side,T)):
                    dd=s*md[a:a+W]/np.maximum(mv[a:a+W],1e-9); better=s*(ref[t]-mc[a:a+W])>0
                    hit=np.where((dd>th)&better)[0]
                    px2[t]=mc[a+hit[0]] if len(hit) else mc[a+W-1]
                res[f"pullback+delta>{th} within {W}m"]=side*(ref-px2)/ref*1e4
        isin=np.asarray(b.index[idx]<SPLIT)
        for k,v in res.items():
            rows.append(dict(signals=f"{rule} grab{N}{' +trend' if trend else ''}",rule=k,n_is=isin.sum(),bp_is=v[isin].mean(),t_is=tstat(v[isin]),
                             n_oos=(~isin).sum(),bp_oos=v[~isin].mean(),t_oos=tstat(v[~isin])))
R=pd.DataFrame(rows); pd.set_option("display.width",200)
print("Entry-price gain vs market at the bar close (bp; + = better). 2018-21 | 2022-26")
for s,g in R.groupby("signals",sort=False):
    print(f"\n{s}  (n={g.n_is.iloc[0]} | {g.n_oos.iloc[0]})")
    print(g[g.rule.str.contains("60m|30m")].sort_values("rule")[["rule","bp_is","t_is","bp_oos","t_oos"]].round(2).to_string(index=False))
R.to_csv(f"{os.environ['OUT']}/of_t5.csv",index=False)
