"""How to use idle capital in the Trading 212 CFD account next to the IBS rule (6 Dec 2026).

Every option runs inside ONE CFD account, so positions only tie up margin and the cash stays
available for IBS. Daily Yahoo data, decide and fill at the close (the app decides at 15:50;
ibs-trader showed that costs about 7% of IBS profit).

Costs (Trading 212 CFD, references/backtest-standards.md):
  * 0.02% round trip per trade (spread + manual slippage), 0.03% for the small-cap index;
  * overnight financing per calendar night held = (US 3-month T-bill + 2.5%) a year on exposure
    (about 6.5% today; ~2.5% in 2009-21 when rates were zero). Stress test: flat 6.5%;
  * 0.5% FX on each holding period's P&L (GBP account, USD instrument).
Returns use dividend-adjusted closes (index CFD longs receive dividend adjustments);
signals use the raw daily high/low/close.

Everything is per GBP 10,000 of account and not compounded, so results scale linearly with size.

Usage: python cfd_capital_sim.py DATA_DIR  (DATA_DIR holds QQQ.csv SPY.csv IWM.csv DIA.csv TLT.csv
GLD.csv IRX.csv from yfinance, period='max', auto_adjust=False)
"""
import sys
import numpy as np
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
ACC = 10_000.0
FLAT_FIN = float(sys.argv[2]) if len(sys.argv) > 2 else None  # e.g. 0.065 for the stress test


def load(t):
    d = pd.read_csv(f"{D}/{t}.csv", index_col=0, parse_dates=True)
    return d[["Open", "High", "Low", "Close", "Adj Close"]].dropna()


px = {t: load(t) for t in ["QQQ", "SPY", "IWM", "DIA", "TLT", "GLD"]}
irx = pd.read_csv(f"{D}/IRX.csv", index_col=0, parse_dates=True)["Close"] / 100.0
idx = px["QQQ"].index
idx = idx[idx >= "2000-06-01"]
irx = irx.reindex(idx).ffill().fillna(0.0)


def fin_rate():
    return pd.Series(FLAT_FIN, index=idx) if FLAT_FIN else irx + 0.025


def rsi2(c, alpha=0.5):
    ch = c.diff()
    up = ch.clip(lower=0).ewm(alpha=alpha, adjust=True).mean()
    dn = (-ch.clip(upper=0)).ewm(alpha=alpha, adjust=True).mean()
    return 100 - 100 / (1 + up / dn)


def ibs_pos(t):
    """1 while held overnight from close t to close t+1 (app rule)."""
    d = px[t].reindex(idx)
    rng = d.High - d.Low
    ibs = ((d.Close - d.Low) / rng.where(rng > 0)).fillna(0.5)
    sig = ((ibs < 0.3) & (ibs.shift(1) < 0.3)) | (ibs < 0.1) | (rsi2(d.Close) < 10)
    sig &= idx.dayofweek != 4
    return sig.astype(float).where(d.Close.notna(), 0.0)


def monthly_pos(cond_at_month_end):
    """Monthly rule: decided at the month-end close, traded at the next day's close."""
    me = idx.to_series().groupby(idx.to_period("M")).max()
    p = pd.Series(np.nan, index=idx)
    for m, day in me.items():
        i = idx.get_loc(day)
        if i + 1 < len(idx):
            p.iloc[i + 1] = float(cond_at_month_end(day))
    return p.ffill().fillna(0.0)


def t3_member(t):
    a = px[t]["Adj Close"].reindex(idx)
    def cond(day):
        past = a.loc[:day - pd.DateOffset(years=1)]
        return len(past) > 200 and a.loc[day] > past.iloc[-1]
    return monthly_pos(cond)


def t1_qqq():
    a = px["QQQ"]["Adj Close"].reindex(idx)
    mclose = a.groupby(idx.to_period("M")).last()
    sma = mclose.rolling(10).mean()
    return monthly_pos(lambda day: a.loc[day] > sma.loc[day.to_period("M")])


def sleeve_pnl(t, pos, cost_rt=0.0002):
    """Daily net GBP P&L per GBP 1 of exposure (x ACC later). pos[t] = held from close t to t+1."""
    a = px[t]["Adj Close"].reindex(idx).ffill()
    ret_next = (a.shift(-1) / a - 1).fillna(0.0)
    gap = pd.Series(idx, index=idx).diff().dt.days.shift(-1).fillna(1).values
    gross = pos * ret_next
    fin = pos * fin_rate() * gap / 365.0
    turn = pos.diff().abs().fillna(pos.iloc[0])
    cost = turn * cost_rt / 2
    pnl = (gross - fin - cost).shift(1).fillna(0.0)  # book on the day it is realised
    # FX fee on each holding run's gross P&L, booked at the run's end
    held = pos.shift(1).fillna(0.0) > 0
    run = (held != held.shift()).cumsum()
    g = gross.shift(1).fillna(0.0)
    fx = pd.Series(0.0, index=idx)
    for _, grp in g[held].groupby(run[held]):
        fx[grp.index[-1]] = 0.005 * abs(grp.sum())
    return pnl - fx


def stats(pnl, lo, hi, exposure=None):
    p = pnl.loc[lo:hi]
    eq = p.cumsum()
    dd = (eq - eq.cummax()).min()
    yrs = (p.index[-1] - p.index[0]).days / 365.25
    ann = p.sum() / yrs
    yearly = p.groupby(p.index.year).sum()
    out = dict(gbp_yr=ann, worst_dd=dd, score=ann / -dd * 1000 if dd < 0 else np.nan,
               worst_day=p.min(), years_up=f"{(yearly > 0).sum()}/{len(yearly)}",
               sharpe=p.mean() / p.std() * np.sqrt(252) if p.std() > 0 else np.nan)
    if exposure is not None:
        e = exposure.loc[lo:hi]
        out["days_in_mkt"] = (e > 0).mean()
        out["avg_expo"] = e.mean()
        out["max_expo"] = e.max()
    return out


IBS = {t: ibs_pos(t) for t in ["QQQ", "SPY", "IWM", "DIA"]}
COST = {"QQQ": 0.0002, "SPY": 0.0002, "DIA": 0.0002, "IWM": 0.0003}
U = {t: sleeve_pnl(t, IBS[t], COST[t]) for t in IBS}  # per GBP 1 exposure, always full size


def ibs_multi(names, mode):
    """mode 'split': each index gets 1/n of the exposure always.
    'stack': each index gets the full exposure when it fires.
    'share': the exposure is shared among the indices that fire today."""
    P = pd.DataFrame({t: IBS[t] for t in names})
    n_fire = P.sum(axis=1)
    if mode == "split":
        W = P / len(names)
    elif mode == "stack":
        W = P
    else:
        W = P.div(n_fire.where(n_fire > 0, 1), axis=0)
    pnl = sum(sleeve_pnl(t, W[t], COST[t]) for t in names)
    return pnl, W.sum(axis=1)


options = {}
expo = {}
q = U["QQQ"]
options["A  IBS QQQ only (today)"] = q; expo["A  IBS QQQ only (today)"] = IBS["QQQ"]
for mode in ["split", "share", "stack"]:
    k = f"B-{mode}  IBS on QQQ+SPY+IWM+DIA"
    options[k], expo[k] = ibs_multi(["QQQ", "SPY", "IWM", "DIA"], mode)
k = "B-share2  IBS on QQQ+IWM (share)"
options[k], expo[k] = ibs_multi(["QQQ", "IWM"], "share")

T3 = {t: t3_member(t) for t in ["QQQ", "TLT", "GLD"]}
t3_pnl = sum(sleeve_pnl(t, T3[t] / 3) for t in T3)
t3_expo = sum(T3[t] / 3 for t in T3)
options["C  T3 CFDs alone (1x)"] = t3_pnl; expo["C  T3 CFDs alone (1x)"] = t3_expo
options["C+A  IBS QQQ + T3 CFDs (1x each)"] = q + t3_pnl
expo["C+A  IBS QQQ + T3 CFDs (1x each)"] = IBS["QQQ"] + t3_expo

bh = pd.Series(1.0, index=idx)
bh_pnl = sleeve_pnl("QQQ", bh)
options["D+A  IBS QQQ + buy&hold QQQ CFD (1x each)"] = q + bh_pnl
expo["D+A  IBS QQQ + buy&hold QQQ CFD (1x each)"] = IBS["QQQ"] + bh
t1 = t1_qqq()
options["E+A  IBS QQQ + QQQ above 10-month avg (1x each)"] = q + sleeve_pnl("QQQ", t1)
expo["E+A  IBS QQQ + QQQ above 10-month avg (1x each)"] = IBS["QQQ"] + t1

bshare, bexpo = ibs_multi(["QQQ", "SPY", "IWM", "DIA"], "share")
options["B+C  IBS 4-index share + T3 CFDs"] = bshare + t3_pnl
expo["B+C  IBS 4-index share + T3 CFDs"] = bexpo + t3_expo

PERIODS = [("2001-01-01", "2014-12-31", "2001-14"), ("2006-01-01", "2014-12-31", "2006-14"),
           ("2015-01-01", "2026-12-31", "2015-26")]

if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 30)
    tag = f"financing = {'flat %.1f%%' % (FLAT_FIN*100) if FLAT_FIN else 'T-bill + 2.5%'}"
    print(f"# Per GBP 10,000 account, 1x account exposure per sleeve, {tag}\n")
    rows = []
    for name, pnl in options.items():
        for lo, hi, lab in PERIODS:
            if lab == "2001-14" and ("T3" in name):
                continue
            s = stats(pnl * ACC, lo, hi, expo[name])
            rows.append(dict(option=name, period=lab, **s))
    r = pd.DataFrame(rows)
    r["dd_pct"] = r.worst_dd / ACC
    # return if sized so that the worst drawdown in that period = 10% of the account
    r["gbp_yr_at_10pct_dd"] = r.gbp_yr * (-0.10 * ACC / r.worst_dd)
    print(r.round({"gbp_yr": 0, "worst_dd": 0, "score": 0, "worst_day": 0, "sharpe": 2,
                   "days_in_mkt": 2, "avg_expo": 2, "max_expo": 2, "dd_pct": 3,
                   "gbp_yr_at_10pct_dd": 0}).to_string(index=False))

    print("\n# Per-index IBS (full 1x each), 2015-26 and 2001-14")
    for t in U:
        for lo, hi, lab in PERIODS[::2]:
            s = stats(U[t] * ACC, lo, hi, IBS[t])
            print(t, lab, {k: round(v, 2) if isinstance(v, float) else v for k, v in s.items()})
    P = pd.DataFrame(IBS).loc["2015":]
    print("\n# How often the indices fire (2015-26): share of days held")
    print("QQQ alone:", round(P.QQQ.mean(), 3), " any of 4:", round((P.sum(axis=1) > 0).mean(), 3),
          " days where QQQ is flat but another index fires:",
          round(((P.QQQ == 0) & (P.drop(columns="QQQ").sum(axis=1) > 0)).mean(), 3))
    print("Correlation of daily P&L (2015-26):")
    print(pd.DataFrame(U).loc["2015":].corr().round(2))
    print("\nTrades a year (2015-26):",
          {t: round((IBS[t].diff() > 0).loc['2015':].sum() / 11.9, 1) for t in IBS})
    # yearly for the main candidates
    print("\n# GBP by year per GBP 10k, 1x")
    yy = pd.DataFrame({n: options[n].loc["2006":].groupby(options[n].loc["2006":].index.year).sum() * ACC
                       for n in ["A  IBS QQQ only (today)", "B-share  IBS on QQQ+SPY+IWM+DIA",
                                 "B-stack  IBS on QQQ+SPY+IWM+DIA", "C+A  IBS QQQ + T3 CFDs (1x each)",
                                 "B+C  IBS 4-index share + T3 CFDs"]})
    print(yy.round(0).to_string())
