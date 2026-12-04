"""Step 3: instead of picking one setting, AVERAGE many neighbouring settings (an ensemble: the 1% risk is split equally
across them), then combine BB and VOL with a risk split and a cap on stacked same-direction risk.
Daily equity is marked to market at each day's close (open trades valued at the close), so drawdowns include open trades.
In-sample Sep 2020 - Jun 2023, out-of-sample Jul 2023 - Oct 2026."""
import os, sys, pickle, itertools, numpy as np, pandas as pd
OUT=os.environ.get("OUT","."); G=pickle.load(open(f"{OUT}/smooth_grid.pkl","rb"))
CL=pd.read_parquet(f"{os.environ['DATA']}/perp_1d_close.parquet").close
LO,MID,HI=(pd.Timestamp(x,tz="UTC") for x in ("2020-09-01","2023-07-01","2026-11-01"))
DAYS=pd.date_range(LO,HI,freq="D",inclusive="left"); IS=DAYS<MID; cl=CL.reindex(DAYS).ffill().to_numpy()
BASE={"BB":(240,30,2.5,200,1.5),"VOL":(240,2.0,0.8,"50/200",2.5)}

def mtm(t, w=None):
    """Daily P&L in R units (marked to market at each day close). w = size multiplier per trade."""
    pnl=np.zeros(len(DAYS)); w=np.ones(len(t)) if w is None else w
    di=DAYS.searchsorted(t.ent.dt.floor("D")); dx=DAYS.searchsorted(t.exit.dt.floor("D"))
    for i in range(len(t)):
        a,b=di[i],dx[i]; 
        if a>=len(DAYS): continue
        b=min(b,len(DAYS)-1); d=t.dir.values[i]; px=t.px.values[i]; fr=t.frac.values[i]
        path=d*(cl[a:b]/px-1)/fr                    # unrealised R at closes of entry day .. day before exit
        vals=np.append(path,t.R.values[i])           # realised R on exit day
        pnl[a:b+1]+=np.diff(np.insert(vals,0,0.0))*w[i]
    return pnl
CACHE={}
def leg(l,k):
    if (l,k) not in CACHE: CACHE[(l,k)]=mtm(G[l][k])
    return CACHE[(l,k)]
def stats(r):
    eq=np.cumprod(1+r); yrs=len(r)/365.25; cagr=(eq[-1]**(1/yrs)-1)*100
    dd=1-eq/np.maximum.accumulate(eq); ulc=np.sqrt(np.mean((dd*100)**2)); sh=r.mean()/r.std()*np.sqrt(365)
    le=np.log(eq); r2=np.corrcoef(np.arange(len(le)),le)[0,1]**2
    return dict(cagr=cagr,mdd=dd.max()*100,ulcer=ulc,sharpe=sh,upi=cagr/ulc,r2=r2)
def mo(r,mask):
    s=pd.Series(r[mask],index=DAYS[mask]); m=(1+s).groupby(s.index.to_period("M")).prod()-1
    return (m>0).mean()*100, m.min()*100
ENS={
 "BB": {"base (BB-B)":[BASE["BB"]],
        "core: 4h, len 20-40, width 2.25-2.75, EMA200, stop 1-2 (36)":[(240,l,k,200,s) for l in (20,25,30,40) for k in (2.25,2.5,2.75) for s in (1.0,1.5,2.0)],
        "wide: 2h+4h, all len/width, EMA100/200, all stops (300)":[(tf,l,k,tr,s) for tf in (120,240) for l in (20,25,30,40,50) for k in (2.0,2.25,2.5,2.75,3.0) for tr in (100,200) for s in (1.0,1.5,2.0)]},
 "VOL":{"base (VOL)":[BASE["VOL"]],
        "core: 4h, vol 1.5-2.5x, body 0.5-1.1, EMA50/200 or 200, trail 2-3 (54)":[(240,v,b,tr,k) for v in (1.5,2.0,2.5) for b in (0.5,0.8,1.1) for tr in ("50/200","200") for k in (2.0,2.5,3.0)],
        "wide: 2h+4h, all, with a trend filter (192)":[(tf,v,b,tr,k) for tf in (120,240) for v in (1.5,2.0,2.5,3.0) for b in (0.5,0.8,1.1) for tr in ("50/200","200") for k in (2.0,2.5,3.0,3.5)]}}
def main():
    E={}
    for l,d in ENS.items():
        for name,keys in d.items():
            E[(l,name)]=np.mean([leg(l,k) for k in keys],axis=0)
    print("Each leg at 1% risk (ensemble = 1% split across its settings). Marked to market daily.\n")
    fmt=lambda s:f"{s['cagr']:5.1f}%/yr DD {s['mdd']:4.1f}% Sharpe {s['sharpe']:.2f} UPI {s['upi']:4.1f} R2 {s['r2']:.2f}"
    for (l,name),p in E.items():
        r=p/100; print(f"{l:3} {name:<75} IN {fmt(stats(r[IS]))} | OUT {fmt(stats(r[~IS]))}")
    # combine
    rows=[]
    for nb,nv in itertools.product(ENS["BB"],ENS["VOL"]):
        for ratio in (0.5,0.75,1.0,1.5):
            p=E[("BB",nb)]+ratio*E[("VOL",nv)]; r=p/100; a,b=stats(r[IS]),stats(r[~IS]); pm,wm=mo(r,~IS)
            rows.append(dict(bb=nb.split(":")[0],vol=nv.split(":")[0],vol_ratio=ratio,sh_in=a["sharpe"],sh_out=b["sharpe"],upi_in=a["upi"],upi_out=b["upi"],
                             cagr_out=b["cagr"],dd_out=b["mdd"],r2_out=b["r2"],pos_months_out=pm,worst_month_out=wm))
    C=pd.DataFrame(rows); pd.set_option("display.width",250)
    print("\nCombined, 1% per leg-unit (VOL scaled by vol_ratio):"); print(C.round(2).to_string(index=False))
    pickle.dump(dict(E=E,ENS=ENS),open(f"{OUT}/smooth_ens.pkl","wb"))

if __name__=="__main__": main()
