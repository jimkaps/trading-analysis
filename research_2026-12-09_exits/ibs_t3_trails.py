"""Trailing stops not tested before, on IBS (app rule, US Tech 100 CFD) and on the T3 trend sleeve (12 Dec 2026).

Already tested on IBS (ibs_exits.py, ibs_swing1h.py): fixed ATR / structure stops, 1h swing trails (they stop
74-93% of trades). Not tested: replacing the next-day exit with a trailing stop that lets winners run.

Rules written before running.
IBS: app rule entries, decided and filled at 15:50 NY (ibs-trader + Dukascopy 1-min Jul 2013 - Nov 2026),
     Trading 212 costs (u1_ibs_overlap.pnl_series), GBP 2,000 a trade. A new entry is only taken when flat.
     base                       : the app rule as is (sell at the next 15:50 unless the signal fires again; sell Fri)
     trail k ATR, max N days    : hold from the entry; at each 15:50 exit if price < best 15:50 price since entry
                                  - k x ATR(14, daily, as of yesterday); also exit after N days; Friday exit kept
                                  k = 0.5, 1, 1.5, 2;  N = 5, 10
     same, no Friday exit       : k = 1, 2, N = 10
     Periods 2013-19 and 2020-26. Score = GBP a year / worst drawdown (x 1,000), as in the earlier IBS work.
T3 : QQQ, TLT, GLD, 1/3 each, held in a month while its 12-month return > 0 (monthly, ISA costs, as pnl_curves.py).
     trail p%                   : also sell an asset when it closes p% below its highest close since it was bought;
                                  it may come back only at a later month end (if its 12-month return is still > 0)
                                  p = 5, 10, 15, 20
     Periods 2005-15 and 2016-26 (Yahoo daily, adjusted).
Usage: python ibs_t3_trails.py
"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf

ROOT = "/home/user/trading-analysis/"
sys.path.insert(0, ROOT + "ibs-trader")
sys.path.insert(0, ROOT + "research_2026-12-10_scalping")
from ibs_trader.backtest import run_backtest  # noqa: E402
from ibs_trader.config import BacktestConfig, StrategyConfig  # noqa: E402
from ibs_trader.data import decision_bars  # noqa: E402
from u1_ibs_overlap import pnl_series  # noqa: E402

pd.set_option("display.width", 250)


def score(p, periods):
    out = {}
    for lab, lo, hi in periods:
        v = p[(p.index >= lo) & (p.index < hi)]
        yrs = (v.index[-1] - v.index[0]).days / 365.25
        eq = v.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
        out[lab] = (v.sum() / yrs, dd, 1000 * v.sum() / yrs / dd if dd > 0 else np.nan)
    return out


# ---------------------------------------------------------------- IBS
m = pd.read_parquet(ROOT + "data/nq_1m_2013_2026.parquet")
m.columns = [c.capitalize() for c in m.columns]
full, snap = decision_bars(m)
res = run_backtest(full, StrategyConfig(), BacktestConfig(), start="2013-07-01", snap=snap)
pos0 = res.position.fillna(0.0)
dates = pos0.index
px = snap["Close"].reindex(dates).values
f = full.reindex(dates)
pc = full["Close"].shift()
tr = pd.concat([full.High - full.Low, (full.High - pc).abs(), (full.Low - pc).abs()], axis=1).max(axis=1)
atr = tr.rolling(14).mean().shift().reindex(dates).values          # as of yesterday's close
entry_sig = (pos0 > 0) & (pos0.shift().fillna(0) == 0)              # base entries (signal days)
sig = entry_sig.values
fri = dates.weekday == 4


def ibs_trail(k, N, friday=True):
    pos = np.zeros(len(dates)); held = False; best = 0.0; age = 0; ent = 0.0; a = 0.0
    for i in range(len(dates)):
        if held:
            age += 1
            best = max(best, px[i])
            if px[i] < best - k * a or age >= N or (friday and fri[i]):
                held = False
        if not held and sig[i]:
            held = True; best = px[i]; age = 0; a = atr[i]
        pos[i] = 1.0 if held else 0.0
    return pd.Series(pos, index=dates)


P_IBS = [("2013-19", "2013-07-01", "2020-01-01"), ("2020-26", "2020-01-01", "2027-01-01")]
rows = []
variants = [("base: app rule (next 15:50 exit)", pos0)]
for k in (0.5, 1, 1.5, 2):
    for N in (5, 10):
        variants.append((f"trail {k} ATR, max {N} days", ibs_trail(k, N)))
for k in (1, 2):
    variants.append((f"trail {k} ATR, max 10 days, no Friday exit", ibs_trail(k, 10, friday=False)))
for name, pos in variants:
    p = pnl_series(pos, pd.Series(px, index=dates), dates)
    s = score(p, P_IBS)
    rows.append(dict(method=name, days_held=f"{pos.mean():.0%}",
                     **{f"GBP/yr {k}": round(v[0]) for k, v in s.items()},
                     **{f"worst DD {k}": round(v[1]) for k, v in s.items()},
                     **{f"score {k}": round(v[2]) for k, v in s.items()}))
ibs = pd.DataFrame(rows)
b = ibs.iloc[0]
ibs["beats base (score, both)"] = (ibs["score 2013-19"] > b["score 2013-19"]) & (ibs["score 2020-26"] > b["score 2020-26"])
ibs["beats base (GBP/yr, both)"] = (ibs["GBP/yr 2013-19"] > b["GBP/yr 2013-19"]) & (ibs["GBP/yr 2020-26"] > b["GBP/yr 2020-26"])
print("IBS app rule at 15:50, GBP 2,000 a trade, Trading 212 costs. Score = GBP a year per GBP 1,000 of worst drawdown.")
print(ibs.to_string(index=False))

# ---------------------------------------------------------------- T3
pxs = yf.download(["QQQ", "TLT", "GLD"], start="2004-01-01", end="2026-12-01", auto_adjust=True,
                  progress=False)["Close"].dropna()
pxs.index = pd.DatetimeIndex(pxs.index).tz_localize(None)
me_idx = pxs.groupby(pxs.index.to_period("M")).tail(1).index
mom = pxs.loc[me_idx] / pxs.loc[me_idx].shift(12) - 1
is_me = pxs.index.isin(me_idx)


def t3(p_trail):
    """Daily GBP P&L on GBP 2,000. Weights set at month-end closes, held from the next day; a trailed-out asset is
    sold at that day's close (held weight 0 from the next day) until a later month end re-buys it."""
    cols = pxs.columns
    w = np.zeros((len(pxs), 3)); cur = np.zeros(3); best = np.zeros(3)
    P = pxs.values
    for i in range(len(pxs)):
        if is_me[i]:
            mo = mom.loc[pxs.index[i]].values
            new = np.where(mo > 0, 1 / 3, 0.0)
            for j in range(3):
                if new[j] > 0 and cur[j] == 0:
                    best[j] = P[i, j]
            cur = np.where(np.isnan(mo), 0.0, new)
        elif p_trail:
            for j in range(3):
                if cur[j] > 0:
                    best[j] = max(best[j], P[i, j])
                    if P[i, j] < best[j] * (1 - p_trail):
                        cur[j] = 0.0
        if p_trail:
            for j in range(3):
                if cur[j] > 0:
                    best[j] = max(best[j], P[i, j])
        w[i] = cur
    W = pd.DataFrame(w, index=pxs.index, columns=cols)
    held = W.shift(1).fillna(0.0)
    ret = pxs.pct_change().fillna(0.0)
    turn = W.diff().abs().fillna(W.abs()).sum(axis=1)
    p = 2000 * ((held * ret).sum(axis=1) - turn.shift(1).fillna(0) * (0.0015 + 0.0002))
    return p[p.index >= "2005-01-01"], held


P_T3 = [("2005-15", "2005-01-01", "2016-01-01"), ("2016-26", "2016-01-01", "2027-01-01")]
rows = []
for p_tr in (0, 0.05, 0.10, 0.15, 0.20):
    p, held = t3(p_tr)
    s = score(p, P_T3)
    rows.append(dict(method="base (monthly 12-month rule)" if p_tr == 0 else f"trail {int(p_tr * 100)}% from peak",
                     invested=f"{held[held.index >= '2005-01-01'].sum(axis=1).mean():.0%}",
                     **{f"GBP/yr {k}": round(v[0]) for k, v in s.items()},
                     **{f"worst DD {k}": round(v[1]) for k, v in s.items()},
                     **{f"score {k}": round(v[2]) for k, v in s.items()}))
t3df = pd.DataFrame(rows)
b = t3df.iloc[0]
t3df["beats base (score, both)"] = (t3df["score 2005-15"] > b["score 2005-15"]) & (t3df["score 2016-26"] > b["score 2016-26"])
print("\nT3 trend sleeve, GBP 2,000, ISA costs. Score = GBP a year per GBP 1,000 of worst drawdown.")
print(t3df.to_string(index=False))
pd.concat([ibs.assign(strategy="IBS"), t3df.assign(strategy="T3")]).to_csv(
    ROOT + "research_2026-12-09_exits/ibs_t3_trails_results.csv", index=False)
