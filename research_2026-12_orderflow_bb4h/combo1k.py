"""$1,000 combined account, done consistently: every trade as % of equity at the time, chronological, compounding.
SFP+VOL: your TradingView trades converted to % of TradingView's own equity at the time (its built-in sizing kept).
BB: rebuilt on Binance perp, 1% of equity risked per trade (R x 1%). Window 12 Dec 2022 - 31 Oct 2026."""
import sys, os, numpy as np, pandas as pd
os.environ["MKT"]="perp"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bbopt import sig_sets
LO,HI=pd.Timestamp("2022-12-12",tz="UTC"),pd.Timestamp("2026-11-01",tz="UTC")
tv=pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"sfp_vol_trades.csv"),parse_dates=["date"])
tv["eq_before"]=10000+tv.pnl.cumsum().shift(fill_value=0); tv["pct"]=tv.pnl/tv.eq_before
tv["date"]=tv.date.dt.tz_localize("UTC"); tv=tv[(tv.date>=LO)&(tv.date<HI)]
sfp=tv[["date","pct"]].assign(strategy="SFP+VOL")
want={"BB-B 4h (recommended)":(240,30,2.5,1.5,1,100,1,1),"BB60 original":(60,20,3.0,1.5,1,50,0,0)}
bb={}
for tfl in [(240,30),(60,20)]:
    for key,yrs,R,days in sig_sets(tfl):
        for n,v in want.items():
            if key==v:
                d=pd.DataFrame(dict(date=pd.to_datetime(days).tz_localize("UTC"),pct=R*0.01,strategy=n)); bb[n]=d[(d.date>=LO)&(d.date<HI)]
def account(trades, start=1000.0, scale=1.0, compound=True):
    t=trades.sort_values("date",kind="stable"); eq=start; peak=start; mdd=0; mddp=0; path=[]
    for d,p in zip(t.date,t.pct):
        pnl=(eq if compound else start)*p*scale; eq+=pnl; peak=max(peak,eq); mdd=max(mdd,peak-eq); mddp=max(mddp,(peak-eq)/peak); path.append((d,eq))
    s=pd.Series([e for _,e in path],index=[d for d,_ in path])
    yrs=(HI-LO).days/365.25
    yearly=s.groupby(s.index.year).last().diff(); yearly.iloc[0]=s.groupby(s.index.year).last().iloc[0]-start
    return dict(end=eq,profit=eq-start,cagr=((eq/start)**(1/yrs)-1)*100,mdd=mdd,mddp=mddp*100,trades=len(t),yearly=yearly)
def show(label, trades, start=1000.0, scale=1.0, compound=True):
    r=account(trades,start,scale,compound)
    y="  ".join(f"{k}: {v:+,.0f}" for k,v in r["yearly"].items())
    print(f"{label:<54} end ${r['end']:>7,.0f}  profit ${r['profit']:>+7,.0f}  {r['cagr']:>5.1f}%/yr  worst DD -${r['mdd']:>4,.0f} ({r['mddp']:.1f}%)  trades {r['trades']}")
    print(f"{'':54} by year  {y}")
B=bb["BB-B 4h (recommended)"]; O=bb["BB60 original"]
print("=== $1,000, compounding (each trade sized from the current balance) ===")
show("SFP+VOL alone ($1,000)", sfp)
show("BB-B alone ($1,000, 1% risk)", B)
show("BB60 original alone ($1,000, 1% risk)", O)
show("BOTH on one $1,000 account (each at full size)", pd.concat([sfp,B]))
show("BOTH, split $500 / $500 (each at half size)", pd.concat([sfp,B]), scale=0.5)
show("SFP+VOL + BB60 original, one account, full size", pd.concat([sfp,O]))
print("\n=== Same, not compounded (fixed size from $1,000, for comparison with earlier tables) ===")
show("SFP+VOL alone", sfp, compound=False); show("BB-B alone", B, compound=False)
show("BOTH, one account, full size", pd.concat([sfp,B]), compound=False); show("BOTH, $500/$500", pd.concat([sfp,B]), scale=0.5, compound=False)
print(f"\nSizing check at $1,000: SFP+VOL median trade {sfp.pct.abs().median()*100:.2f}% of equity, worst {sfp.pct.min()*100:.2f}%;  BB-B worst trade {B.pct.min()*100:.2f}%, best {B.pct.max()*100:.2f}%")
