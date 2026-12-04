import sys, os, pickle, numpy as np, pandas as pd
OUT=os.environ["OUT"]; MKT=os.environ.get("MKT","spot")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bbopt import TFS,LENS,KS,SLS,TSTOPS,period_stats
res=pickle.load(open(f"{OUT}/bbopt_{MKT}.pkl","rb"))
NAMES=["tf","len","k","sl","exit","tstop","trend","entry"]
IS=(2018,2021) if MKT=="spot" else (2020,2022); OOS=(2022,2026) if MKT=="spot" else (2023,2026)
rows=[]; store={}
for key,yrs,R,days in res:
    a=period_stats(days,R,*IS); b=period_stats(days,R,*OOS)
    yr={f"R{y}":R[yrs==y].sum() for y in range(IS[0],2027)}
    rows.append(dict(zip(NAMES,key),**{f"{k}_is":v for k,v in a.items()},**{f"{k}_oos":v for k,v in b.items()},**yr))
    store[key]=(yrs,R,days)
T=pd.DataFrame(rows)
T["exit"]=T.exit.map({1:"mid-band",0:"chandelier"}); T["entry"]=T.entry.map({0:"market",1:"limit0.1%"}); T["trend"]=T.trend.map({0:"no",1:"ema200"})
nyr=IS[1]-IS[0]+1; T=T[T.n_is>=15*nyr].reset_index(drop=True)
# plateau: median IS MAR over the config and its one-step neighbours in tf/len/k/sl/tstop (same exit/trend/entry)
grids=dict(tf=TFS,len=LENS,k=KS,sl=SLS,tstop=TSTOPS)
key2mar={tuple(r[n] for n in NAMES):r.mar_is for _,r in T.iterrows()}
def plateau(r, col="mar_is", lut=None):
    lut=lut or key2mar; vals=[r[col]]
    for p,g in grids.items():
        i=g.index(r[p])
        for j in (i-1,i+1):
            if 0<=j<len(g):
                k=tuple((g[j] if n==p else r[n]) for n in NAMES)
                if k in lut: vals.append(lut[k])
    return np.median(vals) if len(vals)>=4 else np.nan
T["plateau_is"]=[plateau(r) for _,r in T.iterrows()]
pd.set_option("display.width",250); pd.set_option("display.max_columns",40)
cols=NAMES+["n_is","Ryr_is","dd_is","mar_is","plateau_is","n_oos","Ryr_oos","dd_oos","mar_oos"]
print(f"[{MKT}] configs with >=15 trades/yr in-sample: {len(T)}.  In-sample {IS}, out-of-sample {OOS} (2026 to Oct).")
print(f"Rank correlation in-sample MAR vs out-of-sample MAR: {T.mar_is.rank().corr(T.mar_oos.rank()):+.2f};  plateau vs OOS: {T.plateau_is.rank().corr(T.mar_oos.rank()):+.2f}")
print(f"Share of configs with positive OOS R: {(T.Ryr_oos>0).mean()*100:.0f}%;  median OOS MAR {T.mar_oos.median():.2f}")
orig=T[(T.tf==60)&(T.len==20)&(T.k==3.0)&(T.sl==1.5)&(T.exit=="mid-band")&(T.tstop==50)&(T.trend=="no")]
print("\nORIGINAL BB60 (60m, 20, 3.0, 1.5 ATR, mid-band, 50 bars):"); print(orig[cols].round(2).to_string(index=False))
print("\nTop 10 by raw in-sample MAR -> out-of-sample:"); print(T.sort_values("mar_is",ascending=False).head(10)[cols].round(2).to_string(index=False))
top=T.sort_values("plateau_is",ascending=False).head(15)
print("\nTop 15 by PLATEAU score (robust pick) -> out-of-sample:"); print(top[cols].round(2).to_string(index=False))
T["oos_pct"]=T.mar_oos.rank(pct=True)*100
print(f"\nOOS MAR percentile of top-10 raw picks: {T.loc[T.sort_values('mar_is',ascending=False).head(10).index,'oos_pct'].round(0).tolist()}")
print(f"OOS MAR percentile of top-10 plateau picks: {T.loc[top.head(10).index,'oos_pct'].round(0).tolist()}")
print("\nWhat each parameter does (median MAR across all other settings; in-sample | out-of-sample):")
for p in NAMES:
    g=T.groupby(p).agg(is_=("mar_is","median"),oos=("mar_oos","median"),Ryr_oos=("Ryr_oos","median"))
    print(f"  {p:<6} " + "  ".join(f"{i}: {r.is_:.2f}|{r.oos:.2f}" for i,r in g.iterrows()))
# walk-forward
print("\nWALK-FORWARD: each year traded with the top-plateau config from the previous 3 years (min 15 trades/yr)")
allT=pd.DataFrame(rows); allT["exit"]=allT.exit.map({1:"mid-band",0:"chandelier"}); allT["entry"]=allT.entry.map({0:"market",1:"limit0.1%"}); allT["trend"]=allT.trend.map({0:"no",1:"ema200"})
keys=[tuple(r[n] for n in NAMES) for _,r in allT.iterrows()]
rawkeys=list(store.keys())
wf=[]; pieces=[]
for Y in range(IS[0]+3,2027):
    ys=[f"R{y}" for y in range(Y-3,Y)]
    sub=allT.copy()
    # train stats from stored trades
    tr=[period_stats(store[k][2],store[k][1],Y-3,Y-1) for k in rawkeys]
    sub["mar_tr"]=[x["mar"] for x in tr]; sub["n_tr"]=[x["n"] for x in tr]
    sub=sub[sub.n_tr>=45]
    lut={tuple(r[n] for n in NAMES):r.mar_tr for _,r in sub.iterrows()}
    sub["pl"]=[plateau(r,"mar_tr",lut) for _,r in sub.iterrows()]
    best=sub.sort_values("pl",ascending=False).iloc[0]
    rk=rawkeys[best.name]; yrs,R,days=store[rk]
    pieces.append(pd.Series(R[yrs==Y],index=pd.to_datetime(days[yrs==Y])))
    ok=orig.iloc[0]; okey=[k for k in rawkeys if k[:4]==(60,20,3.0,1.5) and k[4]==1 and k[5]==50 and k[6]==0 and k[7]==0][0]
    oy,oR,_=store[okey]
    wf.append(dict(year=Y,pick=" ".join(str(best[n]) for n in NAMES),R_pick=R[yrs==Y].sum(),n=(yrs==Y).sum(),R_orig=oR[oy==Y].sum()))
W=pd.DataFrame(wf); print(W.round(1).to_string(index=False))
s=pd.concat(pieces).sort_index(); cum=s.cumsum(); dd=(cum.cummax()-cum).max()
print(f"Walk-forward stitched {W.year.min()}-2026: total {s.sum():.1f}R, max DD {dd:.1f}R;  original BB60 same years: {W.R_orig.sum():.1f}R")
T.to_csv(f"{OUT}/bbopt_{MKT}.csv",index=False)
