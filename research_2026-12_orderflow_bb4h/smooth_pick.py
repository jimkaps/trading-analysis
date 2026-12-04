"""Step 2: choose BB and VOL settings (and the risk split between them) for the SMOOTHEST combined curve.
Chosen on Sep 2020 - Jun 2023 only; judged on Jul 2023 - Oct 2026. Smoothness = annualised Sharpe of daily account
returns (realised P&L on the exit day), with Ulcer index, R^2 of log equity and % positive months reported.
Plateau rule: a setting's score is the median of itself and its one-step neighbours."""
import os, sys, pickle, itertools, numpy as np, pandas as pd
G=pickle.load(open(os.path.join(os.environ.get("OUT","."),"smooth_grid.pkl"),"rb"))
LO,MID,HI=(pd.Timestamp(x,tz="UTC") for x in ("2020-09-01","2023-07-01","2026-11-01"))
DAYS=pd.date_range(LO,HI,freq="D",inclusive="left"); IS=DAYS<MID
BASE={"BB":(240,30,2.5,200,1.5),"VOL":(240,2.0,0.8,"50/200",2.5)}
GRIDS={"BB":[(120,240),(20,25,30,40,50),(2.0,2.25,2.5,2.75,3.0),(0,100,200),(1.0,1.5,2.0)],
       "VOL":[(120,240),(1.5,2.0,2.5,3.0),(0.5,0.8,1.1),("50/200","200","none"),(2.0,2.5,3.0,3.5)]}
NAMES={"BB":"TF, length, width, trend EMA, stop ATR","VOL":"TF, volume x, body/ATR, trend, trail ATR"}

def daily(t, w=1.0):
    r=(t.R*w/100).groupby(t.exit.dt.floor("D")).sum()
    return r.reindex(DAYS,fill_value=0.0).to_numpy()
def stats(r):
    eq=np.cumprod(1+r); yrs=len(r)/365.25; cagr=(eq[-1]**(1/yrs)-1)*100
    dd=1-eq/np.maximum.accumulate(eq); ulc=np.sqrt(np.mean((dd*100)**2))
    sh=r.mean()/r.std()*np.sqrt(365) if r.std()>0 else 0
    le=np.log(eq); x=np.arange(len(le)); r2=np.corrcoef(x,le)[0,1]**2 if le.std()>0 else 0
    mo=pd.Series(r,index=DAYS[:len(r)] if len(r)==len(DAYS) else None)
    return dict(cagr=cagr,mdd=dd.max()*100,ulcer=ulc,sharpe=sh,upi=cagr/max(ulc,1e-9),r2=r2)
def mstats(r,mask):
    s=pd.Series(r[mask],index=DAYS[mask]); mo=(1+s).groupby(s.index.to_period("M")).prod()-1
    return dict(pos_months=(mo>0).mean()*100,worst_month=mo.min()*100)

def leg_table(leg):
    rows=[]
    for k,t in G[leg].items():
        r=daily(t); a,b=stats(r[IS]),stats(r[~IS]); n_is=(t.exit<MID).sum()
        rows.append(dict(key=k,n_is=n_is,n_oos=len(t)-n_is,sh_is=a["sharpe"],sh_oos=b["sharpe"],cagr_is=a["cagr"],cagr_oos=b["cagr"],
                         mdd_is=a["mdd"],mdd_oos=b["mdd"],avgR=t.R.mean()))
    df=pd.DataFrame(rows).set_index("key"); grid=GRIDS[leg]
    def nb(k):
        out=[k]
        for i,v in enumerate(k):
            j=grid[i].index(v)
            for jj in (j-1,j+1):
                if 0<=jj<len(grid[i]) and not (i==0):   # timeframe is not a neighbour dimension
                    kk=list(k); kk[i]=grid[i][jj]; out.append(tuple(kk))
        return out
    df["plateau"]=[np.median([df.sh_is[q] if q in df.index and df.n_is[q]>=30 else -1 for q in nb(k)]) for k in df.index]
    df.loc[df.n_is<30,"plateau"]=-9
    return df

pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
T={}
for leg in ("BB","VOL"):
    df=leg_table(leg); T[leg]=df
    rc=df[df.n_is>=30][["sh_is","sh_oos"]].rank().corr().iloc[0,1]
    print(f"\n=== {leg} ({NAMES[leg]}): {len(df)} settings; rank corr Sharpe in vs out of sample {rc:+.2f}")
    pick=df.sort_values("plateau",ascending=False).head(10)
    pick["oos_pct"]=[ (df.sh_oos<v).mean()*100 for v in pick.sh_oos]
    print(pick.round(2).to_string())
    b=df.loc[[BASE[leg]]]; print("baseline:"); print(b.round(2).to_string())
    print("Plateau top-10 out-of-sample Sharpe, percentile in grid:", round(pick.oos_pct.mean()), " | all settings median OOS Sharpe", round(df.sh_oos.median(),2))

def overlap_flags(a,b):
    """For each trade in a: entered while a trade of b in the same direction was open."""
    out=np.zeros(len(a),bool)
    for d in (1,-1):
        bb=b[b.dir==d]; s=bb.ent.values; e=bb.exit.values
        for i in np.where(a.dir.values==d)[0]:
            t=a.ent.values[i]; out[i]=((s<t)&(e>t)).any()
    return out
def combo(kb,kv,ratio,f):
    tb,tv=G["BB"][kb],G["VOL"][kv]
    wb=np.where(overlap_flags(tb,tv),f,1.0); wv=np.where(overlap_flags(tv,tb),f,1.0)*ratio
    return daily(tb.assign(R=tb.R*wb))+daily(tv.assign(R=tv.R*wv))

top_b=T["BB"].sort_values("plateau",ascending=False).head(8).index.tolist()
top_v=T["VOL"].sort_values("plateau",ascending=False).head(8).index.tolist()
rows=[]
for kb,kv,ratio,f in itertools.product(top_b+[BASE["BB"]],top_v+[BASE["VOL"]],(0.5,0.75,1.0,1.5),(1.0,0.5)):
    r=combo(kb,kv,ratio,f); a,b=stats(r[IS]),stats(r[~IS])
    rows.append(dict(bb=kb,vol=kv,vol_ratio=ratio,overlap_size=f,sh_is=a["sharpe"],upi_is=a["upi"],sh_oos=b["sharpe"],upi_oos=b["upi"],
                     cagr_oos=b["cagr"],mdd_oos=b["mdd"],r2_oos=b["r2"]))
C=pd.DataFrame(rows)
rc=C[["sh_is","sh_oos"]].rank().corr().iloc[0,1]
print(f"\n=== Combinations: {len(C)}; rank corr Sharpe in vs out {rc:+.2f}. Top 12 by in-sample Sharpe:")
print(C.sort_values("sh_is",ascending=False).head(12).round(2).to_string(index=False))
base=C[(C.bb==BASE["BB"])&(C.vol==BASE["VOL"])&(C.vol_ratio==1.0)&(C.overlap_size==1.0)]
print("\nBaseline (BB-B + VOL as before):"); print(base.round(2).to_string(index=False))
C.to_pickle(os.path.join(os.environ.get("OUT","."),"smooth_combos.pkl"))
pickle.dump(T,open(os.path.join(os.environ.get("OUT","."),"smooth_legs.pkl"),"wb"))
