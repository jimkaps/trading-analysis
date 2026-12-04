import sys, os, numpy as np, pandas as pd
os.environ["MKT"]="perp"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbopt
from bbopt import sig_sets
want={"ORIGINAL 60/20/3.0/1.5 market":(60,20,3.0,1.5,1,50,0,0),"original + limit":(60,20,3.0,1.5,1,50,0,1),
      "A 240/30/2.5/1.0":(240,30,2.5,1.0,1,100,1,1),"B 240/30/2.5/1.5":(240,30,2.5,1.5,1,100,1,1),"C 240/40/2.25/3.0":(240,40,2.25,3.0,1,50,1,1)}
got={}
for tfl in sorted({(v[0],v[1]) for v in want.values()}):
    for key,yrs,R,days in sig_sets(tfl):
        for name,v in want.items():
            if key==v: got[name]=pd.Series(R,index=pd.to_datetime(days).tz_localize("UTC")).groupby(level=0).sum()
tv=pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"sfp_vol_trades.csv"),parse_dates=["date"]); tv["date"]=tv.date.dt.tz_localize("UTC")
tvd=tv.groupby("date").pnl.sum()
lo,hi=pd.Timestamp("2022-12-12",tz="UTC"),pd.Timestamp("2026-11-01",tz="UTC"); idx=pd.date_range(lo,hi,freq="D",inclusive="left")
def st(s):
    s=s.reindex(idx,fill_value=0.0); c=s.cumsum(); dd=(c.cummax()-c).max(); yrs=len(idx)/365.25
    return s, s.sum()/yrs, dd
tvs,tvy,tvdd=st(tvd)
print(f"Perp data, {lo.date()} to {hi.date()} (same window as your TradingView SFP+VOL), $10k, 1% risk = $100 per R, not compounded")
print(f"{'':32}{'BB alone $/yr':>14}{'worst DD':>10}{'corr w/ SFP+VOL':>17}{'COMBINED $/yr':>15}{'combined DD':>13}{'yr/DD':>7}")
print(f"{'SFP+VOL alone (TradingView)':32}{tvy:>14,.0f}{-tvdd:>10,.0f}")
for name,s in got.items():
    s=s*100; ss,y,dd=st(s); cs,cy,cdd=st(ss+tvs)
    print(f"{name:32}{y:>14,.0f}{-dd:>10,.0f}{ss.corr(tvs):>17.2f}{cy:>15,.0f}{-cdd:>13,.0f}{cy/cdd:>7.2f}")
print("\nBy year ($, perp):")
yr=pd.DataFrame({k:(v*100).groupby(v.index.year).sum() for k,v in got.items()}).T
print(yr.round(0).astype(int).to_string())
