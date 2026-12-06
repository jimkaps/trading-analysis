"""Strategies that trade ONLY on nights the QQQ IBS rule is flat (6 Dec 2026).

The money is the same: at most one position worth 1x the account at any time, IBS on QQQ has
priority, and a filler can only hold on a night IBS does not. Rules written before running, no tuning.

Fillers (each only when QQQ IBS is flat that night):
  F1 other-index IBS: app rule on SPY, IWM or DIA (first that fires, in that order)
  F2 overnight drift: buy QQQ at the close, sell at the next open (Mon-Thu nights)
  F3 turn of month: hold QQQ from the last trading day's close to the 3rd trading day's close
  F4 trend days: hold QQQ while its close > 200-day average (re-checked every close)
  F5 IBS on gold (GLD) and long bonds (TLT): app rule, gold first
  F6 short QQQ after a strong close: IBS > 0.9 and close at a 5-day high, cover next close (Mon-Thu)
  F7 pre-holiday: hold QQQ over the night before a US market holiday weekday
Luck check: for each filler, random nights among the same IBS-flat nights (same count), 1,000 draws.

Costs as cfd_capital_sim.py (0.02% round trip, T-bill + 2.5% financing per night, 0.5% FX on P&L).
Short financing: Trading 212 charges shorts too; assume T-bill - 2.5% credit floored at a 0.5% charge
-> charged max(0.5%, 2.5% - T-bill)... kept simple: shorts pay 2.5% a year flat.

Usage: python pause_fillers.py DATA_DIR
"""
import sys
import numpy as np
import pandas as pd

sys.argv = [sys.argv[0], sys.argv[1] if len(sys.argv) > 1 else "data"]
import cfd_capital_sim as s

idx, px, ACC = s.idx, s.px, s.ACC
rng = np.random.default_rng(7)
fin = s.fin_rate()
gap = pd.Series(idx, index=idx).diff().dt.days.shift(-1).fillna(1)
dow = pd.Series(idx.dayofweek, index=idx)
qflat = s.IBS["QQQ"] == 0


def trades_from_pos(t, pos, side=1.0, cost_rt=0.0002, short_fin=0.025):
    """Close-to-close holds. pos[t]=1 means held from close t to close t+1. Returns per-trade
    net returns (on 1x exposure) and the date each trade is booked."""
    a = px[t]["Adj Close"].reindex(idx).ffill()
    r = (a.shift(-1) / a - 1).fillna(0.0)
    rate = fin if side > 0 else pd.Series(short_fin, index=idx)
    out = []
    held = pos.values > 0
    i = 0
    n = len(idx)
    while i < n:
        if held[i]:
            j = i
            while j + 1 < n and held[j + 1]:
                j += 1
            g = side * ((1 + r.iloc[i:j + 1]).prod() - 1)
            f = (rate.iloc[i:j + 1] * gap.iloc[i:j + 1] / 365).sum()
            out.append((idx[min(j + 1, n - 1)], g - f - cost_rt - 0.005 * abs(g)))
            i = j + 1
        else:
            i += 1
    return pd.Series(dict(out)) if out else pd.Series(dtype=float)


def trades_overnight(t, nights, cost_rt=0.0002):
    d = px[t].reindex(idx)
    g = (d.Open.shift(-1) / d.Close - 1).fillna(0.0)
    f = fin * gap / 365
    net = g - f - cost_rt - 0.005 * g.abs()
    sel = nights.values > 0
    return pd.Series(net.values[sel], index=idx[np.r_[np.where(sel)[0] + 1].clip(max=len(idx) - 1)])


def ibs_sig(t):
    return s.ibs_pos(t)


# ---- fillers -------------------------------------------------------------------------
F = {}
o = pd.Series(0.0, index=idx); fired = pd.Series(False, index=idx)
ftick = pd.Series("", index=idx)
for t in ["SPY", "IWM", "DIA"]:
    sel = (s.IBS[t] > 0) & qflat & ~fired
    ftick[sel] = t; fired |= sel
F1 = {t: ((ftick == t)).astype(float) for t in ["SPY", "IWM", "DIA"]}

c = px["QQQ"].reindex(idx)
F2 = (qflat & (dow < 4)).astype(float)

per = idx.to_period("M")
pos_in_m = pd.Series(idx, index=idx).groupby(per).cumcount()
last_day = pd.Series(idx, index=idx).groupby(per).transform("max") == pd.Series(idx, index=idx)
F3 = ((last_day | (pos_in_m <= 1)) & qflat).astype(float)

sma200 = c.Close.rolling(200).mean()
F4 = ((c.Close > sma200) & qflat).astype(float)

F5 = {}
fired = pd.Series(False, index=idx)
for t in ["GLD", "TLT"]:
    sig = s.ibs_pos(t).reindex(idx).fillna(0) > 0
    sel = sig & qflat & ~fired
    F5[t] = sel.astype(float); fired |= sel

r_ = c.High - c.Low
ibs_q = ((c.Close - c.Low) / r_.where(r_ > 0)).fillna(0.5)
F6 = ((ibs_q > 0.9) & (c.Close >= c.Close.rolling(5).max()) & (dow < 4) & qflat).astype(float)

# pre-holiday: next trading day is more than 1 weekday away (skips a weekday holiday)
nxt = pd.Series(idx, index=idx).shift(-1)
bdays_gap = pd.Series([np.busday_count(a.date(), b.date()) if pd.notna(b) else 1
                       for a, b in zip(idx, nxt)], index=idx)
F7 = ((bdays_gap > 1) & qflat).astype(float)

fillers = {
    "F1 other-index IBS (SPY/IWM/DIA)": [("SPY", F1["SPY"]), ("IWM", F1["IWM"]), ("DIA", F1["DIA"])],
    "F2 overnight drift QQQ (close->open)": "overnight",
    "F3 turn of month QQQ": [("QQQ", F3)],
    "F4 QQQ above 200-day avg": [("QQQ", F4)],
    "F5 IBS on gold / bonds": [("GLD", F5["GLD"]), ("TLT", F5["TLT"])],
    "F6 short QQQ after strong close": "short",
    "F7 pre-holiday QQQ": [("QQQ", F7)],
}


def filler_trades(name, spec):
    if spec == "overnight":
        return trades_overnight("QQQ", F2), F2
    if spec == "short":
        return trades_from_pos("QQQ", F6, side=-1.0), F6
    parts = [trades_from_pos(t, p, cost_rt=s.COST.get(t, 0.0002)) for t, p in spec]
    tr = pd.concat(parts).sort_index()
    pos = sum(p for _, p in spec)
    return tr, pos


def summarize(tr, lo, hi, pos=None):
    x = tr.loc[lo:hi]
    if len(x) < 5:
        return {}
    yrs = (pd.Timestamp(min(pd.Timestamp(hi), idx[-1])) - pd.Timestamp(max(pd.Timestamp(lo), idx[0]))).days / 365.25
    daily = x.groupby(x.index).sum() * ACC
    eq = daily.cumsum()
    dd = (eq - eq.cummax()).min()
    yearly = daily.groupby(daily.index.year).sum()
    res = dict(trades_yr=len(x) / yrs, win=(x > 0).mean(), net_pct=x.mean() * 100,
               t=x.mean() / x.std() * np.sqrt(len(x)), gbp_yr=x.sum() * ACC / yrs, worst_dd=dd,
               years_up=f"{(yearly > 0).sum()}/{len(yearly)}")
    if pos is not None:
        res["nights_pct"] = (pos.loc[lo:hi] > 0).mean() * 100
    return res


def luck(pos, tr, lo, hi, n=1000):
    """Random IBS-flat nights, same number of nights, 1-night holds on QQQ, same costs."""
    pool = np.where(qflat.loc[lo:hi].values)[0]
    sub = idx[(idx >= lo) & (idx <= hi)]
    k = int((pos.loc[lo:hi] > 0).sum())
    a = px["QQQ"]["Adj Close"].reindex(idx).ffill()
    r = (a.shift(-1) / a - 1).fillna(0.0).loc[lo:hi].values
    f = (fin * gap / 365).loc[lo:hi].values
    net = r - f - 0.0002 - 0.005 * np.abs(r)
    sums = np.array([net[rng.choice(pool, k, replace=k > len(pool))].sum() for _ in range(n)])
    actual = tr.loc[lo:hi].sum()
    return (sums >= actual).mean()


PER = [("2001-01-01", "2014-12-31", "2001-14"), ("2015-01-01", "2026-12-31", "2015-26")]

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    rows = []
    allpos = {}
    alltr = {}
    for name, spec in fillers.items():
        tr, pos = filler_trades(name, spec)
        alltr[name], allpos[name] = tr, pos
        for lo, hi, lab in PER:
            st = summarize(tr, lo, hi, pos)
            if not st:
                continue
            st["p_luck"] = luck(pos, tr, lo, hi) if spec != "short" else np.nan
            rows.append(dict(filler=name, period=lab, **st))
    r = pd.DataFrame(rows)
    print("# Fillers on IBS-flat nights, per GBP 10k account, 1x position (same money as IBS)\n")
    print(r.round({"trades_yr": 1, "win": 2, "net_pct": 3, "t": 1, "gbp_yr": 0, "worst_dd": 0,
                   "nights_pct": 1, "p_luck": 3}).to_string(index=False))
    print("\np_luck = share of 1,000 random sets of IBS-flat QQQ nights (same count) that made at least as much.")

    # IBS + best fillers combined, never more than 1x
    print("\n# IBS QQQ + filler combined (GBP/yr per GBP 10k, worst drawdown)")
    ibs_daily = s.U["QQQ"] * ACC
    for name in fillers:
        tr = alltr[name]
        comb = ibs_daily.add(tr.groupby(tr.index).sum() * ACC, fill_value=0)
        for lo, hi, lab in PER:
            p = comb.loc[lo:hi]; q = ibs_daily.loc[lo:hi]
            yrs = (p.index[-1] - p.index[0]).days / 365.25
            dd = (p.cumsum() - p.cumsum().cummax()).min()
            dq = (q.cumsum() - q.cumsum().cummax()).min()
            print(f"{name:40s} {lab}  IBS alone £{q.sum()/yrs:6.0f}/yr DD £{dq:6.0f}  |  with filler £{p.sum()/yrs:6.0f}/yr DD £{dd:6.0f}")
    print("\n# By year, GBP per 10k (fillers only)")
    yy = pd.DataFrame({n[:3]: (alltr[n].groupby(alltr[n].index.year).sum() * ACC) for n in fillers})
    print(yy.round(0).to_string())
