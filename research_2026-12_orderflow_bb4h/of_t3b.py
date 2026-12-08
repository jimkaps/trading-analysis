import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of import *
m=load_1m("spot"); EX=[(1,12),(2,24),(3,48),(0,3)]
for rule in ["4h","1h","15min"]:
    b=bars(m,rule); h,l,c,o,atr=b.high.values,b.low.values,b.close.values,b.open.values,b.atr.values
    dr=b.dratio.values; vr=b.vrel.values; rows=[]
    rng_=h-l; pos=(c-l)/np.where(rng_>0,rng_,np.nan); move=(c-pd.Series(c).shift(4).values)/atr
    for qq in [0.8,0.9]:
        q=pd.Series(np.abs(dr)).rolling(200).quantile(qq).shift(1).values
        for vth in [1.5,2.0]:
            for body in [0.3,0.5]:
                ab=(vr>vth)&(np.abs(c-o)<body*atr)&(np.abs(dr)>q)
                for name,L,S in [("absorption-fade",ab&(dr<0),ab&(dr>0)),("absorption-follow",ab&(dr>0),ab&(dr<0))]:
                    idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
                    stop=np.where(side>0,l[idx]-0.25*atr[idx],h[idx]+0.25*atr[idx])
                    evaluate(b,idx,side,stop,EX,f"{rule} {name} |d|>q{int(qq*100)} vol>{vth}x body<{body}",rows,min_n=20)
            for mv in [1.5,2.5]:
                eu=(move>mv)&(dr>q)&(pos<0.5)&(vr>vth); ed=(move<-mv)&(-dr>q)&(pos>0.5)&(vr>vth)
                for name,L,S in [("exhaustion-fade",ed,eu),("exhaustion-follow",eu,ed)]:
                    idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
                    stop=np.where(side>0,l[idx]-0.25*atr[idx],h[idx]+0.25*atr[idx])
                    evaluate(b,idx,side,stop,EX,f"{rule} {name} move>{mv}ATR |d|>q{int(qq*100)} vol>{vth}x",rows,min_n=20)
    full=np.ones(len(b),bool)
    report(rows,f"TEST 3b [spot] {rule}: absorption / exhaustion",pools=lambda s:(full,full),b=b,top=6)
