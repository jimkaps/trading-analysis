"""Order flow as the ENTRY for existing strategies (BB60, SFP, VOL from execution/strategies.py + 4h GRAB50+trend).
Signals and exits unchanged; only the entry minute/price changes. Binance perp 1m with exact taker delta.
In-sample 2020-22, out-of-sample 2023-Oct 2026. Costs: taker 0.06%/side; limit fills pay maker 0.02% on entry."""
import sys, os, numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "execution"))
import strategies as st
D=os.environ["DATA"]
m=pd.read_parquet(f"{D}/perp_1m.parquet"); m["delta"]=2*m.buy-m.volume
O,H,L,C,V,DL=(m[c].to_numpy(float) for c in ["open","high","low","close","volume","delta"])
SPLIT=pd.Timestamp("2023-01-01",tz="UTC"); TAKER=0.0006; MAKER=0.0002

def signals():
    out=[]
    b=st.bars(m,60); e=st.end_positions(m,b,60); mid=b.close.rolling(20).mean(); sd=b.close.rolling(20).std(ddof=0)
    up,dn=mid+3*sd,mid-3*sd; lg=(b.close>up)&~(b.close.shift()>up.shift()); sh=(b.close<dn)&~(b.close.shift()<dn.shift())
    a=st.atr(b).to_numpy(); sel=np.where(lg|sh)[0]
    mid1m=np.full(len(m),np.nan); mid1m[e]=mid.to_numpy(); mid1m=pd.Series(mid1m).ffill().to_numpy()
    out.append(("BB60",e[sel],np.where(lg.to_numpy()[sel],1,-1),1.5*a[sel],1,50*60,mid1m))
    b=st.bars(m,240); e=st.end_positions(m,b,240); a=st.atr(b)
    upt=b.close.ewm(span=50,adjust=False).mean()>b.close.ewm(span=200,adjust=False).mean()
    lo20,hi20=b.low.rolling(20).min().shift(),b.high.rolling(20).max().shift()
    body=(b.close-b.open).abs(); big=(b.volume>2*b.volume.rolling(50).mean().shift())&(body>0.8*a)
    e200=b.close.ewm(span=200,adjust=False).mean(); lo50,hi50=b.low.rolling(50).min().shift(),b.high.rolling(50).max().shift()
    for name,l,s,k in (("SFP",(b.low<lo20)&(b.close>lo20)&upt,(b.high>hi20)&(b.close<hi20)&~upt,2.0),
                       ("VOL",big&(b.close>b.open)&upt,big&(b.close<b.open)&~upt,2.5),
                       ("GRAB50+trend",(b.low<lo50)&(b.close>lo50)&(b.close>e200),(b.high>hi50)&(b.close<hi50)&(b.close<e200),2.0)):
        sel=np.where((l|s).to_numpy())[0]; sel=sel[sel>=200]
        out.append((name,e[sel],np.where(l.to_numpy()[sel],1,-1),k*a.to_numpy()[sel],0,60*240,np.zeros(len(m))))
    return out

@njit(cache=True)
def sim(ent, epx, dirs, dist, H, L, C, O, mid, mode, max_min):
    """ent: entry minute (-1 = skip), epx: entry price. Same exit logic as strategies.sim. One position at a time."""
    n=len(C); m_=len(ent); xpx=np.full(m_,np.nan); used=np.zeros(m_,np.bool_); busy=-1; xjs=np.full(m_,-1,np.int64)
    for s in range(m_):
        p=ent[s]
        if p<0 or p>=n or p<=busy or not dist[s]>0: continue
        d=dirs[s]; e=epx[s]; stop=e-d*dist[s]; ext=e; end=min(p+max_min,n); xj=end-1; x=C[end-1]
        for j in range(p,end):
            if j>p:
                if mode==1:
                    mm=mid[j-1]
                    if d>0 and mm>stop: stop=mm
                    elif d<0 and mm<stop: stop=mm
                else:
                    if d>0:
                        ext=max(ext,H[j-1]); stop=max(stop,ext-dist[s])
                    else:
                        ext=min(ext,L[j-1]); stop=min(stop,ext+dist[s])
            if d>0 and L[j]<=stop: x=min(O[j],stop) if j>p else stop; xj=j; break
            if d<0 and H[j]>=stop: x=max(O[j],stop) if j>p else stop; xj=j; break
        xpx[s]=x; used[s]=True; busy=xj; xjs[s]=xj
    return xpx, used, xjs

def entry_rule(sigend, dirs, dist, rule, W, fallback):
    """Returns entry minute, price, fee per side for entry."""
    n=len(sigend); ent=np.full(n,-1,np.int64); px=np.full(n,np.nan); fee=np.full(n,TAKER)
    for t in range(n):
        a=sigend[t]+1
        if a+W>=len(C): continue
        d=dirs[t]; ref=O[a]
        if rule=="market":
            ent[t]=a; px[t]=ref; continue
        hit=-1; hp=np.nan; maker=False
        if rule.startswith("limit"):
            off={"limit 1tick":0.0,"limit 0.1%":0.001,"limit 0.25ATR":0.25*dist[t]/ref/(1.5 if dist[t]>0 else 1)}[rule]
            lvl=ref*(1-d*off) if rule!="limit 1tick" else ref-d*0.1
            for j in range(a,a+W):
                if (d>0 and L[j]<lvl) or (d<0 and H[j]>lvl): hit=j; hp=lvl; maker=True; break
        else:
            cum=0.0; dipped=False
            for j in range(a,a+W):
                dr=d*DL[j]/max(V[j],1e-9); better=d*(ref-C[j])>0
                if better: dipped=True
                if rule=="delta confirm" and dr>0.2: hit=j; hp=C[j]; break
                if rule=="pullback + delta" and better and dr>0.2: hit=j; hp=C[j]; break
                if rule=="dip then delta turn":
                    cum=cum*0.8+d*DL[j]
                    if dipped and cum>0 and dr>0.2: hit=j; hp=C[j]; break
                if rule=="absorption" and better and d*DL[j]<0 and d*(C[j]-O[j])>=0 and V[j]>0:
                    # sellers aggressive (long case) but the minute did not go down: passive buyers absorbed
                    hit=j; hp=C[j]; break
        if hit>=0:
            ent[t]=hit+1 if not maker else hit; px[t]=hp if maker else O[min(hit+1,len(O)-1)]; fee[t]=MAKER if maker else TAKER
            if maker: ent[t]=hit
        elif fallback:
            ent[t]=a+W; px[t]=O[a+W]
    return ent,px,fee

if __name__=="__main__":
    rules=[("market",0)]+[(r,W) for r in ["limit 1tick","limit 0.1%","delta confirm","pullback + delta","dip then delta turn","absorption"] for W in (15,60)]
    rows=[]
    for name,se,dirs,dist,mode,mx,mid in signals():
        t_sig=m.index[np.minimum(se,len(m)-1)]
        for rule,W in rules:
            for fb in ([True] if rule=="market" else [True,False]):
                ent,px,fee=entry_rule(se,dirs,dist,rule,W,fb)
                xpx,used,_=sim(ent,px,dirs.astype(np.int64),dist.astype(float),H,L,C,O,mid,mode,mx)
                net=dirs*(xpx/px-1)-fee-TAKER
                R=net/(dist/px)
                for per,sel in [("in",t_sig<SPLIT),("out",t_sig>=SPLIT)]:
                    u=used&sel; yrs=((t_sig[sel].max()-t_sig[sel].min()).days or 1)/365.25
                    eq=np.prod(1+0.01*R[u]); peak=np.maximum.accumulate(np.cumprod(1+0.01*R[u])) if u.sum() else [1]
                    dd=(1-np.cumprod(1+0.01*R[u])/peak).max()*100 if u.sum() else 0
                    rows.append(dict(strategy=name,entry=f"{rule}{'' if rule=='market' else f' {W}m'}",fallback="market" if (fb and rule!='market') else ("skip" if rule!='market' else "-"),
                                     period=per,trades=int(u.sum()),net_pct=np.nanmean(net[u])*100,R=np.nanmean(R[u]),cagr=(eq**(1/yrs)-1)*100,maxdd=dd))
    T=pd.DataFrame(rows); T.to_csv(f"{os.environ['OUT']}/of_entry.csv",index=False)
    P=T.pivot_table(index=["strategy","entry","fallback"],columns="period",values=["trades","R","cagr","maxdd"]).round(3)
    P.columns=[f"{a}_{b}" for a,b in P.columns]
    P=P[["trades_in","R_in","cagr_in","trades_out","R_out","cagr_out","maxdd_out"]]
    pd.set_option("display.width",250); pd.set_option("display.max_rows",500)
    for s,g in P.groupby(level=0,sort=False):
        base=g.xs(("market","-"),level=(1,2))
        print(f"\n=== {s}: 1% risk/trade; R and CAGR %; in 2020-22 | out 2023-26.  Market entry: R {base.R_in.iloc[0]:+.3f} | {base.R_out.iloc[0]:+.3f}, CAGR {base.cagr_in.iloc[0]:+.1f}% | {base.cagr_out.iloc[0]:+.1f}%")
        print(g.droplevel(0).sort_values("R_in",ascending=False).to_string())
