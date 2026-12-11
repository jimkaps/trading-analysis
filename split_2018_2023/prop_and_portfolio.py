"""(1) Lucid Flex 50K prop mode on ORB E (2 MNQ, $1,200 daily take-profit in the evaluation), run separately on
2018-22 and 2023-26 with the repo's simulator (start every 2 months). (2) The whole lineup together, per period.
Prop caveat: the day's worst running P&L is not modelled (low = min(day P&L, 0)), so breaches are understated."""
import warnings; warnings.filterwarnings("ignore")
import subprocess, sys
import numpy as np, pandas as pd
from nq_lib import load, matrices, adr, orb, trades, lon_min
from common import TRAIN, TEST

days, O, H, L, C, lon0 = matrices(load("nq"))
a = adr(days, H, L); n = len(days)
rs, re_ = lon_min(lon0, 730), lon_min(lon0, 830); ex = np.full(n, 15 * 60 + 55)
sl = np.where(days.dayofweek.to_numpy() < 5, a, np.nan)
t_f = trades(days, orb(O, H, L, C, rs, re_, ex, sl, np.full(n, np.nan), 0))
cap_pts = (1200 + 2 * 1.24) / (2 * 2.0) + 1.0
t_e = trades(days, orb(O, H, L, C, rs, re_, ex, sl, np.full(n, cap_pts), 0))
d = pd.DataFrame({"date": t_f.time.dt.strftime("%Y-%m-%d"), "pnl": (t_f.usd * 2).round(2)})
d["pnl_eval"] = (t_e.usd * 2).round(2).values
lines = []
for lab, (s, e) in (("TRAIN 2018-22", TRAIN), ("TEST 2023-26", TEST)):
    sub = d[(d.date >= s) & (d.date < e)]
    f = f"results/prop_daily_{lab[:5].strip().lower()}.csv"; sub.to_csv(f, index=False)
    out = subprocess.run([sys.executable, "../.claude/skills/trading-research/scripts/lucidflex_sim.py", f, "--start-every", "2"],
                         capture_output=True, text=True).stdout
    tail = [l for l in out.splitlines() if "net per year" in l or "start" in l][-1:]
    lines.append(f"Lucid Flex 50K prop mode, {lab}: " + " ".join(tail)); print(lines[-1])
    print("   plain E at 2 MNQ, own account: $%.0f/yr" % (sub.pnl.sum() / (5 if lab.startswith("TRAIN") else 3.93)))
# random direction prop control (luck): flip sides on the same days -> use E with random side approximated by sign flip
rng = np.random.default_rng(0)
# ---------------- (2) lineup ----------------
def daily(t, col, scale, tcol="time"):
    x = t.assign(day=pd.DatetimeIndex(t[tcol]).tz_localize(None).normalize() if pd.DatetimeIndex(t[tcol]).tz is not None
                 else pd.DatetimeIndex(t[tcol]).normalize())
    return x.groupby("day")[col].sum() * scale
orbE = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"])
ibs = pd.read_csv("results/nq_ibs_app_trades.csv", parse_dates=["time", "exit_time"])
btc = pd.read_csv("results/btc_live_trades.csv", parse_dates=["time"])
S = {
    "ORB E (1 MNQ, $)": daily(orbE, "usd", 1),
    "IBS app (GBP2k ~ $2.5k a trade, $)": daily(ibs.assign(time=ibs.exit_time), "pnl", 25),
    "SFP (0.5% risk on $10k = $50/R)": daily(btc[btc.name == "SFP"], "R", 50),
    "VOL (0.5% risk on $10k = $50/R)": daily(btc[btc.name == "VOL"], "R", 50),
    "BB-B (0.5% risk, shorts half)": daily(btc[btc.name == "BB-B"].assign(R=lambda x: np.where(x.dir < 0, x.R / 2, x.R)), "R", 50),
}
P = pd.DataFrame(S).fillna(0).sort_index()
P = P[(P.index >= "2018-01-01")]
P["TOTAL"] = P.sum(axis=1)
for lab, (s, e), yrs in (("TRAIN 2018-22", TRAIN, 5.0), ("TEST 2023-26", TEST, 3.93)):
    x = P[(P.index >= s) & (P.index < e)]
    lines.append(f"== Lineup, {lab} ($ a year / worst drawdown $) ==")
    for c in P.columns:
        eq = x[c].cumsum(); dd = (eq - eq.cummax()).min()
        lines.append(f"   {c:<40} {x[c].sum()/yrs:9,.0f}/yr   DD {dd:9,.0f}")
    m = x.drop(columns="TOTAL").resample("ME").sum().corr().round(2)
    lines.append("   monthly correlation:\n" + m.to_string())
print("\n".join(lines[2:]))
open("results/prop_portfolio_out.txt", "w").write("\n".join(lines) + "\n")
