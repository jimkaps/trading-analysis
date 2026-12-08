import sys, os, numpy as np, pandas as pd
os.environ["MKT"]="perp"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bbopt import sig_sets
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.dates as mdates
LO,HI=pd.Timestamp("2022-12-12",tz="UTC"),pd.Timestamp("2026-11-01",tz="UTC")
tv=pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"sfp_vol_trades.csv"),parse_dates=["date"])
tv["pct"]=tv.pnl/(10000+tv.pnl.cumsum().shift(fill_value=0)); tv["date"]=tv.date.dt.tz_localize("UTC"); tv=tv[(tv.date>=LO)&(tv.date<HI)]
sfp=tv[["date","pct"]]
for key,yrs,R,days in sig_sets((240,30)):
    if key==(240,30,2.5,1.5,1,100,1,1):
        B=pd.DataFrame(dict(date=pd.to_datetime(days).tz_localize("UTC"),pct=R*0.01)); B=B[(B.date>=LO)&(B.date<HI)]
def curve(t,scale=1.0,start=1000.0):
    t=t.sort_values("date",kind="stable"); eq=start; out=[(LO,start)]
    for d,p in zip(t.date,t.pct): eq+=eq*p*scale; out.append((d,eq))
    s=pd.Series([e for _,e in out],index=[d for d,_ in out]).groupby(level=0).last()
    return s.reindex(pd.date_range(LO,HI,freq="D"),method="ffill")
series=[("Both, one account (full size)",curve(pd.concat([sfp,B])),"#257de0"),
        ("BB-B 4h alone",curve(B),"#f47230"),
        ("Both, $500 / $500",curve(pd.concat([sfp,B]),0.5),"#00b894"),
        ("SFP+VOL alone",curve(sfp),"#f2a600")]
INK="#1f1f1f"; INK2="#6b6b6b"; GRID="#e7e7e7"
plt.rcParams.update({"text.parse_math":False,"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":GRID,"axes.labelcolor":INK2,"xtick.color":INK2,"ytick.color":INK2})
fig,(a1,a2)=plt.subplots(2,1,figsize=(11,7.2),sharex=True,gridspec_kw=dict(height_ratios=[3,1.3],hspace=0.12))
for name,s,col in series:
    a1.plot(s.index,s.values,color=col,lw=2,label=name,solid_capstyle="round")
    a1.annotate(f"{name.replace(chr(92),'')}  ${s.iloc[-1]:,.0f}",(s.index[-1],s.iloc[-1]),xytext=(8,0),textcoords="offset points",va="center",color=INK,fontsize=9.5)
    dd=(s/s.cummax()-1)*100
    a2.plot(dd.index,dd.values,color=col,lw=1.5)
a1.axhline(1000,color=INK2,lw=0.8,ls=(0,(2,3)))
a1.set_ylabel("Account balance ($)"); a1.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
a1.set_title("$1,000 account: BB-B (4h Bollinger + EMA200) and SFP+VOL, alone and combined\nCompounding, Dec 2022 – Oct 2026. SFP+VOL = your TradingView trades; BB-B = rebuilt on Binance perp, 1% risk/trade",loc="left",color=INK,fontsize=11.5)
a2.set_ylabel("Drawdown from peak (%)"); a2.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:.0f}%"))
for a in (a1,a2):
    a.grid(axis="y",color=GRID,lw=0.8); a.set_axisbelow(True)
    for sp in ("top","right"): a.spines[sp].set_visible(False)
a1.legend(loc="upper left",frameon=False,fontsize=9.5,labelcolor=INK)
a2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1,7])); a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
a1.set_xlim(LO,HI+pd.Timedelta(days=300)); a2.set_xticks([t for t in pd.date_range("2023-01-01","2026-07-01",freq="6MS",tz="UTC")])
fig.text(0.01,0.005,"Backtest, not live results. BB-B's best single trade was +31% of the account; 2023 made about half its profit. Run the two on separate sub-accounts or hedge mode.",color=INK2,fontsize=8.5)
out=sys.argv[1]; fig.savefig(out,dpi=200,bbox_inches="tight",facecolor="white"); print(out)
pd.DataFrame({n:s for n,s,_ in series}).to_csv(out.replace(".png",".csv"))
