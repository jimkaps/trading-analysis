"""P&L of the NQ intraday volatility breakout (09:30 open +/- 0.3 x prior RTH range stop orders, stop 0.15 x ADR,
target 1 x ADR or none, flat 15:55; 1 MNQ, 1 pt + $1.24 a trade) and its correlation with ORB E (1 MNQ) and the IBS
app rule (GBP 2,000 a trade ~ $2,500, CFD costs, P&L booked on the exit day). Daily and monthly correlations use all
weekdays (0 on days without a trade). Also the three together."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("prop_tpsl.py").read(); exec(src[:src.index("ALL = []")].replace("cache=True", "cache=False"))
from common import TRAIN, TEST, tstat
D = load("nq"); days = D["days"]
prior_rng = prev_valid(np.where(D["valid"], D["hi"] - D["lo"], np.nan)); k = 0.3
ent = []
for d in range(len(days)):
    o = D["op"][d]; r = prior_rng[d]
    if not (o == o and r == r and D["adr"][d] > 0 and D["valid"][d]): continue
    bu, bd = o + k * r, o - k * r
    for m in range(WS + 1, WE):
        hh, ll = D["H"][d, m], D["L"][d, m]
        if hh != hh: continue
        u, dn = hh >= bu, ll <= bd
        if u and dn: break
        if u: ent.append((d, m, max(bu, D["O"][d, m]), 1, D["adr"][d])); break
        if dn: ent.append((d, m, min(bd, D["O"][d, m]), -1, D["adr"][d])); break
E = np.array(ent); d_, m_, e_, s_, adr_ = E[:, 0].astype(np.int64), E[:, 1].astype(np.int64), E[:, 2], E[:, 3].astype(np.int64), E[:, 4]
out = {}
for name, tg in (("VB target 1 ADR", 1.0), ("VB no target", np.nan)):
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, 0.15 * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    out[name] = pd.Series(usd(g, lo, hi, np.ones(len(d_)), "nq", 1)[0], index=days[d_])
    pd.DataFrame({"date": days[d_], "dir": s_, "entry": e_, "minute": m_, "usd": out[name].values}).to_csv(f"results/vb_trades_{'tg1' if tg == tg else 'notg'}.csv", index=False)
orb = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"]); orb = orb.groupby(pd.DatetimeIndex(orb.time).normalize()).usd.sum()
ibs = pd.read_csv("results/nq_ibs_app_trades.csv", parse_dates=["exit_time"]); ibs = ibs.groupby(pd.DatetimeIndex(ibs.exit_time).normalize()).pnl.sum() * 25
P = pd.DataFrame({"VB (tg 1 ADR)": out["VB target 1 ADR"].groupby(level=0).sum(), "VB (no target)": out["VB no target"].groupby(level=0).sum(),
                  "ORB E": orb, "IBS": ibs})
idx = pd.bdate_range("2018-01-01", "2026-11-13"); P = P.reindex(idx).fillna(0)
P["VB + ORB E + IBS"] = P["VB (tg 1 ADR)"] + P["ORB E"] + P["IBS"]; P["ORB E + IBS"] = P["ORB E"] + P["IBS"]
lines = []
def say(s=""): lines.append(s); print(s)
say("== Yearly P&L, $ (VB and ORB E at 1 MNQ; IBS at GBP 2,000 a trade ~ $2,500) ==")
Y = P.groupby(P.index.year).sum().round(0).astype(int); say(Y.to_string())
say("\n== Summary per period ==")
for lab, (s, e) in (("2018-22", TRAIN), ("2023-26", TEST), ("2018-26 all", ("2018-01-01", "2027-01-01"))):
    x = P[(P.index >= s) & (P.index < e)]; yrs = len(x) / 260
    say(f"-- {lab} --")
    for c in P.columns:
        eq = x[c].cumsum(); dd = (eq - eq.cummax()).min(); m = x[c].resample("ME").sum()
        sh = x[c].mean() / x[c].std() * np.sqrt(252) if x[c].std() > 0 else np.nan
        say(f"   {c:18s} ${x[c].sum()/yrs:7,.0f}/yr  worst DD ${dd:8,.0f}  Sharpe {sh:4.2f}  months positive {np.mean(m > 0)*100:3.0f}%  worst month ${m.min():6,.0f}  best month ${m.max():6,.0f}")
for lab, (s, e) in (("2018-22", TRAIN), ("2023-26", TEST), ("2018-26", ("2018-01-01", "2027-01-01"))):
    x = P[(P.index >= s) & (P.index < e)][["VB (tg 1 ADR)", "VB (no target)", "ORB E", "IBS"]]
    say(f"\n== Correlation {lab}: daily ==\n" + x.corr().round(2).to_string())
    say(f"== Correlation {lab}: monthly ==\n" + x.resample("ME").sum().corr().round(2).to_string())
# same-day direction vs ORB E
vb = pd.read_csv("results/vb_trades_tg1.csv", parse_dates=["date"]).set_index("date")
o2 = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"]).set_index("time")
j = vb.join(o2[["dir"]], rsuffix="_e", how="inner")
say(f"\nSame-day direction vs ORB E: both trade on {len(j)} days, opposite on {np.mean(j.dir != j.dir_e)*100:.0f}%")
x = P[["VB (tg 1 ADR)", "ORB E"]]; worst_orb = x["ORB E"] < x["ORB E"].quantile(0.05)
say(f"On ORB E's worst 5% of days VB averaged ${x['VB (tg 1 ADR)'][worst_orb].mean():.0f} (all days ${x['VB (tg 1 ADR)'].mean():.0f})")
ibs_days = P["IBS"] != 0
say(f"On IBS exit days VB averaged ${P['VB (tg 1 ADR)'][ibs_days].mean():.0f}; IBS's worst 5% of days VB ${P['VB (tg 1 ADR)'][P['IBS'] < P['IBS'][ibs_days].quantile(0.05)].mean():.0f}")
open("results/vb_pnl.txt", "w").write("\n".join(lines) + "\n")
