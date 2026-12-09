"""1-hour swing-low / swing-high stops with bigger buffers on NQ ORB preset E (Nasdaq-100 1-min, 2014-26).

Rules written before running (9 Dec 2026):
  Entry and base exit = preset E (range 07:30-08:30 London, stop 1 x ADR14, no target, flat 15:55 New York).
  1h bars built from the 1-minute data on London clock hours (weekdays). Swing = 1h bar whose low (high) is the
  lowest (highest) of n bars each side, usable once confirmed. Buffer = k x ATR14 of the 1h bars.
  Shown for longs, mirrored for shorts.
    first stop : first stop at the most recent confirmed 1h swing low below the entry - buffer (instead of 1 x ADR);
                 used only if 0.25-3 x ADR from the entry, else 1 x ADR
    trail      : 1 x ADR first stop, then at every 1h close the stop ratchets to the last confirmed 1h swing low - buffer
    first+trail: both
  Settings: n = 2, 3, 5; k = 0.5, 1.0, 1.5, 2.0 -> 36 variants. Stops checked minute by minute; costs 1 point +
  $1.24 per MNQ round trip. Luck check (first-stop variants): stop distances shuffled between days, 100 draws.
Usage: python orb_swing1h.py ../nq_1m.parquet
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import orb_sweep as s  # noqa: E402
from orb_exits import PERIODS, RS, RE  # noqa: E402

NAN = np.nan
NS, KS = (2, 3, 5), (0.5, 1.0, 1.5, 2.0)
MODES = {"first stop": 1, "trail": 2, "first+trail": 3}
rng = np.random.default_rng(8)


@njit
def sim_day(O, H, L, C, d, ex, adr, sl, sh, lsl, lsh, atr1, mode, k, over):
    rh = -1e18; rl = 1e18; nbar = 0; nflat = 0
    for m in range(RS, RE):
        h = H[d, m]
        if h == h:
            nbar += 1
            if h > rh: rh = h
            if L[d, m] < rl: rl = L[d, m]
            if h == L[d, m]: nflat += 1
    if nbar < (RE - RS) * 0.8 or nflat > nbar * 0.5 or rh <= rl or not adr > 0:
        return NAN, NAN
    side = 0; ent = -1; px = 0.0
    for m in range(RE, ex):
        h = H[d, m]
        if h != h:
            continue
        o = O[d, m]; a = h >= rh; b = L[d, m] <= rl
        if a or b:
            if o >= rh: side = 1; px = o
            elif o <= rl: side = -1; px = o
            elif a and b:
                if rh - o <= o - rl: side = 1; px = rh
                else: side = -1; px = rl
            elif a: side = 1; px = rh
            else: side = -1; px = rl
            ent = m
            break
    if ent < 0:
        return NAN, NAN
    stop = px - side * adr
    sdist = NAN
    hb = d * 24 + ent // 60 - 1                  # last 1h bar closed before the entry minute
    if mode == 1 or mode == 3:
        if over == over:
            sdist = over * adr
        else:
            for q in range(hb, max(hb - 24 * 5, 0), -1):
                v = sl[q] if side == 1 else sh[q]
                if v == v and ((side == 1 and v < px) or (side == -1 and v > px)):
                    a1 = atr1[hb]
                    if a1 == a1:
                        dd = side * (px - (v - side * k * a1))
                        if 0.25 * adr <= dd <= 3 * adr:
                            sdist = dd
                    break
        if sdist == sdist:
            stop = px - side * sdist
    last = px
    for m in range(ent, ex):
        h = H[d, m]
        if h != h:
            continue
        lo = L[d, m]; last = C[d, m]
        if (side == 1 and lo <= stop) or (side == -1 and h >= stop):
            xp = stop; o = O[d, m]
            if m > ent and ((side == 1 and o < stop) or (side == -1 and o > stop)):
                xp = o
            return side * (xp - px), (sdist / adr if sdist == sdist else NAN)
        if (mode == 2 or mode == 3) and (m + 1) % 60 == 0:
            q = d * 24 + m // 60
            v = lsl[q] if side == 1 else lsh[q]
            a1 = atr1[q]
            if v == v and a1 == a1:
                new = v - side * k * a1
                stop = max(stop, new) if side == 1 else min(stop, new)
    return side * (last - px), (sdist / adr if sdist == sdist else NAN)


@njit
def run(O, H, L, C, exm, adr, sl, sh, lsl, lsh, atr1, mode, k, over):
    nd = O.shape[0]
    pts = np.full(nd, NAN); sd = np.full(nd, NAN)
    for d in range(nd):
        pts[d], sd[d] = sim_day(O, H, L, C, d, exm[d], adr[d], sl, sh, lsl, lsh, atr1, mode, k, over[d])
    return pts, sd


def main():
    df = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "nq_1m.parquet"))
    days, O, H, L, C = s.day_matrix(df, "Europe/London")
    wk = days.weekday < 5
    days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    nd = len(days)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rng_d = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
        h1 = np.nanmax(H.reshape(nd, 24, 60), axis=2).ravel()
        l1 = np.nanmin(L.reshape(nd, 24, 60), axis=2).ravel()
        c1 = pd.DataFrame(C.reshape(nd * 24, 60)).ffill(axis=1).iloc[:, -1].to_numpy()
    adr = pd.Series(rng_d).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    bars = pd.DataFrame({"h": h1, "l": l1, "c": c1})
    v = bars.dropna()
    pc = v.c.shift()
    tr = pd.concat([v.h - v.l, (v.h - pc).abs(), (v.l - pc).abs()], axis=1).max(axis=1)
    atr1 = tr.ewm(alpha=1 / 14, adjust=False).mean().reindex(bars.index).ffill().to_numpy()
    sw = {}
    for n in NS:                                    # swings on the valid (non-empty) hourly bars, mapped back
        w = 2 * n + 1
        slv = v.l.where(v.l == v.l.rolling(w, center=True).min()).shift(n)
        shv = v.h.where(v.h == v.h.rolling(w, center=True).max()).shift(n)
        sl = slv.reindex(bars.index).to_numpy(); sh = shv.reindex(bars.index).to_numpy()
        sw[n] = (sl, sh, pd.Series(sl).ffill().to_numpy(), pd.Series(sh).ffill().to_numpy())
    ny = pd.DatetimeIndex([pd.Timestamp(x.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55)
                           for x in days]).tz_convert("Europe/London")
    exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    nanv = np.full(nd, NAN)

    def usd(p):
        return pd.Series((p - 1.0) * 2 - 1.24, index=days)

    z = sw[2]
    base = usd(run(O, H, L, C, exm, adr, *z, atr1, 0, 0.0, nanv)[0])

    def summ(v, lo, hi):
        v = v[(v.index >= lo) & (v.index < hi)].dropna()
        yrs = (min(pd.Timestamp(hi), v.index[-1]) - pd.Timestamp(lo)).days / 365.25
        eq = v.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
        yr = v.groupby(v.index.year).sum()
        return v, yrs, dd, f"{(yr > 0).sum()}/{len(yr)}"

    rows = []
    for lab, lo, hi in PERIODS:
        v, yrs, dd, yp = summ(base, lo, hi)
        rows.append(dict(variant="E (1 x ADR stop)", period=lab, per_yr=v.sum() / yrs, dd=dd, yrs=yp, d_yr=0.0, t=0.0,
                         used=NAN, luck=NAN))
    for mname, mode in MODES.items():
        for n in NS:
            for k in KS:
                pts, sd = run(O, H, L, C, exm, adr, *sw[n], atr1, mode, k, nanv)
                real = usd(pts)
                draws = []
                if mode == 1:
                    has = ~np.isnan(sd)
                    for _ in range(100):
                        o2 = np.full(nd, NAN); o2[has] = rng.permutation(sd[has])
                        p2, _ = run(O, H, L, C, exm, adr, *sw[n], atr1, mode, k, o2)
                        draws.append(usd(p2))
                for lab, lo, hi in PERIODS:
                    v, yrs, dd, yp = summ(real, lo, hi)
                    diff = v - base.reindex(v.index)
                    tot = v.sum()
                    luck = np.mean([x[(x.index >= lo) & (x.index < hi)].sum() >= tot for x in draws]) if draws else NAN
                    used = (~np.isnan(pd.Series(sd, index=days).reindex(v.index))).mean() if mode != 2 else 1.0
                    rows.append(dict(variant=f"{mname} n{n} buf {k} ATR", period=lab, per_yr=tot / yrs, dd=dd, yrs=yp,
                                     d_yr=diff.sum() / yrs, t=diff.mean() / diff.std() * np.sqrt(len(diff)) if diff.std() > 0 else 0.0,
                                     used=used, luck=luck))
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(HERE, "orb_swing1h_results.csv"), index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    print(f"NQ ORB E with 1h swing stops, 36 variants. $ per 1 MNQ after costs; d_yr = vs E per year (same days); "
          f"t = t-stat of the daily difference; used = share of trades where the swing stop applied; luck = share of 100 "
          f"shuffled-distance draws as good. Typical 1h ATR: {np.nanmedian(atr1[-24 * 250:]):.0f} pts (last year), "
          f"ADR {np.nanmedian(adr[-250:]):.0f} pts.\n")
    order = list(dict.fromkeys(r.variant))
    out = pd.concat({c: r.pivot_table(index="variant", columns="period", values=c, sort=False).reindex(order)
                     for c in ("per_yr", "dd", "d_yr", "t", "used", "luck")}, axis=1)
    print(out.round(2).to_string())
    print("\nYears positive:\n" + r.pivot_table(index="variant", columns="period", values="yrs", aggfunc="first").reindex(order).to_string())
    vv = r[~r.variant.str.startswith("E ")]
    w = vv.groupby("variant", sort=False).d_yr.apply(lambda x: (x > 0).all())
    print(f"\nBeat E in all three periods: {', '.join(w[w].index) or 'none'}")
    b = r[r.variant.str.startswith("E ")].set_index("period")
    w2 = vv.groupby("variant", sort=False).apply(lambda g: ((g.set_index("period").per_yr / g.set_index("period").dd) > (b.per_yr / b.dd)).all())
    print(f"Better $/yr per $ of drawdown in all three periods: {', '.join(w2[w2].index) or 'none'}")


if __name__ == "__main__":
    main()
