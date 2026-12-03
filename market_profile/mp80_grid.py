"""80% rule (Market Profile) grid search: NQ, ES, gold; 1-minute Dukascopy data, Jun 2013 - Nov 2026.

Setup (every variant): today's regular session opens outside yesterday's value area (VA), price comes back
inside -> trade toward the other side of the VA. One trade a day, flat 5 minutes before the session end.

Grid (declared before running):
  profile   : yesterday's regular session (RTH) or full 24h session (ETH, 18:00-17:00 NY), value area 70% or 80%
              (TPO profile, 30-min periods, bins 0.05% of price, POC = most-visited bin)   -> 4
  trigger   : touch (stop order at the VA edge the moment price trades back inside), or k = 1 or 2
              consecutive 5/15/30/60-min period closes inside the VA, entry at the next 1-min open  -> 9
  deadline  : last entry 2 h after the open, or 1 h before the close                          -> 2
  target    : far VA edge, POC, halfway to the far edge, 1R, 2R, none (session close)          -> 6
  stop      : today's extreme outside the VA, or 0.25 / 0.5 / 1.0 x VA width beyond the re-entered edge,
              or none                                                                          -> 5
  (R targets need a stop) => 2,016 variants per market, 6,048 in all.
Sessions: NQ/ES 09:30-16:00 NY; gold 08:20-13:30 NY (COMEX day session, the usual gold profile session).
Costs a round trip: NQ 1.62 pts (MNQ, 2 ticks a side + $1.24), ES 1.25 pts (MES), gold 0.52 (MGC).
Stop and target in the same minute -> stop. Touch entries: stop checked in the fill minute, target from the next.
Periods: A = 2013-19 (choose), B = 2020-22 (check), C = 2023 - Nov 2026 (locked final check).
Luck control: the same grid on "fake" value areas (each day gets the VA of a random other day, scaled to
yesterday's close), 3 draws. If the real grid's winners are no better than the fake grid's, it's luck.
Usage: python market_profile/mp80_grid.py
"""
import itertools
import numpy as np
import pandas as pd
from numba import njit, prange
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "mp"
OUT = Path(__file__).resolve().parent
MKT = {
    "NQ": dict(files=["NQ_a.parquet", "NQ_b.parquet"], tick=0.25, cost=1.62, usd=2, s=570, e=960),
    "ES": dict(files=["ES.parquet"], tick=0.25, cost=1.25, usd=5, s=570, e=960),
    "GC": dict(files=["GC.parquet"], tick=0.1, cost=0.52, usd=10, s=500, e=810),
}
BIN = 0.0005


def load(files):
    m = pd.concat([pd.read_parquet(D / f) for f in files]).sort_index()
    m = m[~m.index.duplicated()]
    m.index = m.index.tz_convert("America/New_York")
    return m


def tpo(h, l, step, va):
    """POC, VAL, VAH from 30-min period highs/lows."""
    lo = np.floor(l.min() / step)
    n = int(np.floor(h.max() / step) - lo) + 1
    cnt = np.zeros(n)
    for hh, ll in zip(h, l):
        cnt[int(np.floor(ll / step) - lo): int(np.floor(hh / step) - lo) + 1] += 1
    mid = n / 2
    poc = max(range(n), key=lambda i: (cnt[i], -abs(i - mid)))
    a = b = poc
    tot, need = cnt[poc], va * cnt.sum()
    while tot < need:
        up = cnt[b + 1] if b + 1 < n else -1
        dn = cnt[a - 1] if a - 1 >= 0 else -1
        if up >= dn:
            b += 1; tot += up
        else:
            a -= 1; tot += dn
    return (lo + poc + 0.5) * step, (lo + a) * step, (lo + b + 1) * step


def build(name):
    c = MKT[name]
    m = load(c["files"])
    mins = m.index.hour * 60 + m.index.minute
    rth = m[(mins >= c["s"]) & (mins < c["e"])]
    nb = c["e"] - c["s"]
    days = []
    for d, g in rth.groupby(rth.index.date):
        if len(g) < 0.9 * nb:
            continue
        g = g[~g.index.duplicated()]
        full = pd.date_range(g.index[0].normalize() + pd.Timedelta(minutes=c["s"]), periods=nb, freq="1min")
        days.append((pd.Timestamp(d), g.reindex(full).ffill().bfill()))
    # 30-min period highs/lows for the profiles
    per30 = m.resample("30min").agg({"high": "max", "low": "min"}).dropna()
    pidx = per30.index
    nd = len(days)
    O, H, L, C = (np.stack([g[k].to_numpy() for _, g in days]) for k in ("open", "high", "low", "close"))
    dates = np.array([d for d, _ in days])
    prof = np.full((4, 3, nd), np.nan)                 # [config, (poc,val,vah), day]
    prev_close = np.full(nd, np.nan)
    for i in range(1, nd):
        d0, g0 = days[i - 1]
        prev_close[i] = g0.close.iloc[-1]
        step = g0.close.iloc[-1] * BIN
        d0z = d0.tz_localize("America/New_York")
        r0, r1 = np.searchsorted(pidx, [d0z + pd.Timedelta(minutes=c["s"]), d0z + pd.Timedelta(minutes=c["e"])])
        e0, e1 = np.searchsorted(pidx, [d0z - pd.Timedelta(hours=6), d0z + pd.Timedelta(hours=17)])
        for j, (sl, va) in enumerate([((r0, r1), .7), ((r0, r1), .8), ((e0, e1), .7), ((e0, e1), .8)]):
            p = per30.iloc[sl[0]:sl[1]]
            if len(p) >= 4:
                prof[j, :, i] = tpo(p.high.to_numpy(), p.low.to_numpy(), step, va)
    return dict(O=O, H=H, L=L, C=C, dates=dates, prof=prof, prev_close=prev_close, nb=nb)


# grid
TRIG = [(0, 0)] + [(p, k) for p in (5, 15, 30, 60) for k in (1, 2)]
DEAD = [120, -60]
TGT = ["far", "poc", "half", "1R", "2R", "none"]
STP = ["extreme", "0.25w", "0.5w", "1.0w", "none"]
GRID = [g for g in itertools.product(range(4), range(len(TRIG)), range(2), range(6), range(5))
        if not (TGT[g[3]] in ("1R", "2R") and STP[g[4]] == "none")]


@njit(cache=True)
def sim_day(O, H, L, C, poc, val, vah, P, k, dead, tgt, stp, tick, cost, nb):
    """Returns (pnl in points incl. costs or nan, reached-far flag)."""
    o = O[0]
    if not (o > vah or o < val) or not (vah > val):
        return np.nan, 0
    side = 1 if o > vah else -1           # side of the open; trade direction = -side
    d = -side
    w = vah - val
    end = nb - 5
    e = -1
    entry = 0.0
    touch = False
    if P == 0:
        for j in range(dead + 1):
            if side > 0 and L[j] < vah - tick:
                e = j; entry = min(O[j], vah); touch = True; break
            if side < 0 and H[j] > val + tick:
                e = j; entry = max(O[j], val); touch = True; break
    else:
        run = 0
        for q in range(nb // P):
            cl = C[(q + 1) * P - 1]
            if cl > val and cl < vah:
                run += 1
            else:
                run = 0
            if run >= k:
                ee = (q + 1) * P
                if ee <= dead:
                    e = ee; entry = O[ee]
                break
    if e < 0:
        return np.nan, 0
    if stp == 0:
        ex = -1e18 if side > 0 else 1e18
        for j in range(e + (1 if touch else 0)):
            ex = max(ex, H[j]) if side > 0 else min(ex, L[j])
        stop = ex + side * tick
    elif stp == 4:
        stop = np.nan
    else:
        b = 0.25 if stp == 1 else (0.5 if stp == 2 else 1.0)
        edge = vah if side > 0 else val
        stop = edge + side * b * w
    far = val if d < 0 else vah
    if stp != 4 and (stop - entry) * d >= 0:
        return np.nan, 0
    risk = abs(entry - stop) if stp != 4 else np.nan
    if tgt == 0:
        target = far
    elif tgt == 1:
        target = poc
    elif tgt == 2:
        target = entry + 0.5 * (far - entry)
    elif tgt == 3:
        target = entry + d * risk
    elif tgt == 4:
        target = entry + d * 2 * risk
    else:
        target = np.nan
    if tgt != 5 and (target - entry) * d <= 0:
        return np.nan, 0
    reached = 0
    for j in range(e, nb):
        if (d > 0 and H[j] >= far) or (d < 0 and L[j] <= far):
            reached = 1; break
    xp = O[end]
    for j in range(e, end):
        if stp != 4 and ((d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop)):
            xp = stop if j == e and touch else (min(O[j], stop) if d > 0 else max(O[j], stop))
            break
        if tgt != 5 and not (touch and j == e):
            if (d > 0 and H[j] >= target + tick) or (d < 0 and L[j] <= target - tick):
                xp = target
                break
    return d * (xp - entry) - cost, reached


@njit(parallel=True, cache=True)
def sim_grid(O, H, L, C, prof, grid, trig, deads, tick, cost, nb):
    nv, nd = grid.shape[0], O.shape[0]
    pnl = np.full((nv, nd), np.nan)
    hit = np.zeros((nv, nd), np.int8)
    for v in prange(nv):
        pc = grid[v, 0]; ti = grid[v, 1]; di = grid[v, 2]; tg = grid[v, 3]; st = grid[v, 4]
        P = trig[ti, 0]; k = trig[ti, 1]
        dead = deads[di]
        for i in range(1, nd):
            if np.isnan(prof[pc, 0, i]):
                continue
            r, h = sim_day(O[i], H[i], L[i], C[i], prof[pc, 0, i], prof[pc, 1, i], prof[pc, 2, i],
                           P, k, dead, tg, st, tick, cost, nb)
            pnl[v, i] = r
            hit[v, i] = h
    return pnl, hit


def fake_prof(prof, prev_close, rng):
    """Each day gets the VA of a random other day, as ratios to that day's previous close."""
    nd = prof.shape[2]
    ok = np.where(~np.isnan(prof[0, 0]) & ~np.isnan(prev_close))[0]
    src = rng.choice(ok, nd)
    return prof[:, :, src] / prev_close[src] * prev_close


def stats(pnl, years, usd):
    rows = {}
    for per, msk in (("A", years < 2020), ("B", (years >= 2020) & (years < 2023)), ("C", years >= 2023)):
        x = pnl[:, msk]
        n = np.sum(~np.isnan(x), 1)
        mu = np.nanmean(x, 1)
        sd = np.nanstd(x, 1, ddof=1)
        rows[f"n_{per}"] = n
        rows[f"pts_{per}"] = mu
        rows[f"t_{per}"] = mu / sd * np.sqrt(n)
        rows[f"usd_yr_{per}"] = np.nansum(x, 1) * usd / len(np.unique(years[msk]))
    return pd.DataFrame(rows)


def main():
    grid = np.array(GRID, np.int64)
    trig = np.array(TRIG, np.int64)
    meta = pd.DataFrame(GRID, columns=["prof", "trig", "dead", "tgt", "stop"])
    meta["prof"] = meta.prof.map({0: "RTH 70%", 1: "RTH 80%", 2: "ETH 70%", 3: "ETH 80%"})
    meta["trig"] = meta.trig.map(lambda i: "touch" if TRIG[i][0] == 0 else f"{TRIG[i][1]}x{TRIG[i][0]}m close")
    meta["dead"] = meta.dead.map({0: "2h after open", 1: "1h before close"})
    meta["tgt"] = meta.tgt.map(dict(enumerate(TGT)))
    meta["stop"] = meta.stop.map(dict(enumerate(STP)))
    allres, nulls, hits = [], [], []
    rng = np.random.default_rng(3)
    for name, c in MKT.items():
        if not all((D / f).exists() for f in c["files"]):
            print("skip", name); continue
        b = build(name)
        years = np.array([d.year for d in b["dates"]])
        deads = np.array([120, b["nb"] - 60], np.int64)
        args = (b["O"], b["H"], b["L"], b["C"])
        pnl, hit = sim_grid(*args, b["prof"], grid, trig, deads, c["tick"], c["cost"], b["nb"])
        res = pd.concat([meta, stats(pnl, years, c["usd"])], axis=1).assign(mkt=name)
        allres.append(res)
        took = ~np.isnan(pnl)
        hits.append(meta.assign(mkt=name, far_hit=(hit * took).sum(1) / took.sum(1), trades=took.sum(1)))
        for s in range(3):
            fp = fake_prof(b["prof"], b["prev_close"], rng)
            pn, _ = sim_grid(*args, fp, grid, trig, deads, c["tick"], c["cost"], b["nb"])
            nulls.append(pd.concat([meta, stats(pn, years, c["usd"])], axis=1).assign(mkt=name, draw=s))
        print(name, "done", flush=True)
    res = pd.concat(allres, ignore_index=True)
    res.to_csv(OUT / "mp80_grid_results.csv", index=False, float_format="%.4f")
    pd.concat(nulls, ignore_index=True).to_csv(OUT / "mp80_grid_null.csv", index=False, float_format="%.4f")
    pd.concat(hits, ignore_index=True).to_csv(OUT / "mp80_far_hit.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
