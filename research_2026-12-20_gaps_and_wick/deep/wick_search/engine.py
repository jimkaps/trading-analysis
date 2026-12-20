import os,itertools
import numpy as np, pandas as pd
from numba import njit
H_=os.path.dirname(os.path.abspath(__file__))
OLD=['BTC','ETH','SOL']; NEW='BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX MATIC'.split()
T23=int(pd.Timestamp('2023-01-01').timestamp())
LAGS=[1,3,5,15]; DIST=[('pct',v) for v in (1,1.25,1.5,1.75,2,2.5,3,4)]+[('sd',v) for v in (12,16,24,32)]; HOLD=[5,15,30,60,120,240]; TP=[0.0,0.5,1.0]
GRID=list(itertools.product(LAGS,DIST,HOLD,TP)); FROZEN=(1,('pct',2),60,0.0)
def load(c,folder='data'):
    z=np.load(f'{H_}/{folder}/{c}.npz'); t,o,h,l,c_=(z[k] for k in 'tohlc')
    r=np.r_[np.nan,np.diff(np.log(c_))]; sd=pd.Series(r).rolling(1440,min_periods=600).std().shift(1).to_numpy()
    return dict(t=t,o=o,h=h,l=l,c=c_,sd=sd)
def dist(b,d): return np.full(len(b['c']),d[1]/100) if d[0]=='pct' else np.maximum(0.0075,d[1]*b['sd'])
@njit(cache=True)
def sim(t,H,L,C,X,a,h,tp,thr,side,t0,t1,tk,mk):
    """side 1 = buy below, -1 = sell above. Returns fill index, exit index, net bp, worst adverse % while open."""
    n=len(C); E=[0]; Q=[0]; R=[0.0]; M=[0.0]; E.clear();Q.clear();R.clear();M.clear()
    i=max(a,1)
    while i<n-h-1:
        if t[i]<t0: i+=1; continue
        if t[i]>=t1: break
        x=X[i]
        if not(x>0) or t[i]-t[i-a]>a*60+600: i+=1; continue          # skip after data holes
        ref=C[i-a]; lim=ref*(1-side*x)
        if side*(C[i-1]-lim)<=0: i+=1; continue                         # a post-only order could not rest there
        hit=(L[i]<=lim*(1-thr)) if side==1 else (H[i]>=lim*(1+thr))
        if not hit: i+=1; continue
        tgt=lim+tp*(ref-lim); j=i+h; net=side*(C[j]/lim-1)*1e4-(mk+tk); w=side*((L[i] if side==1 else H[i])/lim-1)
        for k in range(i+1,i+h+1):
            w=min(w,side*((L[k] if side==1 else H[k])/lim-1))
            if tp>0 and ((H[k]>=tgt*(1+thr)) if side==1 else (L[k]<=tgt*(1-thr))):
                j=k; net=side*(tgt/lim-1)*1e4-2*mk; break
        E.append(i);Q.append(j);R.append(net);M.append(w*100); i=j+1
    return np.array(E),np.array(Q),np.array(R),np.array(M)
def go(b,p,t0=0,t1=2**40,thr=1e-4,side=1,tk=6.0,mk=1.0,X=None):
    a,d,h,tp=p; X=dist(b,d) if X is None else X
    return sim(b['t'],b['h'],b['l'],b['c'],X,a,h,tp,thr,side,t0,t1,tk,mk)
def ct(r,day):
    """mean and t clustered by day"""
    r=np.asarray(r,float)
    if len(r)<10: return (r.mean() if len(r) else np.nan),np.nan
    m=r.mean(); _,k=np.unique(day,return_inverse=True); u=np.bincount(k,r-m); return m,m/(np.sqrt((u**2).sum())/len(r))
def trades(B,coins,p,**kw):
    o=[]
    for c in coins:
        e,q,r,m=go(B[c],p,**kw); t=B[c]['t']
        o.append(pd.DataFrame(dict(coin=c,t=t[e],x=t[q],net=r,mae=m)))
    d=pd.concat(o,ignore_index=True); d['day']=d.t//86400; d['year']=pd.to_datetime(d.t,unit='s').dt.year; return d
