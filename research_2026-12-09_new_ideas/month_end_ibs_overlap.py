"""Does the month-end rebalancing signal add anything to the IBS app rule? (9 Dec 2026)

IBS app rule (daily approximation, decided on the daily QQQ bar instead of 15:50, so slightly optimistic):
  buy at the close if (IBS < 0.30 today and yesterday) or IBS < 0.10 or RSI(2, Wilder) < 10; never buy on
  a Friday; exit next close unless the signal fires again; flat over weekends. Traded on the Nasdaq-100.
Month-end rule (fixed from month_end_check.py, nothing re-tuned): long from the close 4 trading days before
  the last trading day of the month to the close 2 trading days after it, only when VFINX's month-to-date
  return (to the day before entry) is below VUSTX's. Traded on the S&P 500 (US 500 CFD) or the Nasdaq-100.
Costs (both): 0.03% per round trip, financing T-bill + 2.5%/yr per calendar night, 0.5% FX on |daily P&L|.
Each sleeve is 1x a GBP 10k account; "combined" holds both (up to 2x on overlap days).

Usage: python month_end_ibs_overlap.py YF_DIR
"""
import sys
import numpy as np
import pandas as pd

YF = sys.argv[1]
ACC = 10_000


def yf(name, col="Close"):
    d = pd.read_csv(f"{YF}/{name}.csv", header=[0, 1], index_col=0, parse_dates=True)
    return d[col].iloc[:, 0].dropna()


q = pd.read_csv(f"{YF}/QQQ.csv", header=[0, 1], index_col=0, parse_dates=True)
q = pd.DataFrame({c: q[c].iloc[:, 0] for c in ["High", "Low", "Close"]}).dropna()
days = q.index
ndx, spx = yf("NDX").reindex(days).ffill(), yf("GSPC").reindex(days).ffill()
stk, bnd = yf("VFINX", "Adj Close").reindex(days).ffill(), yf("VUSTX", "Adj Close").reindex(days).ffill()
rate = (yf("IRX").reindex(days).ffill() / 100).fillna(0.02)
nights = pd.Series(days, index=days).diff().dt.days.fillna(1)       # nights from previous close to this close

# ---- IBS app rule positions: pos[t] = held from close t to close t+1
ibs = (q.Close - q.Low) / (q.High - q.Low)
d = q.Close.diff()
up, dn = d.clip(lower=0), -d.clip(upper=0)
rsi = 100 - 100 / (1 + up.ewm(alpha=0.5, adjust=False).mean() / dn.ewm(alpha=0.5, adjust=False).mean())
sig = ((ibs < 0.3) & (ibs.shift() < 0.3)) | (ibs < 0.1) | (rsi < 10)
sig &= days.weekday != 4
ibs_pos = sig.astype(float)

# ---- month-end positions
me_pos = pd.Series(0.0, index=days)
idx = pd.Series(np.arange(len(days)), index=days)
for m, grp in idx.groupby(days.to_period("M")):
    last, prev_end = grp.iloc[-1], grp.iloc[0] - 1
    e, x = last - 4, last + 2
    if prev_end < 0 or x >= len(days) or e - 1 <= prev_end:
        continue
    rel = (stk.iloc[e - 1] / stk.iloc[prev_end] - 1) - (bnd.iloc[e - 1] / bnd.iloc[prev_end] - 1)
    if rel < 0:
        me_pos.iloc[e:x] = 1.0                                          # held close e .. close x


def daily_pnl(pos, px):
    """Net daily return earned on day t (close t-1 -> close t) by the position set at close t-1."""
    p = pos.shift().fillna(0)
    r = px.pct_change().fillna(0) * p
    entries = ((pos > 0) & (pos.shift().fillna(0) == 0)).astype(float).shift().fillna(0)
    fin = p * (rate.shift().fillna(0.02) + 0.025) / 365 * nights
    return r - fin - 0.0003 * entries - 0.005 * r.abs()


def stats(p, lo, hi):
    x = p.loc[lo:hi] * ACC
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    eq = x.cumsum()
    yearly = x.groupby(x.index.year).sum()
    return (f"£{x.sum() / yrs:6.0f}/yr  worst DD £{(eq - eq.cummax()).min():6.0f}  "
            f"Sharpe {x.mean() / x.std() * np.sqrt(252):.2f}  years up {(yearly > 0).sum()}/{len(yearly)}")


ibs_p = daily_pnl(ibs_pos, ndx)
lines = []
held_me = me_pos.shift().fillna(0) > 0
held_ibs = ibs_pos.shift().fillna(0) > 0
lines.append(f"Days in market 1999-2026: IBS {held_ibs.sum()}, month-end {held_me.sum()}, both {(held_me & held_ibs).sum()} "
             f"({(held_me & held_ibs).sum() / held_me.sum():.0%} of month-end days are also IBS days; "
             f"on random days IBS is in {held_ibs.mean():.0%} of the time)")
for name, px in [("S&P 500", spx), ("Nasdaq-100", ndx)]:
    me_p = daily_pnl(me_pos, px)
    me_only = me_p.where(~held_ibs, 0.0)
    lines.append(f"\nMonth-end on the {name}:")
    lines.append(f"  correlation of daily P&L with IBS (days either is in): "
                 f"{me_p[held_me | held_ibs].corr(ibs_p[held_me | held_ibs]):.2f}")
    for lo, hi, lab in [("1999-04-01", "2012-12-31", "1999-2012"), ("2013-01-01", "2026-12-31", "2013-2026")]:
        lines.append(f"  {lab}  IBS alone            {stats(ibs_p, lo, hi)}")
        lines.append(f"  {lab}  month-end alone      {stats(me_p, lo, hi)}")
        lines.append(f"  {lab}  month-end, IBS-free days only {stats(me_only, lo, hi)}")
        lines.append(f"  {lab}  IBS + month-end      {stats(ibs_p + me_p, lo, hi)}")
        lines.append(f"  {lab}  IBS + month-end on IBS-free days {stats(ibs_p + me_only, lo, hi)}")
    # does IBS earn more inside month-end windows? (i.e. is the month-end edge already in IBS)
    for lab, m in [("inside month-end windows", held_me), ("outside", ~held_me)]:
        x = ibs_p[held_ibs & m]
        lines.append(f"  IBS days {lab}: n={len(x)}, mean {x.mean() * 100:+.3f}% a day")
txt = "\n".join(lines)
print(txt)
open("results/month_end_ibs_overlap_output.txt", "w").write(txt)
