"""U1 month-end rebalancing traded on SPY and IWM (vs QQQ).

Same signal for every instrument: R = SPY minus TLT month-to-date (the stock/bond mix pension funds
rebalance). Only the traded instrument changes. Yahoo daily, Sep 2002 - Nov 2026, adjusted closes.
Rules as in u1_checks.py, nothing re-tuned:
  1. Neighbourhood: decide 3rd..6th-from-last close, k 0..4%, signal at the same close, exit last close.
  2. No look-ahead: signal from the previous close, enter at the 3rd..6th-from-last close, k 1..3%.
  3. Paper rule U1-P: thirds at the 6th/5th/4th-from-last closes (previous-close signal, k 2%), exit at
     the last close; with Trading 212 CFD costs (2/2/3 bp a side for QQQ/SPY/IWM, 6.5%/yr on longs,
     2%/yr on shorts per night, 0.5% FX on P&L) and year by year.
  4. Equal split across QQQ, SPY and IWM vs each alone.
Periods: 2002-16 (never used to design U1) | 2017-21 | 2022-26.
"""
import numpy as np
import pandas as pd
import yfinance as yf

TICK = ["QQQ", "SPY", "IWM"]
px = yf.download(["SPY", "TLT", "QQQ", "IWM"], start="2002-07-01", end="2026-12-01", auto_adjust=True,
                 progress=False)["Close"].dropna()
px.index = pd.DatetimeIndex(px.index).tz_localize(None)
mon = px.index.to_period("M")
pmc = px.groupby(mon).last().shift(1)
groups = [list(g) for _, g in pd.Series(px.index).groupby(mon)]
SIDE_BP = {"QQQ": 2, "SPY": 2, "IWM": 3}


def R_at(d):
    base = pmc.loc[d.to_period("M")]
    return (px.loc[d, "SPY"] / base["SPY"] - 1) - (px.loc[d, "TLT"] / base["TLT"] - 1)


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


def periods(net, dates):
    dates = pd.DatetimeIndex(dates)
    p1 = net[dates < "2017"]; p2 = net[(dates >= "2017") & (dates < "2022")]; p3 = net[dates >= "2022"]
    return p1.mean(), p2.mean(), p3.mean()


pd.set_option("display.width", 220)
print("1. Neighbourhood (same-close signal, exit last close, 0.02% cost), % per trade")
rows = []
for tk in TICK:
    for off in (3, 4, 5, 6):
        w = []
        for ds in groups[1:-1]:
            if len(ds) < 7:
                continue
            d = ds[-off]
            w.append((d, R_at(d), 100 * (px.loc[ds[-1], tk] / px.loc[d, tk] - 1)))
        w = pd.DataFrame(w, columns=["date", "R", "mv"])
        for k in (0.0, 0.01, 0.02, 0.03, 0.04):
            s = w[w.R.abs() >= k]
            net = (-np.sign(s.R) * s.mv - 0.02).values
            a, b, c = periods(net, s.date)
            rows.append(dict(tk=tk, off=off, k=k, n=len(net), avg=net.mean(), t=tstat(net), p1=a, p2=b, p3=c))
g = pd.DataFrame(rows)
g["all3"] = (g.p1 > 0) & (g.p2 > 0) & (g.p3 > 0)
for tk in TICK:
    x = g[g.tk == tk]
    print(f"  {tk}: positive {(x.avg > 0).sum()}/20, positive in all three periods {x.all3.sum()}/20, "
          f"median {x.avg.median():+.3f}%, t range {x.t.min():+.1f} to {x.t.max():+.1f}")
print(g.pivot_table(index=["off", "k"], columns="tk", values="avg").round(3).to_string())

print("\n2. No look-ahead (signal from the previous close), % per trade net 0.02%: avg (t) | 2002-16 | 2017-21 | 2022-26")
for off in (3, 4, 5, 6):
    for k in (0.01, 0.02, 0.03):
        line = f"  enter {off}th-from-last, k {k:.0%}: "
        for tk in TICK:
            w = []
            for ds in groups[1:-1]:
                if len(ds) < 8:
                    continue
                sig, ent = ds[-off - 1], ds[-off]
                if sig.to_period("M") != ent.to_period("M"):
                    continue
                R = R_at(sig)
                if abs(R) >= k:
                    w.append((ent, -np.sign(R) * 100 * (px.loc[ds[-1], tk] / px.loc[ent, tk] - 1) - 0.02))
            net = np.array([x[1] for x in w]); a, b, c = periods(net, [x[0] for x in w])
            line += f"{tk} {net.mean():+.2f} ({tstat(net):+.1f}) {a:+.2f}/{b:+.2f}/{c:+.2f}   "
        print(line)


def paper_rule_pnl(tk):
    """Daily % P&L (per 1 unit of exposure) of U1-P on instrument tk with CFD costs."""
    dates = px.index
    pos = pd.Series(0.0, index=dates)
    for ds in groups[1:]:
        if len(ds) < 8:
            continue
        units = 0.0
        for off in (6, 5, 4):
            d = ds[-off]
            prev = dates[dates < d][-1]
            if prev.to_period("M") == d.to_period("M"):
                R = R_at(prev)
                if abs(R) >= 0.02:
                    units += -np.sign(R) / 3
            pos.loc[d] = units
        for d in ds[-3:-1]:
            pos.loc[d] = units
        pos.loc[ds[-1]] = 0.0
    ret = px[tk].pct_change().shift(-1).fillna(0.0)
    gross = pos * ret
    turn = pos.diff().abs().fillna(pos.abs())
    nights = pd.Series(dates, index=dates).diff().shift(-1).dt.days.fillna(1).values
    fin = np.where(pos > 0, 0.065, np.where(pos < 0, 0.02, 0.0)) * pos.abs() * nights / 365
    net = gross - turn * SIDE_BP[tk] / 1e4 - fin - 0.005 * gross.abs()
    return 100 * net, pos


print("\n3. Paper rule U1-P with CFD costs, % per year on one unit of exposure (sum of daily %)")
nets = {}
for tk in TICK:
    net, pos = paper_rule_pnl(tk)
    nets[tk] = net
    yr = net.groupby(net.index.year).sum()
    eq = net.cumsum(); dd = (eq - eq.cummax()).min()
    a, b, c = (net[(net.index >= lo) & (net.index < hi)].sum() / yrs for lo, hi, yrs in
               (("2002", "2017", 14.3), ("2017", "2022", 5), ("2022", "2027", 4.92)))
    m = net.groupby(net.index.to_period("M")).sum()
    m = m[m != 0]
    print(f"  {tk}: {net.sum() / 24.25:+.2f}%/yr, worst DD {dd:+.1f}%, years positive {(yr > 0).sum()}/{len(yr)}, "
          f"month t {tstat(m):+.2f} (n {len(m)}); 2002-16 {a:+.2f}  2017-21 {b:+.2f}  2022-26 {c:+.2f} %/yr")
split = sum(nets.values()) / 3
eq = split.cumsum()
m = split.groupby(split.index.to_period("M")).sum(); m = m[m != 0]
print(f"  Equal split QQQ/SPY/IWM: {split.sum() / 24.25:+.2f}%/yr, worst DD {(eq - eq.cummax()).min():+.1f}%, month t {tstat(m):+.2f}")
c = pd.DataFrame({tk: nets[tk].groupby(nets[tk].index.to_period('M')).sum() for tk in TICK})
c = c[(c != 0).any(axis=1)]
print("  Monthly correlation of U1-P P&L between instruments:")
print(c.corr().round(2).to_string())
print("\n  U1-P on SPY, year by year (%):")
yr = nets["SPY"].groupby(nets["SPY"].index.year).sum()
print("  " + "  ".join(f"{y}:{v:+.1f}" for y, v in yr.items()))
print("  U1-P on IWM, year by year (%):")
yr = nets["IWM"].groupby(nets["IWM"].index.year).sum()
print("  " + "  ".join(f"{y}:{v:+.1f}" for y, v in yr.items()))
