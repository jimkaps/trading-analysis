"""Equity curves for the recommended BB-B + VOL setup (shorts at half size) at each risk level, $1,000, marked to market.
The suggested level (0.75%) is highlighted."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth_ens as S
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
tb,tv=S.G["BB"][S.BASE["BB"]],S.G["VOL"][S.BASE["VOL"]]; D=S.DAYS
half=lambda t: np.where(t.dir.values<0,0.5,1.0); r=(S.mtm(tb,half(tb))+S.mtm(tv,half(tv)))/100
LEV={0.5:"#9fc3ee",0.75:"#e8590c",1.0:"#5e9ce6",1.5:"#2f6fc4",2.0:"#1b4b8f"}; SUG=0.75
INK="#1f1f1f"; INK2="#6b6b6b"; GRID="#e7e7e7"
plt.rcParams.update({"text.parse_math":False,"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":GRID,"xtick.color":INK2,"ytick.color":INK2,"axes.labelcolor":INK2})
fig,(a1,a2)=plt.subplots(2,1,figsize=(11.5,7.6),sharex=True,gridspec_kw=dict(height_ratios=[3,1.4],hspace=0.12))
rows=[]
for sc,c in LEV.items():
    x=r*sc; eq=pd.Series(1000*np.cumprod(1+x),index=D); st=S.stats(x); dd=(eq/eq.cummax()-1)*100
    m=(1+pd.Series(x,index=D)).groupby(D.tz_localize(None).to_period("M")).prod()-1
    sug=sc==SUG; lw=3.2 if sug else 1.6; z=5 if sug else 2
    lab=f"{sc:g}% risk: ${eq.iloc[-1]:,.0f}, {st['cagr']:.0f}%/yr, worst DD {st['mdd']:.0f}%"+("   ← SUGGESTED" if sug else "")
    a1.plot(eq.index,eq.values,color=c,lw=lw,zorder=z,label=lab)
    a1.annotate(f"{sc:g}%"+("  suggested" if sug else ""),(eq.index[-1],eq.iloc[-1]),xytext=(6,0),textcoords="offset points",va="center",
                color=INK,fontsize=9.5,fontweight="bold" if sug else "normal")
    a2.plot(dd.index,dd.values,color=c,lw=2.2 if sug else 1.1,zorder=z)
    rows.append((sc,eq.iloc[-1],st['cagr'],st['mdd'],m.min()*100))
a1.axhline(1000,color=INK2,lw=0.8,ls=(0,(2,3)))
a1.set_yscale("log"); a1.set_yticks([1000,2000,4000,8000,16000,30000]); a1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}")); a1.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
a1.set_ylabel("Account balance (log scale)"); a2.set_ylabel("Drawdown from peak (%)"); a2.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:.0f}%"))
a1.set_title("$1,000 account: BB-B + VOL, shorts at half size, by risk per trade\nCompounding, marked to market daily, Sep 2020 – Oct 2026",loc="left",color=INK,fontsize=11.5)
for ax in (a1,a2):
    ax.grid(axis="y",color=GRID,lw=0.8); ax.set_axisbelow(True)
    for sp in ("top","right"): ax.spines[sp].set_visible(False)
a1.legend(loc="upper left",frameon=False,fontsize=9.5)
a1.set_xlim(S.LO,pd.Timestamp("2027-03-01",tz="UTC"))
a2.set_xticks(list(pd.date_range("2021-01-01","2026-01-01",freq="YS",tz="UTC"))); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.text(0.01,0.005,"Backtest, not live results. Risk is per long trade; shorts use half. Expect live drawdowns ~1.5x these.",color=INK2,fontsize=8.5)
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"smooth_risk_levels_1000.png"); fig.savefig(p,dpi=200,bbox_inches="tight",facecolor="white"); print(p)
for row in rows: print("%.2f%%  $%8.0f  %5.1f%%/yr  DD %4.1f%%  worst month %5.1f%%"%row)
