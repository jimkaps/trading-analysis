"""Test 6: open interest (liquidation flushes, grab+OI drop, crowding). Test 7: order-book depth imbalance.
Uses the Binance USDT-M perpetual (where OI and depth live)."""
import sys, os, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import of
from of import *
which=sys.argv[1:]
m=load_1m("perp")
EX=[(1,12),(2,24),(3,48),(0,6)]
def grabs(b,N):
    h,l,c=b.high.values,b.low.values,b.close.values
    rh=b.high.rolling(N).max().shift(1).values; rl=b.low.rolling(N).min().shift(1).values
    L=(l<rl)&(c>rl); S=(h>rh)&(c<rh); X=L&S
    return L&~X, S&~X
def run_sets(b, sets, title, rows_out=None):
    rows=[]; h,l,c,atr=b.high.values,b.low.values,b.close.values,b.atr.values
    for name,L,S in sets:
        L=L.copy(); S=S.copy(); L[-1]=S[-1]=False
        idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
        stop=np.where(side>0,l[idx]-0.25*atr[idx],h[idx]+0.25*atr[idx])
        evaluate(b,idx,side,stop,EX,name,rows,min_n=25)
    full=np.ones(len(b),bool)
    R=report(rows,title,pools=lambda s:(full,full),b=b,top=8)
    return R

if "oi" in which:
    of.SPLIT=pd.Timestamp("2023-01-01",tz="UTC")
    oi=pd.read_parquet(f"{D}/metrics.parquet")
    oi["t"]=pd.to_datetime(oi.create_time,utc=True); oi=oi.drop_duplicates("t").set_index("t").sort_index()
    for rule in ["4h","1h"]:
        b=bars(m[m.index>="2020-09-01"],rule)
        end=b.index+pd.Timedelta(rule)
        o_end=oi.sum_open_interest.reindex(end,method="ffill").values; o_beg=oi.sum_open_interest.reindex(b.index,method="ffill").values
        doi=o_end/o_beg-1
        ls=oi.count_long_short_ratio.reindex(end,method="ffill").values; ls_z=((pd.Series(ls)-pd.Series(ls).rolling(180).mean())/pd.Series(ls).rolling(180).std()).values
        tk=oi.sum_taker_long_short_vol_ratio.reindex(end,method="ffill").values
        c,atr=b.close.values,b.atr.values; ret=(c-b.open.values)/atr; up=c>b.ema200.values
        sets=[]
        for N in [10,20,50]:
            L,S=grabs(b,N)
            sets.append((f"{rule} grab{N} plain",L,S))
            for x in [0.005,0.01,0.02]:
                sets.append((f"{rule} grab{N} + OI drop>{x*100:.1f}%",L&(doi<-x),S&(doi<-x)))
                sets.append((f"{rule} grab{N} + OI drop>{x*100:.1f}% + trend",L&(doi<-x)&up,S&(doi<-x)&~up))
        for k in [1.0,1.5,2.5]:
            for x in [0.01,0.02,0.04]:
                sets.append((f"{rule} flush-fade move>{k}ATR OI drop>{x*100:.0f}%",(ret<-k)&(doi<-x),(ret>k)&(doi<-x)))
                sets.append((f"{rule} OI-build-follow move>{k}ATR OI up>{x*100:.0f}%",(ret>k)&(doi>x),(ret<-k)&(doi>x)))
        for z in [1.5,2.0,2.5]:
            sets.append((f"{rule} crowding-contrarian L/S z>{z}",ls_z<-z,ls_z>z))
            sets.append((f"{rule} crowding-follow L/S z>{z}",ls_z>z,ls_z<-z))
        run_sets(b,sets,f"TEST 6 [perp] {rule}: open interest (search 2020-09..2022 | test 2023-26)")

if "depth" in which:
    of.SPLIT=pd.Timestamp("2025-01-01",tz="UTC")
    dp=pd.read_parquet(f"{D}/bookDepth.parquet")
    print("depth levels:",sorted(dp.percentage.unique()))
    dp["t"]=pd.to_datetime(dp.timestamp,utc=True).dt.floor("min")
    pv=dp.pivot_table(index="t",columns="percentage",values="notional",aggfunc="last")
    imb={}
    for k in [1.0,2.0,5.0]:
        if -k in pv and k in pv: imb[k]=np.log(pv[-k]/pv[k])     # >0 = more bids than asks within k%
    I=pd.DataFrame(imb)
    for rule in ["4h","1h"]:
        b=bars(m[m.index>="2023-01-01"],rule)
        end=b.index+pd.Timedelta(rule)
        Ib=I.resample(rule).mean().reindex(b.index)   # mean imbalance during the bar (known at its close)
        c,atr=b.close.values,b.atr.values
        # 7a: does imbalance predict the next bars' return? quintiles, in vs out of sample
        print(f"\n===== TEST 7a [perp] {rule}: book imbalance quintile -> next-bar returns (bp), 2023-24 | 2025-26 =====")
        for k in I.columns:
            z=((Ib[k]-Ib[k].rolling(180).mean())/Ib[k].rolling(180).std())
            for H in [1,6]:
                fwd=pd.Series(c,index=b.index).shift(-H)/pd.Series(c,index=b.index)-1
                df=pd.DataFrame(dict(z=z,f=fwd*1e4)).dropna()
                df["q"]=pd.qcut(df.z,5,labels=[1,2,3,4,5])
                a=df[df.index<of.SPLIT].groupby("q",observed=True).f.mean(); o=df[df.index>=of.SPLIT].groupby("q",observed=True).f.mean()
                print(f"  ±{k:.0f}% depth, next {H} bars:  Q1..Q5 in={a.round(1).tolist()}  out={o.round(1).tolist()}  (Q5-Q1 in {a.iloc[-1]-a.iloc[0]:+.1f}, out {o.iloc[-1]-o.iloc[0]:+.1f})")
        sets=[]
        for k in I.columns:
            z=((Ib[k]-Ib[k].rolling(180).mean())/Ib[k].rolling(180).std()).values
            for th in [1.0,1.5,2.0]:
                sets.append((f"{rule} depth±{k:.0f}% follow z>{th}",z>th,z<-th))
                sets.append((f"{rule} depth±{k:.0f}% fade z>{th}",z<-th,z>th))
            for N in [20,50]:
                L,S=grabs(b,N)
                sets.append((f"{rule} grab{N} plain",L,S))
                sets.append((f"{rule} grab{N} + book supports (z>0.5)",L&(z>0.5),S&(z<-0.5)))
                sets.append((f"{rule} grab{N} + book against (z<-0.5)",L&(z<-0.5),S&(z>0.5)))
        run_sets(b,sets,f"TEST 7b [perp] {rule}: book-depth signals & grab filter (search 2023-24 | test 2025-26)")
