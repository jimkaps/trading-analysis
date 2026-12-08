"""SFP + VOL (rebuilt, execution/strategies.py rules) and BB-B (4h BB 30/2.5 + EMA200) merged into ONE strategy.
Each trade risks 1% of equity (R x 1%, leverage capped 3x), compounding from $1,000. Binance perp 1m, 2020-09 - Oct 2026.
Variants: side by side (two positions) vs one position (first wins / reverse on opposite) vs confluence filters."""
import sys, os, numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of_entry import m, O, H, L, C, st, entry_rule, TAKER
N=len(C); START=pd.Timestamp("2020-09-01",tz="UTC")

def bb_b():
    b=st.bars(m,240); e=st.end_positions(m,b,240); a=st.atr(b).to_numpy()
    mid=b.close.rolling(30).mean(); sd=b.close.rolling(30).std(ddof=0); up,dn=mid+2.5*sd,mid-2.5*sd
    ema=b.close.ewm(span=200,adjust=False).mean()
    lg=((b.close>up)&~(b.close.shift()>up.shift())&(b.close>ema)).to_numpy(); sh=((b.close<dn)&~(b.close.shift()<dn.shift())&(b.close<ema)).to_numpy()
    mid1m=np.full(N,np.nan); mid1m[e]=mid.to_numpy(); mid1m=pd.Series(mid1m).ffill().to_numpy()
    sel=np.where(lg|sh)[0]; sel=sel[sel>=200]
    return dict(name="BB-B",se=e[sel],dir=np.where(lg[sel],1,-1),dist=1.5*a[sel],mode=1,mx=100*240,rule=("limit 0.1%",15)), mid1m, (b,e,mid,ema)

def sfp_vol():
    b=st.bars(m,240); e=st.end_positions(m,b,240); a=st.atr(b)
    upt=b.close.ewm(span=50,adjust=False).mean()>b.close.ewm(span=200,adjust=False).mean()
    lo20,hi20=b.low.rolling(20).min().shift(),b.high.rolling(20).max().shift()
    body=(b.close-b.open).abs(); big=(b.volume>2*b.volume.rolling(50).mean().shift())&(body>0.8*a)
    out=[]
    for name,l,s,k in (("SFP",(b.low<lo20)&(b.close>lo20)&upt,(b.high>hi20)&(b.close<hi20)&~upt,2.0),
                       ("VOL",big&(b.close>b.open)&upt,big&(b.close<b.open)&~upt,2.5)):
        sel=np.where((l|s).to_numpy())[0]; sel=sel[sel>=200]
        out.append(dict(name=name,se=e[sel],dir=np.where(l.to_numpy()[sel],1,-1),dist=k*a.to_numpy()[sel],mode=0,mx=60*240,rule=("market",0)))
    return out, upt

@njit(cache=True)
def run(ent, epx, fee, dirs, dist, mode, mx, H, L, C, O, mid, reverse, independent_streams, stream):
    """Simulate signals sorted by ent. reverse=1: an opposite signal closes the open trade at its entry minute and opens.
    independent_streams=1: each stream keeps its own position (side by side)."""
    n=len(C); k=len(ent); R=np.full(k,np.nan); xjs=np.full(k,-1,np.int64)
    busy=np.full(8,-1,np.int64)
    s=0
    while s<k:
        sid=stream[s] if independent_streams else 0
        p=ent[s]
        if p<0 or p>=n or p<=busy[sid] or not dist[s]>0:
            s+=1; continue
        cutoff=n; nxt=-1
        if reverse:
            for q in range(s+1,k):
                if ent[q]>p and dirs[q]!=dirs[s] and dist[q]>0 and ent[q]>=0:
                    cutoff=ent[q]; nxt=q; break
        d=dirs[s]; e=epx[s]; stop=e-d*dist[s]; ext=e; end=min(p+mx[s],n); xj=end-1; x=C[end-1]; cut=False
        if cutoff<end:
            end=cutoff; xj=cutoff; x=O[cutoff]; cut=True
        for j in range(p,end):
            if j>p:
                if mode[s]==1:
                    mm=mid[j-1]
                    if d>0 and mm>stop: stop=mm
                    elif d<0 and mm<stop: stop=mm
                else:
                    if d>0:
                        ext=max(ext,H[j-1]); stop=max(stop,ext-dist[s])
                    else:
                        ext=min(ext,L[j-1]); stop=min(stop,ext+dist[s])
            if d>0 and L[j]<=stop:
                x=min(O[j],stop) if j>p else stop; xj=j; cut=False; break
            if d<0 and H[j]>=stop:
                x=max(O[j],stop) if j>p else stop; xj=j; cut=False; break
        net=d*(x/e-1)-fee[s]-0.0006
        frac=dist[s]/e
        R[s]=net/frac if frac>=1/300 else net*300
        xjs[s]=xj; busy[sid]=xj-1 if cut else xj
        if reverse and cut and nxt>=0:
            s=nxt
        else:
            s+=1
    return R, xjs

def build(streams, mid):
    rows=[]
    for i,sg in enumerate(streams):
        ent,px,fee=entry_rule(sg["se"],sg["dir"],sg["dist"],sg["rule"][0],sg["rule"][1],True)
        rows.append(pd.DataFrame(dict(stream=i,name=sg["name"],ent=ent,px=px,fee=fee,dir=sg["dir"],dist=sg["dist"],mode=sg["mode"],mx=sg["mx"])))
    df=pd.concat(rows,ignore_index=True); df=df[(df.ent>=0)].sort_values(["ent","stream"],kind="stable").reset_index(drop=True)
    df=df[m.index[df.ent]>=START].reset_index(drop=True)
    return df

def simulate(df, mid, reverse=0, indep=0):
    R,xj=run(df.ent.values.astype(np.int64),df.px.values,df.fee.values,df.dir.values.astype(np.int64),df.dist.values.astype(float),
             df["mode"].values.astype(np.int64),df.mx.values.astype(np.int64),H,L,C,O,mid,reverse,indep,df.stream.values.astype(np.int64))
    t=df.assign(R=R,xj=xj); t=t[~np.isnan(t.R)].copy(); t["exit"]=m.index[np.minimum(t.xj,N-1)]
    return t

def account(t, start=1000.0):
    t=t.sort_values("exit",kind="stable"); eq=start; peak=start; mdd=0
    path=[]
    for d,r in zip(t.exit,t.R):
        eq*=1+0.01*r; peak=max(peak,eq); mdd=max(mdd,1-eq/peak); path.append((d,eq))
    s=pd.Series([e for _,e in path],index=[d for d,_ in path])
    yrs=(m.index[-1]-START).days/365.25; cagr=((eq/start)**(1/yrs)-1)*100
    ye=s.groupby(s.index.year).last(); yr=(ye/ye.shift(1).fillna(start)-1)*100
    return dict(end=eq,cagr=cagr,mdd=mdd*100,mar=cagr/max(mdd*100,1e-9),trades=len(t),avgR=t.R.mean(),yr=yr,curve=s)

bbs, mid, (b4,e4,mid4,ema4) = bb_b()
sv, upt = sfp_vol()
allS=[sv[0],sv[1],bbs]
df=build(allS, mid)
res={}
res["1. Side by side (SFP+VOL one position, BB-B its own)"]=pd.concat([simulate(df[df.name!="BB-B"],mid), simulate(df[df.name=="BB-B"],mid)])
res["   SFP+VOL alone (rebuilt)"]=simulate(df[df.name!="BB-B"],mid)
res["   BB-B alone"]=simulate(df[df.name=="BB-B"],mid)
res["2. ONE position, first signal wins"]=simulate(df,mid)
res["3. ONE position, opposite signal reverses"]=simulate(df,mid,reverse=1)
# confluence
bar_of=np.searchsorted(e4,df.ent.values-1,side="left")   # 4h bar index whose last minute precedes entry
bar_of=np.clip(bar_of,0,len(b4)-1)
uptv=upt.to_numpy()[bar_of]; abv_mid=(b4.close.to_numpy()>mid4.to_numpy())[bar_of]
okBB=(df.name!="BB-B")|((df.dir>0)&uptv)|((df.dir<0)&~uptv)
okSV=(df.name=="BB-B")|((df.dir>0)&abv_mid)|((df.dir<0)&~abv_mid)
res["4a. Side by side, BB-B only if EMA50/200 agrees"]=pd.concat([simulate(df[df.name!="BB-B"],mid), simulate(df[(df.name=="BB-B")&okBB],mid)])
res["4b. Side by side, SFP/VOL only if above/below BB mid"]=pd.concat([simulate(df[(df.name!="BB-B")&okSV],mid), simulate(df[df.name=="BB-B"],mid)])
res["4c. ONE position, both filters"]=simulate(df[okBB&okSV],mid)
# agreement within 24h
tbb=df[df.name=="BB-B"]; tsv=df[df.name!="BB-B"]; keep=[]
for i,r in df.iterrows():
    other=tsv if r["name"]=="BB-B" else tbb
    near=other[(other.ent<r.ent)&(other.ent>=r.ent-24*60)&(other.dir==r.dir)]
    keep.append(len(near)>0)
res["4d. ONE position, only if the other fired same way in last 24h"]=simulate(df[np.array(keep)],mid)

pd.set_option("display.width",250)
rows=[]; yrs={}
for k,t in res.items():
    a=account(t); rows.append(dict(variant=k,trades=a["trades"],avgR=round(a["avgR"],3),end=round(a["end"]),cagr=round(a["cagr"],1),maxDD=round(a["mdd"],1),MAR=round(a["mar"],2)))
    yrs[k]=a["yr"].round(0)
print("$1,000 start, 1% risk per trade, compounding, Binance perp, Sep 2020 - Oct 2026 (rebuilt SFP+VOL; BB-B limit entry)\n")
print(pd.DataFrame(rows).to_string(index=False))
print("\nReturn by year (%):"); print(pd.DataFrame(yrs).T.astype(int).to_string())
for k in ["2. ONE position, first signal wins","3. ONE position, opposite signal reverses"]:
    t=res[k]; print(f"\n{k}: trades by source {t.groupby('name').size().to_dict()}, avg R by source {t.groupby('name').R.mean().round(3).to_dict()}")
OUT=os.environ.get("OUT")
if OUT:
    pd.DataFrame({k:account(t)["curve"].resample("D").last().ffill() for k,t in res.items()}).to_csv(f"{OUT}/merge_curves.csv")
