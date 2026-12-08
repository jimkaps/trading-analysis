"""Step 5: the recommended setup (BB-B + VOL, base settings, shorts at half size) vs before, on $1,000, marked to market,
plus a scaling table (risk per trade -> return and drawdown) and the equity-curve chart."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth_ens as S
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
tb,tv=S.G["BB"][S.BASE["BB"]],S.G["VOL"][S.BASE["VOL"]]; DAYS=S.DAYS
half=lambda t: np.where(t.dir.values<0,0.5,1.0)
U={"Before: BB-B + VOL, 1% each trade":(S.mtm(tb)+S.mtm(tv))/100,
   "Recommended: same, shorts at half size":(S.mtm(tb,half(tb))+S.mtm(tv,half(tv)))/100}
def acct(r,scale):
    x=r*scale; eq=1000*np.cumprod(1+x); s=pd.Series(eq,index=DAYS); st=S.stats(x)
    m=(1+pd.Series(x,index=DAYS)).groupby(DAYS.tz_localize(None).to_period("M")).prod()-1
    q=(1+pd.Series(x,index=DAYS)).groupby(DAYS.tz_localize(None).to_period("Q")).prod()-1
    yr=s.groupby(s.index.year).last(); yr=yr/yr.shift(1).fillna(1000)-1
    return s,st,m,q,yr
print("$1,000, Sep 2020 - Oct 2026, marked to market daily\n")
for k,r in U.items():
    s,st,m,q,yr=acct(r,1.0)
    print(f"{k}: end ${s.iloc[-1]:,.0f}  {st['cagr']:.1f}%/yr  worst DD {st['mdd']:.1f}%  Sharpe {st['sharpe']:.2f}  R2 {st['r2']:.2f}  "
          f"months up {(m>0).mean()*100:.0f}%  quarters up {(q>0).mean()*100:.0f}%  worst month {m.min()*100:.1f}%  worst quarter {q.min()*100:.1f}%")
    print("   by year: "+"  ".join(f"{y} {v*100:+.0f}%" for y,v in yr.items()))
r=U["Recommended: same, shorts at half size"]
print("\nScaling (recommended setup): risk per trade on longs; shorts get half")
print(f"{'risk/trade':>10} {'end $':>8} {'per yr':>7} {'worst DD':>8} {'worst month':>11}")
for sc in (0.5,0.75,1.0,1.25,1.5,2.0):
    s,st,m,q,yr=acct(r,sc); print(f"{sc:>9.2f}% {s.iloc[-1]:>8,.0f} {st['cagr']:>6.1f}% {st['mdd']:>7.1f}% {m.min()*100:>10.1f}%")
INK="#1f1f1f"; INK2="#6b6b6b"; GRID="#e7e7e7"
plt.rcParams.update({"text.parse_math":False,"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":GRID,"xtick.color":INK2,"ytick.color":INK2,"axes.labelcolor":INK2})
fig,(a1,a2)=plt.subplots(2,1,figsize=(11,7.2),sharex=True,gridspec_kw=dict(height_ratios=[3,1.3],hspace=0.12))
for (k,rr),c in zip(U.items(),("#f47230","#257de0")):
    s,st=acct(rr,1.0)[:2]; a1.plot(s.index,s.values,color=c,lw=2,label=f"{k}: ${s.iloc[-1]:,.0f}, worst drawdown {st['mdd']:.1f}%")
    a2.plot(s.index,(s/s.cummax()-1)*100,color=c,lw=1.5)
for ax in (a1,a2):
    ax.axvline(S.MID,color=INK2,lw=0.8,ls=(0,(2,3))); ax.grid(axis="y",color=GRID,lw=0.8); ax.set_axisbelow(True)
    for sp in ("top","right"): ax.spines[sp].set_visible(False)
a1.text(S.MID,0.97,"  settings checked up to here | after: out of sample",transform=a1.get_xaxis_transform(),color=INK2,fontsize=8.5,va="top")
a1.set_yscale("log"); a1.set_yticks([1000,2000,3000,5000,8000]); a1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}")); a1.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
a1.set_ylabel("Account balance (log scale)"); a2.set_ylabel("Drawdown from peak (%)"); a2.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:.0f}%"))
a1.set_title("$1,000 account: BB-B + VOL, before vs shorts at half size\nCompounding, 1% risk per trade (longs), marked to market daily, Sep 2020 – Oct 2026",loc="left",color=INK,fontsize=11.5)
a1.legend(loc="upper left",frameon=False,fontsize=9.5,bbox_to_anchor=(0,0.9))
a1.set_xlim(S.LO,pd.Timestamp("2026-11-15",tz="UTC"))
a2.set_xticks(list(pd.date_range("2021-01-01","2026-01-01",freq="YS",tz="UTC"))); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.text(0.01,0.005,"Backtest, not live results. Both legs rebuilt on Binance perp 1m. Open trades valued at each day's close.",color=INK2,fontsize=8.5)
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),"smooth_curves_1000.png"); fig.savefig(p,dpi=200,bbox_inches="tight",facecolor="white"); print(p)
