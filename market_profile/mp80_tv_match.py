"""80% rule: Python vs TradingView trade by trade (closes the "Not done" list of FINDINGS_2026-12-08), 9 Dec 2026.

Python side = market_profile/mp80_grid.py rules (TPO, 30-min periods, rows 0.05% of price, 70% VA), with two
additions the grid lacked:
  * CME early closes (13:00 / 13:15 ET, and the 9 Jan 2025 09:30 halt for equity index): the day ends at the halt,
    flat 5 min before it, last entry 1 h before it; yesterday's profile also stops at the halt. Dukascopy keeps
    printing flat candles after a halt, which used to leak into both the trigger and the profile.
  * exit minute and reason are recorded, so trades can be matched.
TradingView side = market_profile/tv_check/tv_run*_v3.csv (Dec 2023 - 8 Dec 2026, CME micro futures).
Prices differ by the futures basis (Dukascopy is the cash index / spot gold), so trades are matched by day,
direction and entry time; points per trade are compared on matched days.
Also: futures minus Dukascopy price at each TradingView entry, to tell whether TradingView's continuous
contract was back-adjusted (older trades would sit thousands of points below the index) or not (a basis that
decays to ~0 into each expiry and jumps at the roll).
Usage: python market_profile/mp80_tv_match.py   (needs data/mp/{NQ,ES,GC}_tv.parquet from fetch_data.py)
"""
import numpy as np
import pandas as pd
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mp80_grid import tpo                                   # noqa: E402
from tv_trade_check import trades as tv_trades, E1300, E1315  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "mp"
OUT = Path(__file__).resolve().parent
HALT = {**{k: 780 for k in E1300}, **{k: 795 for k in E1315}}
MOURN_EQ = {20250109: 570}                                  # equity index only; metals normal that day
MKT = {"NQ": dict(file="NQ_tv.parquet", tick=0.25, cost=1.62, usd=2, s=570, e=960, eq=True),
       "ES": dict(file="ES_tv.parquet", tick=0.25, cost=1.25, usd=5, s=570, e=960, eq=True),
       "GC": dict(file="GC_tv.parquet", tick=0.1, cost=0.52, usd=10, s=500, e=810, eq=False)}
RUNS = {"A": ("NQ", "tv_runA_MNQ_v3.csv", dict(P=30, k=2)),
        "C": ("NQ", "tv_runC_MNQ_v3.csv", dict(P=0, k=0)),
        "D": ("ES", "tv_runD_MES_v3.csv", dict(P=30, k=2)),
        "E": ("GC", "tv_runE_MGC_v3.csv", dict(P=30, k=2))}
BIN = 0.0005


def day_end(key, c, early=True):
    if not early:
        return c["e"]
    if c["eq"]:
        if key in MOURN_EQ:
            return MOURN_EQ[key]
        if key in HALT:
            return min(HALT[key], c["e"])
    return c["e"]


def build(name, early=True):
    c = MKT[name]
    m = pd.read_parquet(D / c["file"]).sort_index()
    m = m[~m.index.duplicated()]
    m.index = m.index.tz_convert("America/New_York")
    mins = m.index.hour * 60 + m.index.minute
    rth = m[(mins >= c["s"]) & (mins < c["e"])]
    days = []
    for d, g in rth.groupby(rth.index.date):
        key = d.year * 10000 + d.month * 100 + d.day
        end = day_end(key, c, early)
        nb = end - c["s"]
        if nb <= 0:
            continue
        gm = g.index.hour * 60 + g.index.minute
        g = g[gm < end]
        if len(g) < 0.9 * nb:
            continue
        full = pd.date_range(pd.Timestamp(d, tz="America/New_York") + pd.Timedelta(minutes=c["s"]), periods=nb, freq="1min")
        days.append((pd.Timestamp(d), key, g.reindex(full).ffill().bfill()))
    out = []
    for i in range(1, len(days)):
        _, _, g0 = days[i - 1]
        p = g0.resample("30min").agg({"high": "max", "low": "min"}).dropna()
        if len(p) < 4:
            continue
        poc, val, vah = tpo(p.high.to_numpy(), p.low.to_numpy(), g0.close.iloc[-1] * BIN, 0.7)
        out.append((days[i][0], days[i][2], poc, val, vah))
    return out


def sim(g, poc, val, vah, P, k, tick, cost):
    """mp80_grid.sim_day with target = far edge, stop = day extreme, last entry 1 h before the close."""
    O, H, L, C = (g[x].to_numpy() for x in ("open", "high", "low", "close"))
    nb = len(O)
    dead = nb - 60
    o = O[0]
    if not (o > vah or o < val) or not vah > val:
        return None
    side = 1 if o > vah else -1
    d = -side
    end = nb - 5
    e, entry, touch = -1, 0.0, False
    if P == 0:
        for j in range(dead + 1):
            if side > 0 and L[j] < vah - tick:
                e, entry, touch = j, min(O[j], vah), True; break
            if side < 0 and H[j] > val + tick:
                e, entry, touch = j, max(O[j], val), True; break
    else:
        run = 0
        for q in range(nb // P):
            cl = C[(q + 1) * P - 1]
            run = run + 1 if val < cl < vah else 0
            if run >= k:
                if (q + 1) * P <= dead:
                    e = (q + 1) * P; entry = O[e]
                break
    if e < 0 or e >= nb:
        return None
    ex = max(H[:e + (1 if touch else 0)]) if side > 0 else min(L[:e + (1 if touch else 0)])
    stop = ex + side * tick
    far = val if d < 0 else vah
    if (stop - entry) * d >= 0 or (far - entry) * d <= 0:
        return None
    xp, xj, why = O[end], end, "session end"
    for j in range(e, end):
        if (d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop):
            xp = stop if j == e and touch else (min(O[j], stop) if d > 0 else max(O[j], stop)); xj, why = j, "stop"; break
        if not (touch and j == e) and ((d > 0 and H[j] >= far + tick) or (d < 0 and L[j] <= far - tick)):
            xp, xj, why = far, j, "target"; break
    t0 = g.index[0]
    return dict(side="long" if d > 0 else "short", entry=t0 + pd.Timedelta(minutes=e), exit=t0 + pd.Timedelta(minutes=xj),
                why=why, pe=entry, px=xp, pts=d * (xp - entry) - cost, val=val, vah=vah)


def run(rk, early=True):
    name, f, kw = RUNS[rk]
    c = MKT[name]
    days = build(name, early)
    py = []
    for dt, g, poc, val, vah in days:
        r = sim(g, poc, val, vah, kw["P"], kw["k"], c["tick"], c["cost"])
        if r:
            r["date"] = dt; py.append(r)
    py = pd.DataFrame(py)
    tv = tv_trades(OUT / "tv_check" / f)
    tv["date"] = pd.to_datetime(tv.entry.dt.date)
    tv["pts"] = tv.pnl / c["usd"]
    lo, hi = max(tv.date.min(), py.date.min()), min(tv.date.max(), py.date.max())
    py, tv = py[(py.date >= lo) & (py.date <= hi)], tv[(tv.date >= lo) & (tv.date <= hi)]
    m = tv.merge(py, on="date", how="outer", suffixes=("_tv", "_py"), indicator=True)
    both = m[m._merge == "both"]
    same = both[both.side_tv == both.side_py]
    t_py = same.entry_py.dt.tz_localize(None)
    same_t = same[(same.entry_tv - t_py).abs() <= pd.Timedelta(minutes=1)]
    return dict(run=rk, name=name, m=m, py=py, tv=tv, both=both, same=same, same_t=same_t, lo=lo, hi=hi)


def basis(rk):
    """Futures (TradingView entry price) minus Dukascopy 1-min open at the same minute."""
    name, f, _ = RUNS[rk]
    m = pd.read_parquet(D / MKT[name]["file"]).sort_index()
    m.index = m.index.tz_convert("America/New_York").tz_localize(None)
    m = m[~m.index.duplicated()]                            # the repeated hour when clocks go back
    tv = tv_trades(OUT / "tv_check" / f)
    px = m.open.reindex(tv.entry.values)
    return pd.DataFrame({"entry": tv.entry.values, "fut": tv.pe.values, "idx": px.values}).dropna().assign(
        diff=lambda x: x.fut - x.idx)


def main():
    pd.set_option("display.width", 200)
    rows = []
    for rk in RUNS:
        for early in (True, False):
            r = run(rk, early)
            if not early:
                rows.append(dict(run=rk, rule="no early-close rule", py_trades=len(r["py"]), py_pts=r["py"].pts.mean(),
                                 py_usd=r["py"].pts.sum() * MKT[r["name"]]["usd"])); continue
            both, same, st = r["both"], r["same"], r["same_t"]
            usd = MKT[r["name"]]["usd"]
            rows.append(dict(run=rk, rule="early-close rule", dates=f"{r['lo']:%Y-%m-%d} - {r['hi']:%Y-%m-%d}",
                             tv_trades=len(r["tv"]), py_trades=len(r["py"]), same_day=len(both), same_side=len(same),
                             same_minute=len(st), tv_pts=r["tv"].pts.mean(), py_pts=r["py"].pts.mean(),
                             tv_usd=r["tv"].pnl.sum(), py_usd=r["py"].pts.sum() * usd,
                             corr=same.pts_tv.corr(same.pts_py), exit_agree=(same.signal.map(
                                 {"MP80 exit": "x", "session end": "session end"}).fillna("x")
                                 == same.why.map({"stop": "x", "target": "x", "session end": "session end"})).mean()))
            r["m"].to_csv(OUT / f"mp80_tv_match_run{rk}.csv", index=False)
            if rk == "A":
                only_tv = r["m"][r["m"]._merge == "left_only"]
                only_py = r["m"][r["m"]._merge == "right_only"]
                print(f"Run A: first days only in TradingView: {[f'{d:%Y-%m-%d}' for d in only_tv.date[:8]]}")
                print(f"Run A: first days only in Python:      {[f'{d:%Y-%m-%d}' for d in only_py.date[:8]]}\n")
    res = pd.DataFrame(rows)
    print(res.round(2).to_string(index=False))
    res.to_csv(OUT / "mp80_tv_match_summary.csv", index=False)
    print("\nTrades closed in the entry minute (TradingView vs Python):")
    for rk in RUNS:
        r = run(rk)
        tq = r["tv"][(r["tv"].exit - r["tv"].entry) < pd.Timedelta(minutes=1)]
        pq = r["py"][r["py"].entry == r["py"].exit]
        print(f"  run {rk}: TradingView {len(tq)} (net {tq.pts.sum():+.1f} pts), Python {len(pq)} (net {pq.pts.sum():+.1f} pts,"
              f" {pq.why.value_counts().to_dict()})")
    print("\nFutures minus Dukascopy at TradingView entries (back-adjustment test), run A, by quarter:")
    b = basis("A")
    q = b.groupby(b.entry.dt.to_period("Q"))["diff"].agg(["count", "mean", "min", "max"]).round(1)
    print(q.to_string())
    b.to_csv(OUT / "mp80_tv_basis_runA.csv", index=False)


if __name__ == "__main__":
    main()
