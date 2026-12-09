"""Stop rules for IBS (US Tech 100 CFD, app rule) and BTC SFP+VOL: same four rules as the ORB E study
(orb_e_stop_rule.py), fixed in advance, checked at each month end, restart from a paper ledger:
  A  12-month P&L < 0 -> stop;  restart when paper 12-month P&L > 0
  B   6-month P&L < 0 -> stop;  restart when paper 6-month P&L > 0
  C  drawdown from peak > 1 normal yearly swing (stdev of daily P&L over the last year x sqrt(days in a year))
     -> stop; restart when paper equity recovers half the drawdown
  D  A and C -> stop;           restart as A

Series:
  IBS   app rule, GBP 2,000 a trade, decided and filled at 15:50 NY (ibs-trader + Dukascopy 1-min), Trading 212
        costs (1 bp a side, 6.5%/yr financing, 0.5% FX on P&L), Jul 2013 - Nov 2026.
        Plus an OPTIMISTIC long history: same rule on Yahoo ^NDX daily, decided at the close, 1986 - Jun 2013,
        only to see whether and when the rules would have fired in older bad spells.
  BTC   SFP+VOL live rules (research_2026-12-09_gaps/sfp_vol_live.py) on Binance spot 4h, Aug 2017 - Nov 2026,
        in R (1 R = one full risk amount), fees 0.06% a side, P&L booked on the exit day, calendar days.

Tests: real history, then 1,000 ten-year block-bootstrap paths per world ("edge real" = the whole honest sample,
"half edge", "no edge"; for IBS also "1986-2012 replay" if that period is weaker).
"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf

ROOT = "/home/user/trading-analysis/"
sys.path.insert(0, ROOT + "ibs-trader")
sys.path.insert(0, ROOT + "research_2026-12-09_gaps")
sys.path.insert(0, ROOT + "research_2026-12-10_scalping")
from ibs_trader.backtest import run_backtest  # noqa: E402
from ibs_trader.config import BacktestConfig, StrategyConfig  # noqa: E402
from ibs_trader.data import decision_bars  # noqa: E402
from u1_ibs_overlap import pnl_series  # noqa: E402
import sfp_vol_live as sv  # noqa: E402

rng = np.random.default_rng(12)
pd.set_option("display.width", 250)
PATHS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
RULES = ["none", "A", "B", "C", "D"]


def apply_rule(pnl, dates, rule, year):
    """year = days in a year for this series (252 trading or 365 calendar). Returns traded P&L, events."""
    pnl = np.asarray(pnl, float)
    n = len(pnl)
    eq = np.cumsum(pnl)
    month_end = np.r_[dates[1:].month != dates[:-1].month, True]
    live = np.ones(n, bool)
    on, events = True, []
    peak, stop_dd, stop_eq = -1e18, 0.0, 0.0
    half = year // 2
    swing = pd.Series(pnl).rolling(year, min_periods=half).std().values * np.sqrt(year)
    for i in range(n):
        live[i] = on
        peak = max(peak, eq[i])
        if not month_end[i] or rule == "none":
            continue
        r12 = eq[i] - eq[i - year] if i >= year else np.nan
        r6 = eq[i] - eq[i - half] if i >= half else np.nan
        dd = peak - eq[i]
        big_dd = dd > swing[i] if not np.isnan(swing[i]) else False
        if on:
            if {"A": r12 < 0, "B": r6 < 0, "C": big_dd, "D": (r12 < 0) and big_dd}[rule]:
                on = False; events.append((dates[i], "stop")); stop_dd, stop_eq = dd, eq[i]
        else:
            go = r12 > 0 if rule in ("A", "D") else r6 > 0 if rule == "B" else eq[i] >= stop_eq + 0.5 * stop_dd
            if go:
                on = True; events.append((dates[i], "restart")); peak = eq[i]
    return np.where(np.r_[True, live[:-1]], pnl, 0.0), events


def history(name, s, year, split):
    print(f"\n{name}: real history (stopped days count as zero)")
    rows = []
    for r in RULES:
        tr, ev = apply_rule(s.values, s.index, r, year)
        t = pd.Series(tr, index=s.index)
        eq = t.cumsum()
        rows.append({"rule": r, f"before {split[:4]}": round(t[t.index < split].sum()),
                     f"from {split[:4]}": round(t[t.index >= split].sum()), "total": round(t.sum()),
                     "worst DD": round((eq - eq.cummax()).min()), "stops": sum(x[1] == "stop" for x in ev)})
        if r != "none":
            print(f"  {r}: " + (", ".join(f"{x[1]} {x[0].date()}" for x in ev) or "never fired"))
    print(pd.DataFrame(rows).to_string(index=False))


def monte_carlo(name, worlds, year, block, unit):
    n_days = 10 * year
    dates = (pd.bdate_range if year == 252 else pd.date_range)("2030-01-01", periods=n_days)
    out = []
    for wname, (src, shift) in worlds.items():
        paths = []
        for _ in range(PATHS):
            st = rng.integers(0, len(src) - block, n_days // block + 1)
            paths.append(np.concatenate([src[k:k + block] for k in st])[:n_days] + shift)
        base = np.array([p.sum() for p in paths])
        for r in RULES[1:]:
            tot, first, s2 = [], [], 0
            for p in paths:
                tr, ev = apply_rule(p, dates, r, year)
                tot.append(tr.sum())
                st_ = [x[0] for x in ev if x[1] == "stop"]
                if st_:
                    mo = (st_[0] - dates[0]).days / 30.4
                    first.append(mo); s2 += mo <= 24
            tot = np.array(tot)
            out.append(dict(world=wname, rule=r, stopped_within_2y=f"{s2 / PATHS:.0%}",
                            median_months_to_stop=round(np.median(first)) if first else np.nan,
                            pnl_10y_always=round(base.mean(), 1), rule_minus_always=round((tot - base).mean(), 1),
                            worst10_always=round(np.percentile(base, 10), 1), worst10_rule=round(np.percentile(tot, 10), 1)))
    df = pd.DataFrame(out)
    print(f"\n{name}: Monte Carlo, {PATHS} ten-year paths per world, {block}-day blocks, P&L in {unit}")
    print(df.to_string(index=False))
    return df


def yearly(s):
    return s.groupby(s.index.year).sum().round(1).to_dict()


# ---------------------------------------------------------------- IBS, honest 15:50 version
m = pd.read_parquet(ROOT + "data/nq_1m_2013_2026.parquet")
m.columns = [c.capitalize() for c in m.columns]
full, snap = decision_bars(m)
res = run_backtest(full, StrategyConfig(), BacktestConfig(), start="2013-07-01", snap=snap)
dts = res.position.index
ibs = pnl_series(res.position.reindex(dts).fillna(0.0), snap["Close"].reindex(dts), dts)
ibs.index = pd.DatetimeIndex(ibs.index).tz_localize(None) if ibs.index.tz is not None else ibs.index
print(f"IBS 15:50, GBP 2,000 a trade, {ibs.index[0].date()} - {ibs.index[-1].date()}: total GBP {ibs.sum():,.0f}")
print("  by year:", yearly(ibs))

# ---------------------------------------------------------------- IBS, optimistic long history (close decision)
y = yf.download("^NDX", start="1985-10-01", end="2013-07-01", auto_adjust=False, progress=False)
y.columns = [c[0] if isinstance(c, tuple) else c for c in y.columns]
y.index = pd.DatetimeIndex(y.index).tz_localize(None)
y = y[["Open", "High", "Low", "Close"]].dropna()
rl = run_backtest(y, StrategyConfig(), BacktestConfig(), start="1986-01-01")
ibs_old = pnl_series(rl.position.fillna(0.0), y["Close"].reindex(rl.position.index), rl.position.index)
print(f"IBS close-decision (optimistic), ^NDX {ibs_old.index[0].date()} - {ibs_old.index[-1].date()}: "
      f"total GBP {ibs_old.sum():,.0f}")
print("  by year:", yearly(ibs_old))

history("IBS (15:50, Jul 2013 - Nov 2026)", ibs, 252, "2020-01-01")
history("IBS long history (close decision, optimistic, 1986 - Jun 2013)", ibs_old, 252, "2000-01-01")

g = ibs.values
old = ibs_old.values
old_scaled = old * (g.std() / old.std())
worlds = {"edge real": (g, 0.0), "half edge": (g, -g.mean() / 2), "no edge": (g, -g.mean())}
if old_scaled.mean() < g.mean():
    worlds["1986-2012 replay"] = (old_scaled, 0.0)
print(f"  daily mean GBP: 2013-26 {g.mean():.2f}; 1986-2012 rescaled to 2013-26 volatility {old_scaled.mean():.2f}")
mc_ibs = monte_carlo("IBS", worlds, 252, 21, "GBP at GBP 2,000 a trade")

# ---------------------------------------------------------------- BTC SFP+VOL
b = sv.load("binance_spot_4h.csv")
tr = []
for leg, (s, k) in sv.signals(b, ema200=True).items():
    t = sv.trades(b, s, k, trail="close")
    t["leg"] = leg
    tr.append(t)
tr = pd.concat(tr)
tr["Rnet"] = tr.R - 2 * 0.0006 * tr.entry / tr.dist
tr["day"] = pd.DatetimeIndex(tr.exit_t).tz_localize(None).normalize()
cal = pd.date_range(b.index[0].normalize().tz_localize(None), b.index[-1].normalize().tz_localize(None))
btc = tr.groupby("day").Rnet.sum().reindex(cal).fillna(0.0)
print(f"\nBTC SFP+VOL, {len(tr)} trades, {cal[0].date()} - {cal[-1].date()}: total {btc.sum():.1f} R "
      f"(avg {tr.Rnet.mean():+.3f} R/trade)")
print("  by year (R):", yearly(btc))
history("BTC SFP+VOL (R)", btc, 365, "2020-01-01")
gb = btc.values
mc_btc = monte_carlo("BTC SFP+VOL", {"edge real": (gb, 0.0), "half edge": (gb, -gb.mean() / 2),
                                     "no edge": (gb, -gb.mean())}, 365, 30, "R")

# ---------------------------------------------------------------- where each stands now
for name, s, year in (("IBS", ibs, 252), ("BTC SFP+VOL", btc, 365)):
    eq = s.cumsum()
    sw = s.iloc[-year:].std() * np.sqrt(year)
    print(f"\nNow ({s.index[-1].date()}) {name}: drawdown from peak {eq.max() - eq.iloc[-1]:.1f}, "
          f"normal yearly swing {sw:.1f}, last 12 months {eq.iloc[-1] - eq.iloc[-year]:+.1f}, "
          f"last 6 months {eq.iloc[-1] - eq.iloc[-year // 2]:+.1f}")
pd.concat([mc_ibs.assign(strategy="IBS"), mc_btc.assign(strategy="BTC SFP+VOL")]).to_csv(
    ROOT + "research_2026-12-10_scalping/stop_rules_ibs_btc_mc.csv", index=False)
