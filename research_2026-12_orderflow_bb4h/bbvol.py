"""BB-B + VOL (no SFP) on $1,000: each alone, together on one account, $500/$500, vs the version with SFP.
Rebuilt on Binance perp 1m; 1% risk per trade; compounding. Two windows: Sep 2020 - Oct 2026 and Dec 2022 - Oct 2026."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge as M
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
df,mid=M.df,M.mid
T={"BB-B":M.simulate(df[df.name=="BB-B"],mid),"VOL":M.simulate(df[df.name=="VOL"],mid),"SFP":M.simulate(df[df.name=="SFP"],mid),
   "SFP+VOL":M.simulate(df[df.name!="BB-B"],mid)}
def acct(t, lo, hi="2026-11-01", scale=1.0, start=1000.0):
    lo,hi=pd.Timestamp(lo,tz="UTC"),pd.Timestamp(hi,tz="UTC")
    t=t[(t.exit>=lo)&(t.exit<hi)].sort_values("exit",kind="stable"); eq=start; peak=start; mdd=0; path=[(lo,start)]
    for d,r in zip(t.exit,t.R):
        eq*=1+0.01*r*scale; peak=max(peak,eq); mdd=max(mdd,1-eq/peak); path.append((d,eq))
    s=pd.Series([e for _,e in path],index=[d for d,_ in path]).groupby(level=0).last()
    s=s.reindex(pd.date_range(lo,hi,freq="D"),method="ffill")
    yrs=(hi-lo).days/365.25; cagr=((eq/start)**(1/yrs)-1)*100
    ye=s.groupby(s.index.year).last(); yr=ye.diff(); yr.iloc[0]=ye.iloc[0]-start
    return dict(end=eq,cagr=cagr,mdd=mdd*100,trades=len(t),yr=yr,curve=s,daily=s.pct_change().fillna(0))
V={"VOL alone":[T["VOL"]],"BB-B alone":[T["BB-B"]],"BB-B + VOL, one account (full size)":[T["BB-B"],T["VOL"]],
   "BB-B + VOL, $500 / $500":([T["BB-B"],T["VOL"]],0.5),"BB-B + SFP + VOL, one account (for comparison)":[T["BB-B"],T["SFP+VOL"]],
   "SFP+VOL alone (rebuilt)":[T["SFP+VOL"]]}
out={}
for lo in ["2020-09-01","2022-12-12"]:
    print(f"\n=== $1,000, compounding, 1% risk per trade, {lo} to 2026-10-31 ===")
    for k,v in V.items():
        parts,scale=(v if isinstance(v,tuple) else (v,1.0))
        a=acct(pd.concat(parts),lo,scale=scale); out[(lo,k)]=a
        print(f"{k:<48} end ${a['end']:>6,.0f}  {a['cagr']:>5.1f}%/yr  worst DD {a['mdd']:>4.1f}%  ratio {a['cagr']/a['mdd']:.2f}  trades {a['trades']}")
        print(f"{'':48} by year " + "  ".join(f"{y}: {v:+,.0f}" for y,v in a['yr'].items()))
a,b=out[("2020-09-01","BB-B alone")],out[("2020-09-01","VOL alone")]
print(f"\nCorrelation of daily returns BB-B vs VOL: {a['daily'].corr(b['daily']):+.2f};  weekly {a['curve'].resample('W').last().pct_change().corr(b['curve'].resample('W').last().pct_change()):+.2f}")
bb=T["BB-B"]; vo=T["VOL"]; ov=0; same=0
for _,r in vo.iterrows():
    o=bb[(bb.ent<=r.xj)&(bb.xj>=r.ent)]
    if len(o): ov+=1; same+=int((o.dir==r.dir).all())
print(f"VOL trades overlapping a BB-B trade: {ov} of {len(vo)} ({same} all same direction)")
print(f"VOL leg: {len(vo)} trades, avg R {vo.R.mean():+.3f}, by year {vo.groupby(vo.exit.dt.year).R.mean().round(2).to_dict()}")
# chart
INK="#1f1f1f"; INK2="#6b6b6b"; GRID="#e7e7e7"
plt.rcParams.update({"text.parse_math":False,"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":GRID,"xtick.color":INK2,"ytick.color":INK2,"axes.labelcolor":INK2})
fig,(a1,a2)=plt.subplots(2,1,figsize=(11,7.2),sharex=True,gridspec_kw=dict(height_ratios=[3,1.3],hspace=0.12))
cols={"BB-B + VOL, one account (full size)":"#257de0","BB-B alone":"#f47230","BB-B + VOL, $500 / $500":"#00b894","VOL alone":"#f2a600"}
for k,c in cols.items():
    s=out[("2020-09-01",k)]["curve"]
    a1.plot(s.index,s.values,color=c,lw=2,label=k)
    a1.annotate(f"{k}  ${s.iloc[-1]:,.0f}",(s.index[-1],s.iloc[-1]),xytext=(8,0),textcoords="offset points",va="center",color=INK,fontsize=9.5)
    a2.plot(s.index,(s/s.cummax()-1)*100,color=c,lw=1.5)
a1.axhline(1000,color=INK2,lw=0.8,ls=(0,(2,3)))
a1.set_yscale("log"); a1.set_yticks([1000,2000,3000,5000,8000]); a1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}")); a1.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
a1.set_ylabel("Account balance (log scale)"); a2.set_ylabel("Drawdown from peak (%)"); a2.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:.0f}%"))
a1.set_title("$1,000 account: BB-B + VOL (no SFP), alone and combined\nCompounding, Sep 2020 – Oct 2026, 1% risk per trade; both rebuilt on Binance perp",loc="left",color=INK,fontsize=11.5)
for ax in (a1,a2):
    ax.grid(axis="y",color=GRID,lw=0.8); ax.set_axisbelow(True)
    for sp in ("top","right"): ax.spines[sp].set_visible(False)
a1.legend(loc="upper left",frameon=False,fontsize=9.5)
a1.set_xlim(pd.Timestamp("2020-09-01",tz="UTC"),pd.Timestamp("2027-09-01",tz="UTC"))
a2.set_xticks(list(pd.date_range("2021-01-01","2026-01-01",freq="YS",tz="UTC"))); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.text(0.01,0.005,"Backtest, not live results. VOL and BB-B are rebuilds; the live bot's VOL leg may differ. SFP was dropped after seeing the results.",color=INK2,fontsize=8.5)
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"bbvol_curves_1000.png"); fig.savefig(p,dpi=200,bbox_inches="tight",facecolor="white"); print(p)
pd.DataFrame({k:out[("2020-09-01",k)]["curve"] for k in V}).to_csv(p.replace(".png",".csv"))
