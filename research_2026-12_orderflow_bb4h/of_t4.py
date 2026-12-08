"""Test 4: footprint stacked imbalances (2021-26, from 1s data) and daily volume-profile levels (2018-26, from 1m).
Trades are limit entries at the level, simulated on 1-minute bars; stop/target touched in the entry minute = stop.
Control: identical rules at random levels (same width / same distance), so we see whether the LEVEL matters."""
import sys, os, glob, numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of import load_1m, tstat, D
COST=0.0012; LB=np.log1p(0.0005); rng=np.random.default_rng(3)
m=load_1m("spot"); mt=m.index.values.astype("datetime64[m]").astype(np.int64); mh,ml,mc=m.high.values,m.low.values,m.close.values

@njit(cache=True)
def limit_trade(mh,ml,mc,a,e,side,entry,stop,k,maxhold,cost):
    for i in range(a,e):
        if (side>0 and ml[i]<=entry) or (side<0 and mh[i]>=entry):
            risk=abs(entry-stop); tg=entry+side*k*risk; cR=cost*entry/risk
            for j in range(i,min(i+maxhold,len(mc))):
                if side>0:
                    if ml[j]<=stop: return -1.0-cR
                    if j>i and mh[j]>=tg: return k-cR
                else:
                    if mh[j]>=stop: return -1.0-cR
                    if j>i and ml[j]<=tg: return k-cR
            j=min(i+maxhold,len(mc))-1
            return side*(mc[j]-entry)/risk-cR
    return np.nan

def run(trades, label, split, ks=(1,2,3), maxhold=1440):
    """trades: DataFrame with columns t0 (minute idx start), t1 (end of entry window), side, entry, stop, ctl (bool)"""
    out=[]
    for k in ks:
        r=np.array([limit_trade(mh,ml,mc,int(a),int(e),s,en,st,float(k),maxhold,COST) for a,e,s,en,st in trades[["a","e","side","entry","stop"]].values])
        trades[f"r{k}"]=r
        for per,sel in [("in",trades.when<split),("out",trades.when>=split)]:
            for ctl in [False,True]:
                x=r[(sel&(trades.ctl==ctl)).values]; x=x[~np.isnan(x)]
                out.append(dict(setup=label,target=f"{k}R",period=per,kind="control" if ctl else "LEVEL",n=len(x),R=x.mean() if len(x) else np.nan,t=tstat(x)))
    R=pd.DataFrame(out).pivot_table(index=["setup","target","period"],columns="kind",values=["n","R","t"]).round(3)
    return R

def minute_idx(ts): return np.searchsorted(mt, np.asarray(ts,dtype="datetime64[m]").astype(np.int64))

pd.set_option("display.width",220)
# ---------- 4a stacked imbalances ----------
if "stack" in sys.argv:
    fp=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{D}/fp/fp_*.parquet"))])
    rows=[]
    for hour,g in fp.groupby("hour",sort=True):
        g=g.set_index("bin").sort_index(); full=np.arange(g.index.min(),g.index.max()+1)
        g=g.reindex(full,fill_value=0.0); buy=g.buy.values; sell=g.sell.values; tot=buy+sell
        if len(full)<6: continue
        thr=np.median(tot[tot>0])
        bi=np.zeros(len(full),bool); si=np.zeros(len(full),bool)
        bi[1:]=(buy[1:]>=3*np.maximum(sell[:-1],1e-9))&(buy[1:]>thr*0.5)      # diagonal buy imbalance
        si[:-1]=(sell[:-1]>=3*np.maximum(buy[1:],1e-9))&(sell[:-1]>thr*0.5)  # diagonal sell imbalance
        for arr,side in [(bi,1),(si,-1)]:
            run_=0
            for p in range(len(arr)+1):
                if p<len(arr) and arr[p]: run_+=1; continue
                if run_>=3:
                    lo,hi=full[p-run_],full[p-1]
                    rows.append((hour,side,lo,hi,run_,full[0],full[-1]))
                run_=0
    Z=pd.DataFrame(rows,columns=["hour","side","lo","hi","w","hmin","hmax"])
    print(f"stacked-imbalance zones: {len(Z)} ({(Z.side>0).sum()} buy, {(Z.side<0).sum()} sell), hours with data: {fp.hour.nunique()}")
    tr=[]
    for hour,side,lo,hi,w,hmin,hmax in Z.values:
        t_end=pd.Timestamp((hour+1)*3600,unit="s",tz="UTC")
        a=minute_idx([t_end])[0]; e=min(a+24*60,len(mc)-1)
        if a>=len(mc)-1: continue
        close=mc[a-1]
        for ctl in [False,True]:
            if ctl:
                lo_=rng.integers(hmin,max(hmin+1,hmax-w+2)); hi_=lo_+w-1
            else: lo_,hi_=lo,hi
            zlo,zhi=np.exp(lo_*LB),np.exp((hi_+1)*LB)
            if side>0:
                if close<=zhi: continue
                entry,stop=zhi,zlo*(1-0.001)
            else:
                if close>=zlo: continue
                entry,stop=zlo,zhi*(1+0.001)
            tr.append(dict(when=t_end,a=a,e=e,side=float(side),entry=entry,stop=stop,ctl=ctl))
    T=pd.DataFrame(tr)
    print("\n===== TEST 4a [spot, 1s footprint] stacked imbalances (>=3 diagonal 3:1 levels), retest within 24h; 2021-23 | 2024-26 =====")
    print(run(T,"stacked imbalance retest",pd.Timestamp("2024-01-01",tz="UTC")).to_string())

# ---------- 4b daily volume profile ----------
if "profile" in sys.argv:
    LB2=np.log1p(0.001)
    d=m[["close","volume","high","low"]].copy(); d["day"]=d.index.floor("D"); d["bin"]=np.floor(np.log(d.close)/LB2).astype(np.int64)
    daily=m.resample("D").agg(dict(open="first",high="max",low="min",close="last")).dropna()
    tr_=pd.concat([daily.high-daily.low,(daily.high-daily.close.shift()).abs(),(daily.low-daily.close.shift()).abs()],axis=1).max(axis=1)
    datr=(tr_.rolling(14).mean()/daily.close)
    prof={}
    for day,g in d.groupby("day"):
        v=g.groupby("bin").volume.sum().sort_index()
        poc=v.idxmax(); tot=v.sum(); inc={poc}; acc=v[poc]; lo=hi=poc; bins=v.index.values
        while acc<0.7*tot:
            up=v.get(hi+1,0)+v.get(hi+2,0); dn=v.get(lo-1,0)+v.get(lo-2,0)
            if up==0 and dn==0: break
            if up>=dn: acc+=up; hi+=2
            else: acc+=dn; lo-=2
        prof[day]=(np.exp((poc+0.5)*LB2),np.exp((hi+1)*LB2),np.exp(lo*LB2))
    P=pd.DataFrame(prof,index=["poc","vah","val"]).T
    days=P.index[15:-1]; tr=[]
    dists={"val":[],"vah":[],"poc":[]}
    nxt={dd:dd+pd.Timedelta("1D") for dd in days}
    for dd in days:
        n=nxt[dd]
        if n not in daily.index or not np.isfinite(datr.get(dd,np.nan)): continue
        a=minute_idx([n])[0]; e=minute_idx([n+pd.Timedelta("1D")])[0]; op=daily.open[n]; s=0.3*datr[dd]
        for lvl in ["val","vah","poc"]:
            L=P.loc[dd,lvl]
            side = 1 if op>L else -1
            if lvl=="val" and side<0: continue
            if lvl=="vah" and side>0: continue
            dists[lvl].append((L/op-1))
            tr.append(dict(when=n,a=a,e=e,side=float(side),entry=L,stop=L*(1-side*s),ctl=False,lvl=lvl,op=op,s=s))
    T=pd.DataFrame(tr)
    C=T.copy(); C["ctl"]=True
    for lvl in ["val","vah","poc"]:
        sel=C.lvl==lvl; dist=np.array(dists[lvl]); sh=rng.choice(dist,sel.sum())
        C.loc[sel,"entry"]=C.loc[sel,"op"]*(1+sh)
    C["side"]=np.where(C.op>C.entry,1.0,-1.0); C["stop"]=C.entry*(1-C.side*C.s)
    T=pd.concat([T,C],ignore_index=True)
    print("\n===== TEST 4b [spot] prior-day volume profile levels (POC / VAH / VAL), first touch next day; 2018-21 | 2022-26 =====")
    for lvl in ["val","vah","poc"]:
        print(run(T[T.lvl==lvl].reset_index(drop=True),f"prior-day {lvl.upper()} fade",pd.Timestamp("2022-01-01",tz="UTC"),maxhold=1440).to_string())
