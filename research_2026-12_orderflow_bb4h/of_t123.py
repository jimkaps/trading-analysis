"""Tests 1-3: grabs + order flow, CVD divergence, absorption/exhaustion bars."""
import sys, os, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of import *
mkt = sys.argv[1] if len(sys.argv)>1 else "spot"
m = load_1m(mkt); mt = m.index.values; md = m.delta.values; mv = m.volume.values; ml = m.low.values; mh = m.high.values
EX = [(1,12),(2,24),(3,48),(0,6)]

def grab_features(b, rule, N):
    h,l,c = b.high.values,b.low.values,b.close.values
    rh = b.high.rolling(N).max().shift(1).values; rl = b.low.rolling(N).min().shift(1).values
    L = (l<rl)&(c>rl)&~((h>rh)&(c<rh)); S = (h>rh)&(c<rh)&~((l<rl)&(c>rl))
    idx = np.r_[np.where(L)[0],np.where(S)[0]]; side = np.r_[np.ones(L.sum()),-np.ones(S.sum())]
    starts = np.searchsorted(mt, b.index.values[idx]); ends = np.searchsorted(mt, (b.index[idx]+pd.Timedelta(rule)).values)
    agg=np.full(len(idx),np.nan); rec=agg.copy(); wv=agg.copy()
    for t,(i,s,a,e) in enumerate(zip(idx,side,starts,ends)):
        if e-a<2: continue
        if s>0:
            w = ml[a:e] < rl[i]; ext = a+np.argmin(ml[a:e])
        else:
            w = mh[a:e] > rh[i]; ext = a+np.argmax(mh[a:e])
        vw = mv[a:e][w].sum(); vb = mv[a:e].sum()
        agg[t] = -s*md[a:e][w].sum()/vw if vw>0 else np.nan          # aggression INTO the level (+ = sellers hit the low)
        vp = mv[ext+1:e].sum(); rec[t] = s*md[ext+1:e].sum()/vp if vp>0 else 0   # flow after the extreme (+ = with trade)
        wv[t] = vw/vb if vb>0 else np.nan                            # share of bar volume traded beyond the level
    # CVD divergence: net delta since the prior N-bar extreme bar is in the trade's favour
    cvd = b.cvd.values
    jl = b.low.rolling(N).apply(np.argmin,raw=True).shift(1).values; jh = b.high.rolling(N).apply(np.argmax,raw=True).shift(1).values
    div = np.zeros(len(idx),bool)
    for t,(i,s) in enumerate(zip(idx,side)):
        j = jl[i] if s>0 else jh[i]
        if np.isnan(j): continue
        jj = int(i-N+j)
        div[t] = s*(cvd[i]-cvd[jj])>0
    F = dict(agg=agg>0.10, rec=rec>0.05, absorb=(-side*b.dratio.values[idx])>0, heavy=wv>0.30, cvddiv=div,
             trend=np.where(side>0, c[idx]>b.ema200.values[idx], c[idx]<b.ema200.values[idx]))
    return idx, side, F

def test1(b, rule, tf, rows):
    h,l,c,atr = b.high.values,b.low.values,b.close.values,b.atr.values
    names=["agg","rec","absorb","heavy","cvddiv","trend"]
    combos=[()]+[(x,) for x in names]+list(itertools.combinations(names,2))
    for N in [10,20,50]:
        idx,side,F = grab_features(b, rule, N)
        for combo in combos:
            msk=np.ones(len(idx),bool)
            for f in combo: msk&=F[f]
            for buf in [0,0.25]:
                ii,ss=idx[msk],side[msk]
                stop=np.where(ss>0,l[ii]-buf*atr[ii],h[ii]+buf*atr[ii])
                evaluate(b,ii,ss,stop,EX,f"{tf} grab{N} {'+'.join(combo) or 'plain'} buf{buf}",rows)

def pools_for(b):
    up = (b.close>b.ema200).values; dn=~up; allb=np.ones(len(b),bool)
    return lambda setup: (up,dn) if "trend" in setup else (allb,allb)

def test2(b, tf, rows):
    """CVD divergence at new N-bar extremes vs the same extremes without the divergence condition."""
    h,l,c,atr,cvd = b.high.values,b.low.values,b.close.values,b.atr.values,b.cvd.values
    for N in [10,20,50]:
        rl=b.low.rolling(N).min().shift(1).values; rh=b.high.rolling(N).max().shift(1).values
        jl=b.low.rolling(N).apply(np.argmin,raw=True).shift(1).values; jh=b.high.rolling(N).apply(np.argmax,raw=True).shift(1).values
        newlo=l<rl; newhi=h>rh
        for mode in ["divergence","price-only"]:
            L=newlo.copy(); S=newhi.copy()
            if mode=="divergence":
                ar=np.arange(len(c))
                jjL=np.where(np.isnan(jl),0,ar-N+np.nan_to_num(jl)).astype(int); jjH=np.where(np.isnan(jh),0,ar-N+np.nan_to_num(jh)).astype(int)
                L&=(cvd-cvd[jjL])>0; S&=(cvd-cvd[jjH])<0
            L&=~S
            idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
            stop=np.where(side>0,l[idx]-0.25*atr[idx],h[idx]+0.25*atr[idx])
            evaluate(b,idx,side,stop,EX,f"{tf} new{N}-extreme {mode}",rows)

def test3(b, tf, rows):
    h,l,c,o,atr = b.high.values,b.low.values,b.close.values,b.open.values,b.atr.values
    dr=b.dratio.values; vr=b.vrel.values
    q=pd.Series(np.abs(dr)).rolling(200).quantile(0.9).shift(1).values
    rng_=h-l; pos=(c-l)/np.where(rng_>0,rng_,np.nan)
    move=(c-pd.Series(c).shift(4).values)/atr
    for vth in [1.5,2.0,3.0]:
        absorb=(vr>vth)&(np.abs(c-o)<0.3*atr)&(np.abs(dr)>q)
        exh_up=(move>2)&(dr>q)&(pos<0.5)&(vr>vth); exh_dn=(move<-2)&(-dr>q)&(pos>0.5)&(vr>vth)
        for name,L,S in [("absorption-fade",absorb&(dr<0),absorb&(dr>0)),("absorption-follow",absorb&(dr>0),absorb&(dr<0)),
                         ("exhaustion-fade",exh_dn,exh_up)]:
            idx=np.r_[np.where(L)[0],np.where(S)[0]]; side=np.r_[np.ones(L.sum()),-np.ones(S.sum())]
            stop=np.where(side>0,l[idx]-0.25*atr[idx],h[idx]+0.25*atr[idx])
            evaluate(b,idx,side,stop,EX,f"{tf} {name} vol>{vth}x",rows,min_n=20)

allp=lambda s:(np.ones(1,bool),)  # placeholder
for rule,tf in [("4h","4h"),("1h","1h")]:
    b=bars(m,rule); full=np.ones(len(b),bool)
    r1=[]; test1(b,rule,tf,r1); report(r1,f"TEST 1 [{mkt}] {tf}: liquidity grab + order-flow filters",pools=pools_for(b),b=b,top=10)
    r2=[]; test2(b,tf,r2); R2=report(r2,f"TEST 2 [{mkt}] {tf}: CVD divergence at new extremes",pools=lambda s:(full,full),b=b,top=6)
    print(R2[["setup","exit","n_is","R_is","n_oos","R_oos","t_oos","cagr_oos"]].round(3).to_string(index=False))
    r3=[]; test3(b,tf,r3); R3=report(r3,f"TEST 3 [{mkt}] {tf}: absorption / exhaustion bars",pools=lambda s:(full,full),b=b,top=6)
    pd.DataFrame(r1+r2+r3).drop(columns=[c for c in ["_idx","_side","_stop"]]).to_csv(f"{os.environ['OUT']}/of_t123_{mkt}_{tf}.csv",index=False)
