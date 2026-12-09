"""U1 on the US 500 (S&P 500) next to IBS on the US Tech 100 (Nasdaq-100): overlap and ways to combine.

Same rules, costs and £2,000 unit as u1_ibs_overlap.py; the only change is that U1 trades the S&P 500.
  Run 1: 15:50 New York on Dukascopy 1-minute index data, Dec 2016 - Nov 2026 (IBS on Nasdaq-100, U1 on S&P 500).
  Run 2: daily closes 2002 - Nov 2026 (IBS on QQQ, U1 on SPY).
Combinations (positions are on two different CFDs, so P&L is added, never netted):
  IBS alone | U1 alone | stack | skip-conf (no U1 short while IBS long) | each at half U1 size |
  ibs-filter + U1 (no new IBS buys while U1 short) | reference: last session's pick, U1 half on US Tech 100.
"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf

sys.path.insert(0, "/home/user/trading-analysis/ibs-trader")
from ibs_trader.backtest import run_backtest  # noqa: E402
from ibs_trader.config import BacktestConfig, StrategyConfig  # noqa: E402
from ibs_trader.data import decision_bars  # noqa: E402
from u1_ibs_overlap import u1_positions, pnl_series, score  # noqa: E402


def per_period(p):
    lab = np.where(p.index < "2017-01-01", "2002-16", np.where(p.index < "2022-01-01", "2017-21", "2022-26"))
    out = []
    for k in sorted(set(lab)):
        s = p[lab == k]
        yrs = (s.index[-1] - s.index[0]).days / 365.25
        if yrs > 1:
            out.append(f"{k} {s.sum() / yrs:+5.0f}")
    return "  ".join(out)


def analyse(label, ibs_pos, nq_close, spx_close, dates):
    u1 = u1_positions(dates)
    ibs = ibs_pos.reindex(dates).fillna(0.0)
    inwin = u1 != 0
    print(f"\n===== {label}: {dates[0].date()} - {dates[-1].date()} =====")
    print(f"U1 position-days {int(inwin.sum())}; IBS long on {int((inwin & (ibs > 0)).sum())} of them "
          f"({(inwin & (ibs > 0)).sum() / inwin.sum():.0%}); IBS long on {(ibs > 0).mean():.0%} of all days")
    print(f"  both long: {int(((u1 > 0) & (ibs > 0)).sum())} days;  U1 short while IBS long: {int(((u1 < 0) & (ibs > 0)).sum())} days")

    p_ibs = pnl_series(ibs, nq_close, dates)
    p_u1 = pnl_series(u1, spx_close, dates)
    m = inwin.values
    print(f"  daily P&L correlation IBS (Nasdaq) vs U1 (S&P): all days {np.corrcoef(p_ibs, p_u1)[0, 1]:+.2f}, "
          f"U1 days only {np.corrcoef(p_ibs[m], p_u1[m])[0, 1]:+.2f}")
    # on conflict days, what did the long-Nasdaq / short-S&P pair make?
    rn = nq_close.pct_change().shift(-1).fillna(0.0)
    rs = spx_close.pct_change().shift(-1).fillna(0.0)
    conf = (u1 < 0) & (ibs > 0)
    pair = 100 * (rn[conf] - rs[conf])
    print(f"  conflict days: IBS (Nasdaq) gross {100 * rn[conf].mean():+.3f}%/day, S&P {100 * rs[conf].mean():+.3f}%/day, "
          f"long Nasdaq / short S&P {pair.mean():+.3f}%/day (n {conf.sum()})")

    skip = u1.where(~conf, 0.0)
    f = ibs.copy()
    for k in range(len(f)):
        if u1.iloc[k] < 0 and ibs.iloc[k] > 0 and (k == 0 or f.iloc[k - 1] == 0):
            f.iloc[k] = 0.0
    combos = {
        "IBS alone": (ibs, 0 * u1),
        "U1 alone (US 500)": (0 * ibs, u1),
        "stack": (ibs, u1),
        "stack, U1 half": (ibs, 0.5 * u1),
        "skip-conf": (ibs, skip),
        "skip-conf, U1 half": (ibs, 0.5 * skip),
        "ibs-filter + U1 half": (f, 0.5 * u1),
    }
    print(f"  {'combo':22s} {'£/yr':>6s} {'worst DD':>9s} {'score':>6s} {'DD low':>11s}  by period (£/yr)")
    for nm, (pi, pu) in combos.items():
        p = pnl_series(pi, nq_close, dates) + pnl_series(pu, spx_close, dates)
        a, dd, sc = score(p)
        low = (p.cumsum() - p.cumsum().cummax()).idxmin().date()
        print(f"  {nm:22s} {a:+6.0f} {dd:+9.0f} {sc:6.0f} {str(low):>11s}  {per_period(p)}")
    # reference: last session's pick (U1 half on the same Nasdaq CFD, skip-conf)
    p = pnl_series(ibs + 0.5 * skip, nq_close, dates)
    a, dd, sc = score(p)
    print(f"  {'ref: U1 half on US Tech':22s} {a:+6.0f} {dd:+9.0f} {sc:6.0f} {'':>11s}  {per_period(p)}")


# ---- Run 1: 15:50 on 1-minute data, last 10 years
snaps = {}
fulls = {}
for k, f in (("nq", "nq_1m_2016.parquet"), ("spx", "es_1m_2016.parquet")):
    m = pd.read_parquet("/home/user/trading-analysis/data/" + f)
    m.columns = [c.capitalize() for c in m.columns]
    fulls[k], snaps[k] = decision_bars(m)
res = run_backtest(fulls["nq"], StrategyConfig(), BacktestConfig(), start="2016-12-01", snap=snaps["nq"])
dates = res.position.index.intersection(snaps["spx"].index)
analyse("15:50, IBS on Nasdaq-100, U1 on S&P 500 (last 10 years)", res.position,
        snaps["nq"]["Close"].reindex(dates), snaps["spx"]["Close"].reindex(dates), dates)

# ---- Run 2: daily closes 2002-2026 (IBS on QQQ, U1 on SPY)
px = yf.download(["QQQ", "SPY"], start="2002-07-01", end="2026-12-01", auto_adjust=False, progress=False)
q = px.xs("QQQ", axis=1, level=1)[["Open", "High", "Low", "Close"]].dropna()
q.index = pd.DatetimeIndex(q.index).tz_localize(None)
spy = px.xs("SPY", axis=1, level=1)["Close"].dropna()
spy.index = pd.DatetimeIndex(spy.index).tz_localize(None)
res_q = run_backtest(q, StrategyConfig(), BacktestConfig(), start="2002-09-01")
dq = res_q.position.index.intersection(spy.index)
analyse("Daily closes, IBS on QQQ, U1 on SPY (2002-2026)", res_q.position, q["Close"].reindex(dq), spy.reindex(dq), dq)
