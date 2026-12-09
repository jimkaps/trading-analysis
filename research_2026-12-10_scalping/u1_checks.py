"""U1 robustness checks (written after the first U1 run; settings below are the neighbourhood, not new picks).

QQQ daily, Sep 2002 - Nov 2026, close to close, 0.02% cost, % per trade.
 1. Neighbourhood: decide at the close of the 3rd..6th-from-last trading day; exit at the close of the
    last trading day OR the 2nd trading day of the next month; k in 0..4%.
 2. Is it rebalancing or just "fade the month"? Regress the window's QQQ return on SPY MTD and TLT MTD
    separately. Rebalancing predicts: SPY MTD negative coefficient AND TLT MTD positive coefficient.
 3. Year-by-year and periods for the base rule (decide 4th-from-last, exit last day, k = 2%).
 4. Signal using a 60/40 drift measure: drift = 0.6*0.4*(SPY MTD - TLT MTD) / (1 + 0.6 SPY + 0.4 TLT)
    is proportional to SPY-TLT, so only the plain spread is used; also test QQQ-TLT and SPY-IEF.
"""
import numpy as np
import pandas as pd
import yfinance as yf

px = yf.download(["SPY", "TLT", "QQQ", "IEF"], start="2002-07-01", end="2026-12-01", auto_adjust=True,
                 progress=False)["Close"].dropna()
px.index = pd.DatetimeIndex(px.index).tz_localize(None)
mon = px.index.to_period("M")
pmc = px.groupby(mon).last().shift(1)
COST = 0.02
groups = [list(g) for _, g in pd.Series(px.index).groupby(mon)]


def windows(dec_off, exit_mode, a="SPY", b="TLT"):
    rows = []
    for gi, ds in enumerate(groups[1:-1], start=1):
        if len(ds) < 7:
            continue
        dec = ds[-dec_off]
        ex = ds[-1] if exit_mode == "last" else groups[gi + 1][1]
        base = pmc.loc[dec.to_period("M")]
        ra = px.loc[dec, a] / base[a] - 1
        rb = px.loc[dec, b] / base[b] - 1
        mv = 100 * (px.loc[ex, "QQQ"] / px.loc[dec, "QQQ"] - 1)
        rows.append((dec, ra, rb, ra - rb, mv))
    return pd.DataFrame(rows, columns=["date", "ra", "rb", "R", "mv"])


def tstat(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


print("1. Neighbourhood, % per trade net (t). Periods: 2002-16 | 2017-21 | 2022-26")
grid = []
for exit_mode in ("last", "next2"):
    for off in (3, 4, 5, 6):
        w = windows(off, exit_mode)
        for k in (0.0, 0.01, 0.02, 0.03, 0.04):
            s = w[w.R.abs() >= k]
            net = -np.sign(s.R) * s.mv - COST
            p1 = net[s.date < "2017-01-01"]; p2 = net[(s.date >= "2017-01-01") & (s.date < "2022-01-01")]
            p3 = net[s.date >= "2022-01-01"]
            grid.append(dict(exit=exit_mode, off=off, k=k, n=len(net), avg=net.mean(), t=tstat(net),
                             p1=p1.mean(), p2=p2.mean(), p3=p3.mean(), all3=(p1.mean() > 0) & (p2.mean() > 0) & (p3.mean() > 0)))
g = pd.DataFrame(grid)
pd.set_option("display.width", 200)
print(g.round(3).to_string(index=False))
print(f"positive overall: {(g.avg > 0).sum()}/{len(g)};  positive in all three periods: {g.all3.sum()}/{len(g)}")

print("\n2. Regression of the window return (decide 4th-from-last, exit last day) on SPY MTD and TLT MTD")
w = windows(4, "last")
X = np.column_stack([np.ones(len(w)), 100 * w.ra, 100 * w.rb])
for name, m in (("all", np.ones(len(w), bool)), ("2002-16", w.date < "2017"), ("2017-26", w.date >= "2017")):
    beta, res, *_ = np.linalg.lstsq(X[m], w.mv[m], rcond=None)
    resid = w.mv[m] - X[m] @ beta
    s2 = resid.var(ddof=3)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X[m].T @ X[m])))
    print(f"  {name:8s} n {m.sum():3d}  SPY MTD coef {beta[1]:+.3f} (t {beta[1] / se[1]:+.1f})   TLT MTD coef {beta[2]:+.3f} (t {beta[2] / se[2]:+.1f})")

print("\n3. Base rule (decide 4th-from-last, exit last day, k 2%) year by year, % summed")
s = w[w.R.abs() >= 0.02].copy()
s["net"] = -np.sign(s.R) * s.mv - COST
yr = s.groupby(s.date.dt.year).net.agg(["count", "sum"])
print(yr.round(2).T.to_string())
print(f"years positive {(yr['sum'] > 0).sum()}/{len(yr)}; avg {s.net.mean():+.3f}% t {tstat(s.net):+.2f}; win rate {(s.net > 0).mean():.0%}")
last10 = s[s.date >= "2016-12-01"]
print(f"last 10 years: n {len(last10)}, avg {last10.net.mean():+.3f}%, t {tstat(last10.net):+.2f}, sum {last10.net.sum():+.1f}%")

print("\n4. Other spread definitions (decide 4th-from-last, exit last day, k 2%)")
for a, b in (("QQQ", "TLT"), ("SPY", "IEF"), ("SPY", "TLT")):
    w2 = windows(4, "last", a, b)
    kk = 0.02 if b == "TLT" else 0.015
    s2 = w2[w2.R.abs() >= kk]
    net = -np.sign(s2.R) * s2.mv - COST
    print(f"  {a}-{b} (k {kk:.1%}): n {len(net)}, avg {net.mean():+.3f}%, t {tstat(net):+.2f}, "
          f"2002-16 {net[s2.date < '2017'].mean():+.3f}, 2017-26 {net[s2.date >= '2017'].mean():+.3f}")

print("\n5. Decision-time check: signal from the PREVIOUS day's close, entry at the decision day's close")
print("   (no look-ahead at all; a 15:50 decision would sit between this and the same-close version)")
for off in (3, 4, 5, 6):
    rows = []
    for gi, ds in enumerate(groups[1:-1], start=1):
        if len(ds) < 8:
            continue
        sig, ent, ex = ds[-off - 1], ds[-off], ds[-1]
        base = pmc.loc[sig.to_period("M")] if sig.to_period("M") == ent.to_period("M") else None
        if base is None:
            continue
        R = (px.loc[sig, "SPY"] / base["SPY"] - 1) - (px.loc[sig, "TLT"] / base["TLT"] - 1)
        rows.append((ent, R, 100 * (px.loc[ex, "QQQ"] / px.loc[ent, "QQQ"] - 1)))
    w3 = pd.DataFrame(rows, columns=["date", "R", "mv"])
    for k in (0.01, 0.02, 0.03):
        s3 = w3[w3.R.abs() >= k]
        net = -np.sign(s3.R) * s3.mv - COST
        p1 = net[s3.date < "2017"]; p2 = net[(s3.date >= "2017") & (s3.date < "2022")]; p3 = net[s3.date >= "2022"]
        print(f"  enter {off}th-from-last, k {k:.0%}: n {len(net)}, avg {net.mean():+.3f}% (t {tstat(net):+.2f}); "
              f"2002-16 {p1.mean():+.3f}, 2017-21 {p2.mean():+.3f}, 2022-26 {p3.mean():+.3f}")
