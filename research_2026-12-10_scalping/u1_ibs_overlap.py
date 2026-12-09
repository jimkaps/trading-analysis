"""U1 month-end rebalancing vs the IBS app rule: how often they overlap, and how to run both.

IBS: the app rule exactly as ibs-trader implements it (verified against the app's test fixture), deciding
and filling at 15:50 New York on Nasdaq-100 1-minute data (Dukascopy), Dec 2016 - Nov 2026.
U1-P (the paper rule in FINDINGS_2026-12-10_scalping.md): on the 6th-, 5th- and 4th-from-last trading days
of the month, at 15:50, R = SPY minus TLT month-to-date (Yahoo, previous close: the conservative version);
if |R| >= 2% add 1/3 position, short if R > 0, long if R < 0; close everything at 15:50 on the last
trading day.  (The 15:50 price stands in for the US Tech 100 CFD.)
Long history: the same comparison on QQQ daily closes 2002-2026 (IBS on QQQ full-day bars, U1 entries and
exits at closes), to have more than 10 years of month ends.

Costs (Trading 212 CFD, ibs-trader defaults): 1 bp a side, 6.5%/yr financing on longs per calendar night,
2%/yr on shorts (assumption: shorts are charged a little, not paid), 0.5% FX on P&L (approximated as 0.5%
of the absolute daily P&L).

Ways to combine, all with the same 1 unit = the IBS position size:
  stack     : position = IBS + U1 (can be -1 .. +2)
  net-cap   : stack, capped to [-1, +1] (never more than one unit in either direction)
  u1-wins   : during a U1 window use U1's position; otherwise IBS
  skip-conf : U1 only when it doesn't oppose an open IBS long; IBS untouched
  ibs-filter: IBS as normal, but no new IBS buys while U1 is short
Score = £ a year per £1,000 of worst drawdown (the repo's usual metric), at £2,000 a unit.
"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf

sys.path.insert(0, "/home/user/trading-analysis/ibs-trader")
from ibs_trader.backtest import run_backtest  # noqa: E402
from ibs_trader.config import BacktestConfig, StrategyConfig  # noqa: E402
from ibs_trader.data import decision_bars  # noqa: E402

UNIT = 2000.0
px = yf.download(["SPY", "TLT", "QQQ"], start="2002-07-01", end="2026-12-01", auto_adjust=False,
                 progress=False)
adj = px["Adj Close"].dropna()
adj.index = pd.DatetimeIndex(adj.index).tz_localize(None)
pmc = adj.groupby(adj.index.to_period("M")).last().shift(1)


def u1_positions(dates):
    """U1-P position for each date in `dates` (decision at that date; earns to the next date)."""
    pos = pd.Series(0.0, index=dates)
    side = pd.Series(0, index=dates)
    groups = [list(g) for _, g in pd.Series(dates).groupby(dates.to_period("M"))]
    yd = adj.index
    for ds in groups[1:]:
        if len(ds) < 8:
            continue
        units = 0.0
        for off in (6, 5, 4):
            d = ds[-off]
            prev = yd[yd < d]
            if len(prev) == 0:
                continue
            p = prev[-1]
            if p.to_period("M") != d.to_period("M"):
                continue  # need at least one close this month
            base = pmc.loc[p.to_period("M")]
            R = (adj.loc[p, "SPY"] / base["SPY"] - 1) - (adj.loc[p, "TLT"] / base["TLT"] - 1)
            if abs(R) >= 0.02:
                units += -np.sign(R) / 3
            pos.loc[d] = units
        for d in ds[-3:-1]:
            pos.loc[d] = units  # hold 3rd- and 2nd-from-last; flat at the last day's decision
        pos.loc[ds[-1]] = 0.0
    return pos


def pnl_series(pos, close, dates):
    """Daily £ P&L for a position path (units of UNIT), decided at each date's price."""
    ret = close.pct_change().shift(-1).fillna(0.0)  # move from today's decision price to the next one
    gross = pos * ret * UNIT
    turn = pos.diff().abs().fillna(pos.abs())
    cost = turn * UNIT * 1e-4
    nights = pd.Series(dates, index=dates).diff().shift(-1).dt.days.fillna(1).values
    fin = np.where(pos > 0, 0.065, np.where(pos < 0, 0.02, 0.0)) * np.abs(pos) * UNIT * nights / 365
    fx = 0.005 * gross.abs()
    return gross - cost - fin - fx


def score(p):
    eq = p.cumsum()
    dd = (eq - eq.cummax()).min()
    yrs = (p.index[-1] - p.index[0]).days / 365.25
    return p.sum() / yrs, dd, (p.sum() / yrs) / (-dd / 1000) if dd < 0 else np.nan


def analyse(label, ibs_pos, close, dates):
    u1 = u1_positions(dates)
    ibs = ibs_pos.reindex(dates).fillna(0.0)
    inwin = u1 != 0
    print(f"\n===== {label}: {dates[0].date()} - {dates[-1].date()} =====")
    n_win_days = int(inwin.sum())
    both_long = int(((u1 > 0) & (ibs > 0)).sum())
    opp = int(((u1 < 0) & (ibs > 0)).sum())
    print(f"U1 position-days {n_win_days}; IBS long on {int((inwin & (ibs > 0)).sum())} of them "
          f"({(inwin & (ibs > 0)).sum() / max(n_win_days, 1):.0%}); IBS long on {(ibs > 0).mean():.0%} of all days")
    print(f"  same direction (both long): {both_long} days;  opposite (U1 short, IBS long): {opp} days")
    months = dates.to_period("M")
    mwin = pd.Series(inwin.values, index=months).groupby(level=0).any()
    mov = pd.Series((inwin & (ibs > 0)).values, index=months).groupby(level=0).any()
    print(f"  months with a U1 trade: {int(mwin.sum())}; of those, months where IBS was also in at some point: {int((mwin & mov).sum())}")

    p_ibs, p_u1 = pnl_series(ibs, close, dates), pnl_series(u1, close, dates)
    c_all = np.corrcoef(p_ibs, p_u1)[0, 1]
    m = inwin.values
    c_win = np.corrcoef(p_ibs[m], p_u1[m])[0, 1]
    print(f"  daily P&L correlation IBS vs U1: all days {c_all:+.2f}, U1 days only {c_win:+.2f}")

    # IBS trades taken inside U1 windows, by U1's side
    ret = close.pct_change().shift(-1).fillna(0.0)
    r_ibs = (ibs * ret)
    for nm, mask in (("IBS days with U1 long", (u1 > 0) & (ibs > 0)), ("IBS days with U1 short", (u1 < 0) & (ibs > 0)),
                     ("IBS days outside U1", (u1 == 0) & (ibs > 0))):
        x = 100 * r_ibs[mask]
        t = x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
        print(f"  {nm:24s}: {len(x):4d} days, IBS gross {x.mean():+.3f}%/day (t {t:+.1f})")

    combos = {
        "IBS alone": ibs,
        "U1 alone": u1,
        "stack": ibs + u1,
        "net-cap": (ibs + u1).clip(-1, 1),
        "u1-wins": u1.where(inwin, ibs),
        "skip-conf": ibs + u1.where(~((u1 < 0) & (ibs > 0)), 0.0),
    }
    # ibs-filter: rebuild IBS with no new buys while U1 is short (keep exits as in the rule)
    f = ibs.copy()
    for k in range(len(f)):
        if u1.iloc[k] < 0 and ibs.iloc[k] > 0 and (k == 0 or f.iloc[k - 1] == 0):
            f.iloc[k] = 0.0
    combos["ibs-filter"] = f
    combos["ibs-filter + U1"] = f + u1
    combos["skip-conf, U1 half"] = ibs + 0.5 * u1.where(~((u1 < 0) & (ibs > 0)), 0.0)
    print(f"  {'combo':18s} {'£/yr':>7s} {'worst DD':>9s} {'score':>6s} {'DD low':>10s}  by period (£/yr)")
    for nm, pos in combos.items():
        p = pnl_series(pos, close, dates)
        a, dd, sc = score(p)
        per = p.groupby(np.where(p.index < "2017-01-01", "2002-16", np.where(p.index < "2022-01-01", "2017-21", "2022-26"))).sum()
        yrs = p.groupby(np.where(p.index < "2017-01-01", "2002-16", np.where(p.index < "2022-01-01", "2017-21", "2022-26"))).apply(
            lambda s: (s.index[-1] - s.index[0]).days / 365.25)
        perstr = "  ".join(f"{k} {per[k] / yrs[k]:+5.0f}" for k in per.index)
        eq = p.cumsum(); low = (eq - eq.cummax()).idxmin().date()
        print(f"  {nm:18s} {a:+7.0f} {dd:+9.0f} {sc:6.0f} {str(low):>10s}  {perstr}")
    return u1, ibs


if __name__ == "__main__":
    # ---- 1) 15:50 decisions on Nasdaq-100 1-minute, Dec 2016 - Nov 2026
    m = pd.read_parquet("/home/user/trading-analysis/data/nq_1m_2016.parquet")
    m.columns = [c.capitalize() for c in m.columns]
    full, snap = decision_bars(m)
    res = run_backtest(full, StrategyConfig(), BacktestConfig(), start="2016-12-01", snap=snap)
    dates = res.position.index
    close = snap["Close"].reindex(dates)
    print(f"IBS 15:50 rebuild: {len(res.trades)} trades, {res.metrics.get('trades_per_year', np.nan) if res.metrics else ''}")
    analyse("Nasdaq-100 at 15:50 (last 10 years)", res.position, close, dates)

    # ---- 2) QQQ daily closes, 2002 - Nov 2026 (longer history; both rules fill at the close)
    q = px.xs("QQQ", axis=1, level=1)[["Open", "High", "Low", "Close"]].dropna()
    q.index = pd.DatetimeIndex(q.index).tz_localize(None)
    res_q = run_backtest(q, StrategyConfig(), BacktestConfig(), start="2002-09-01")
    dq = res_q.position.index
    analyse("QQQ daily closes (2002-2026)", res_q.position, q["Close"].reindex(dq), dq)
