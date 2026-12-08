"""BB breakout parameter search with plateau selection and walk-forward. Binance spot 1m 2018-Oct 2026 (exact OHLC).
Metric per period: R/yr (1% risk, not compounded), max drawdown in R, MAR = R/yr / maxDD."""
import sys, os, itertools, numpy as np, pandas as pd
from numba import njit
from multiprocessing import Pool
D=os.environ["DATA"]; OUT=os.environ["OUT"]; MKT=os.environ.get("MKT","spot")
TAKER=0.0006; MAKER=0.0002
m=pd.read_parquet(f"{D}/{MKT}_1m.parquet")[["open","high","low","close"]]
O,H,L,C=(m[c].to_numpy(float) for c in ["open","high","low","close"]); TIDX=m.index
YEARS=list(range(TIDX[0].year,2027))

@njit(cache=True)
def run(ent, epx, fee, dirs, dist, H, L, C, O, mid, mode, max_min):
    n=len(C); k=len(ent); R=np.full(k,np.nan); xjs=np.full(k,-1,np.int64); busy=-1
    for s in range(k):
        p=ent[s]
        if p<0 or p>=n or p<=busy or not dist[s]>0: continue
        d=dirs[s]; e=epx[s]; stop=e-d*dist[s]; ext=e; end=min(p+max_min,n); xj=end-1; x=C[end-1]
        for j in range(p,end):
            if j>p:
                if mode==1:
                    mm=mid[j-1]
                    if d>0 and mm>stop: stop=mm
                    elif d<0 and mm<stop: stop=mm
                elif mode==0:
                    if d>0:
                        ext=max(ext,H[j-1]); stop=max(stop,ext-dist[s])
                    else:
                        ext=min(ext,L[j-1]); stop=min(stop,ext+dist[s])
            if d>0 and L[j]<=stop: x=min(O[j],stop) if j>p else stop; xj=j; break
            if d<0 and H[j]>=stop: x=max(O[j],stop) if j>p else stop; xj=j; break
        net=d*(x/e-1)-fee[s]-0.0006
        R[s]=net/(dist[s]/e) if dist[s]/e>=1/300 else net*3*100   # leverage capped at 3x at 1% risk
        xjs[s]=xj; busy=xj
    return R, xjs

@njit(cache=True)
def entries(se, dirs, mode, W, off, O, H, L, n):
    k=len(se); ent=np.full(k,-1,np.int64); px=np.full(k,np.nan); fee=np.full(k,0.0006)
    for t in range(k):
        a=se[t]+1
        if a+W>=n: continue
        ref=O[a]
        if mode==0: ent[t]=a; px[t]=ref; continue
        lvl=ref*(1-dirs[t]*off); hit=-1
        for j in range(a,a+W):
            if (dirs[t]>0 and L[j]<lvl) or (dirs[t]<0 and H[j]>lvl): hit=j; break
        if hit>=0: ent[t]=hit; px[t]=lvl; fee[t]=0.0002
        else: ent[t]=a+W; px[t]=O[a+W]
    return ent,px,fee

TFS=[30,60,120,240]; LENS=[10,20,30,40,50]; KS=[2.0,2.25,2.5,2.75,3.0,3.5]
SLS=[1.0,1.5,2.0,3.0]; MODES=[1,0]; TSTOPS=[25,50,100]; TRENDS=[0,1]; ENTRY=[0,1]

def sig_sets(args):
    tf,ln=args
    b=m.resample(f"{tf}min").agg(dict(open="first",high="max",low="min",close="last")).dropna()
    e=np.searchsorted(TIDX.values,(b.index+pd.Timedelta(minutes=tf)).values)-1
    pc=b.close.shift(); tr=pd.concat([b.high-b.low,(b.high-pc).abs(),(b.low-pc).abs()],axis=1).max(axis=1)
    atr=tr.rolling(14).mean().to_numpy(); ema=b.close.ewm(span=200,adjust=False).mean().to_numpy()
    mid=b.close.rolling(ln).mean(); sd=b.close.rolling(ln).std(ddof=0)
    mid1m=np.full(len(m),np.nan); ok=e>=0; mid1m[e[ok]]=mid.to_numpy()[ok]; mid1m=pd.Series(mid1m).ffill().to_numpy()
    out=[]
    for k in KS:
        up,dn=mid+k*sd,mid-k*sd
        lg=((b.close>up)&~(b.close.shift()>up.shift())).to_numpy(); sh=((b.close<dn)&~(b.close.shift()<dn.shift())).to_numpy()
        for trend in TRENDS:
            l_,s_=lg.copy(),sh.copy()
            if trend: l_&=b.close.to_numpy()>ema; s_&=b.close.to_numpy()<ema
            sel=np.where(l_|s_)[0]; sel=sel[sel>=200]
            dirs=np.where(l_[sel],1,-1).astype(np.int64); se=e[sel].astype(np.int64)
            for en in ENTRY:
                ent,px,fee=entries(se,dirs,en,15,0.001,O,H,L,len(C))
                for sl in SLS:
                    dist=(sl*atr[sel]).astype(float)
                    for mode in MODES:
                        for ts in TSTOPS:
                            R,xj=run(ent,px,fee,dirs,dist,H,L,C,O,mid1m,mode,ts*tf)
                            u=~np.isnan(R)
                            yrs=TIDX[np.minimum(xj[u],len(C)-1)].year
                            out.append(((tf,ln,k,sl,mode,ts,trend,en), yrs.values.astype(np.int16), R[u].astype(np.float32),
                                        TIDX[np.minimum(xj[u],len(C)-1)].values.astype("datetime64[D]")))
    return out

def period_stats(days, R, lo, hi):
    """lo/hi are years inclusive."""
    y=days.astype("datetime64[Y]").astype(int)+1970
    sel=(y>=lo)&(y<=hi); r=R[sel]; d=days[sel]
    nyrs=hi-lo+1 if hi<2026 else (hi-lo)+10/12
    if len(r)<5: return dict(n=len(r),Ryr=np.nan,dd=np.nan,mar=np.nan)
    o=np.argsort(d,kind="stable"); cum=np.cumsum(r[o]); dd=np.max(np.maximum.accumulate(np.r_[0,cum])[1:]-cum)
    return dict(n=len(r),Ryr=r.sum()/nyrs,dd=max(dd,1.0),mar=r.sum()/nyrs/max(dd,1.0))

if __name__=="__main__":
    with Pool(4) as p: res=[x for chunk in p.map(sig_sets,list(itertools.product(TFS,LENS))) for x in chunk]
    import pickle; pickle.dump(res,open(f"{OUT}/bbopt_{MKT}.pkl","wb"))
    print("configs:",len(res))
