"""Step 4: risk rules on top of BB-B + VOL (base settings), marked to market daily.
 - overlap cap: a trade entered while the other leg holds the same direction gets f x size
 - vol target: trade size = clip(target / trailing stdev of the strategy's daily P&L, 0.5, 1.5) at entry (target = in-sample median)
 - drawdown brake: half size while the unit-size curve is more than X% below its peak
Rules use only data before each entry. In-sample Sep 2020 - Jun 2023, out-of-sample Jul 2023 - Oct 2026."""
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth_ens as S
G,DAYS,IS,BASE,mtm,stats,mo=S.G,S.DAYS,S.IS,S.BASE,S.mtm,S.stats,S.mo
tb,tv=G["BB"][BASE["BB"]],G["VOL"][BASE["VOL"]]
def flags(a,b):
    out=np.zeros(len(a),bool)
    for i in range(len(a)):
        t=a.ent.values[i]; out[i]=((b.dir.values==a.dir.values[i])&(b.ent.values<t)&(b.exit.values>t)).any()
    return out
fb,fv=flags(tb,tv),flags(tv,tb)
unit=(mtm(tb)+mtm(tv))/100
def mult_series(kind,par):
    if kind=="none": return np.ones(len(DAYS))
    if kind=="vol":
        sd=pd.Series(unit).rolling(par,min_periods=20).std().shift(1); tgt=sd[IS].median()
        return np.clip((tgt/sd).fillna(1).to_numpy(),0.5,1.5)
    eq=np.cumprod(1+unit); dd=1-eq/np.maximum.accumulate(eq); dd=np.insert(dd[:-1],0,0)
    return np.where(dd>par/100,0.5,1.0)
def run(f,kind,par,ratio=1.0):
    ms=mult_series(kind,par)
    w=lambda t,fl: np.where(fl,f,1.0)*ms[np.minimum(DAYS.searchsorted(t.ent.dt.floor("D")),len(DAYS)-1)]
    return (mtm(tb,w(tb,fb))+ratio*mtm(tv,w(tv,fv)))/100
rows=[]
for f,(kind,par) in itertools.product((1.0,0.5),[("none",0),("vol",30),("vol",90),("dd",5),("dd",10)]):
    r=run(f,kind,par); a,b=stats(r[IS]),stats(r[~IS]); full=stats(r); pm,wm=mo(r,~IS)
    rows.append(dict(overlap_size=f,rule=f"{kind} {par}" if kind!="none" else "none",sh_in=a["sharpe"],sh_out=b["sharpe"],upi_in=a["upi"],upi_out=b["upi"],
        cagr_out=b["cagr"],dd_out=b["mdd"],r2_out=b["r2"],pos_m_out=pm,worst_m_out=wm,cagr_full=full["cagr"],dd_full=full["mdd"],sh_full=full["sharpe"]))
pd.set_option("display.width",250)
print(pd.DataFrame(rows).round(2).to_string(index=False))
print(f"\nVOL trades entered while BB-B open same way: {fv.sum()} of {len(tv)}; BB-B trades while VOL open same way: {fb.sum()} of {len(tb)}")
for nm,t in (("BB-B",tb),("VOL",tv)):
    print(nm,"avg R by direction:",t.groupby("dir").R.agg(["count","mean"]).round(3).to_dict())
