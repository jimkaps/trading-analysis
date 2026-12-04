"""BB60 alongside SFP+VOL: combined P&L, overlap, leverage. $10k account, 1% risk ($100) per trade, no compounding
(same convention as the TradingView export: fixed $ results). Perp 1m data ends 31 Oct 2026."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of_entry import *
RISK=100.0; ACC=10_000
def trades(name, se, dirs, dist, mode, mx, mid, rule="market", W=0):
    ent,px,fee=entry_rule(se,dirs,dist,rule,W,True)
    xpx,used,xj=sim(ent,px,dirs.astype(np.int64),dist.astype(float),H,L,C,O,mid,mode,mx)
    net=dirs*(xpx/px-1)-fee-TAKER; R=net/(dist/px)
    lev=np.minimum((RISK/ACC)/(dist/px),3.0)           # notional / equity at 1% risk, capped 3x
    R=np.where((RISK/ACC)/(dist/px)>3.0, net*3.0*ACC/RISK, R)
    u=used
    return pd.DataFrame(dict(strategy=name,entry=m.index[ent[u]],exit=m.index[np.minimum(xj[u],len(m)-1)],dir=dirs[u],R=R[u],pnl=R[u]*RISK,lev=lev[u]))
sig={s[0]:s for s in signals()}
T={}
T["BB60"]=trades(*sig["BB60"])
T["BB60 (limit 0.1% 15m)"]=trades(*sig["BB60"],rule="limit 0.1%",W=15)
T["SFP (rebuilt)"]=trades(*sig["SFP"]); T["VOL (rebuilt)"]=trades(*sig["VOL"])
tv=pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"sfp_vol_trades.csv"),parse_dates=["date"])
tv["date"]=tv.date.dt.tz_localize("UTC")

def daily(df,col="exit"):
    return df.groupby(df[col].dt.floor("D")).pnl.sum()
def stats(s,lo,hi):
    s=s[(s.index>=lo)&(s.index<hi)]
    idx=pd.date_range(lo,hi,freq="D",tz="UTC",inclusive="left"); s=s.reindex(idx,fill_value=0.0)
    eq=s.cumsum(); dd=(eq-eq.cummax()).min(); yrs=len(idx)/365.25
    return s, dict(total=s.sum(), per_year=s.sum()/yrs, maxDD=dd, ratio=s.sum()/yrs/max(-dd,1))
def show(title, parts, lo, hi):
    print(f"\n=== {title}  ({lo[:10]} to {hi[:10]}, $10k, 1% risk = $100/trade, not compounded) ===")
    series={}
    for k,s in parts.items():
        ss,st_=stats(s,lo,hi); series[k]=ss
        print(f"  {k:<28} total ${st_['total']:>8,.0f}   per yr ${st_['per_year']:>7,.0f}   worst DD ${st_['maxDD']:>7,.0f}   (yr/DD {st_['ratio']:.2f})")
    comb=sum(series.values()); _,st_=stats(comb,lo,hi)
    print(f"  {'COMBINED':<28} total ${st_['total']:>8,.0f}   per yr ${st_['per_year']:>7,.0f}   worst DD ${st_['maxDD']:>7,.0f}   (yr/DD {st_['ratio']:.2f})")
    ks=list(series)
    if len(ks)==2:
        a,b=series[ks[0]],series[ks[1]]
        print(f"  correlation of daily P&L {a.corr(b):+.2f}, monthly {a.resample('ME').sum().corr(b.resample('ME').sum()):+.2f}")
    yr=pd.DataFrame({k:v.groupby(v.index.year).sum() for k,v in series.items()}); yr["COMBINED"]=yr.sum(axis=1)
    print(yr.round(0).astype(int).T.to_string())

lo,hi="2022-12-12","2026-11-01"
show("BB60 + your TradingView SFP+VOL", {"BB60 (market entry)":daily(T["BB60"]),"SFP+VOL (TradingView export)":tv.groupby(tv.date.dt.floor('D')).pnl.sum()}, lo,hi)
show("BB60 with limit entry + TradingView SFP+VOL", {"BB60 (limit 0.1% 15m)":daily(T["BB60 (limit 0.1% 15m)"]),"SFP+VOL (TradingView export)":tv.groupby(tv.date.dt.floor('D')).pnl.sum()}, lo,hi)
show("All rebuilt, longer history", {"BB60":daily(T["BB60"]),"SFP+VOL (rebuilt)":daily(pd.concat([T["SFP (rebuilt)"],T["VOL (rebuilt)"]]))}, "2020-09-01",hi)

# overlap & leverage: minute-level positions
print("\n=== Running them together (rebuilt trades, Sep 2020 - Oct 2026) ===")
idx=pd.date_range("2020-09-01",hi,freq="h",tz="UTC"); pos={}; lev={}
for k in ["BB60","SFP (rebuilt)","VOL (rebuilt)"]:
    p=np.zeros(len(idx)); lv=np.zeros(len(idx))
    for _,t in T[k].iterrows():
        a,b=idx.searchsorted(t.entry),idx.searchsorted(t.exit)
        p[a:b]=t.dir; lv[a:b]=t.lev
    pos[k]=p; lev[k]=lv
bb=pos["BB60"]; sv=np.sign(pos["SFP (rebuilt)"]+pos["VOL (rebuilt)"])
print(f"  time in a trade: BB60 {np.mean(bb!=0)*100:.0f}%, SFP/VOL {np.mean(sv!=0)*100:.0f}%, both at once {np.mean((bb!=0)&(sv!=0))*100:.0f}%")
both=(bb!=0)&(sv!=0)
print(f"  when both are open: same direction {np.mean(bb[both]==sv[both])*100:.0f}%, opposite {np.mean(bb[both]!=sv[both])*100:.0f}% (on one exchange account in one-way mode they would net out)")
tot=lev["BB60"]+lev["SFP (rebuilt)"]+lev["VOL (rebuilt)"]
print(f"  combined notional/equity: average when in a trade {tot[tot>0].mean():.2f}x, 99th pct {np.percentile(tot[tot>0],99):.2f}x, max {tot.max():.2f}x")
for k in T: print(f"  {k:<24} trades {len(T[k]):>4}, avg leverage {T[k].lev.mean():.2f}x, avg R {T[k].R.mean():+.3f}")
