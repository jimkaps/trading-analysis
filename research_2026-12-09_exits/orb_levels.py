"""Take-profits and stops at chart levels on NQ ORB preset E (Nasdaq-100 1-min, 2014-19 / 2020-23 / 2024-26).

Rules written before running (9 Dec 2026):
  Entry and base exit = preset E (orb_exits.py): range 07:30-08:30 London, stop 1 x ADR14, flat 15:55 New York.
  Levels are fixed at 08:30 London (end of the range) from earlier data. "Day" = 00:00-21:00 London (as the ADR).
  Shown for longs (break of the range high); mirrored for shorts.
  Targets (full exit; at least 0.1 x ADR beyond the entry, else no target):
    T PDH / PWH    prior day's / prior week's high
    T daily near   nearest of prior-day high, prior-day close, prior-week high, today's 00:00 open above the entry
    T fib 1.272 / 1.618 / 2.0   extension of the opening range: range low + x * width
    T swing        nearest untaken 15-min swing high (3 bars each side) of the last 5 days
    T equal hi     nearest pair of untaken 15-min swing highs within 0.05 x ADR (liquidity pool)
  Stops (instead of 1 x ADR; used only if 0.1-2 x ADR from the entry, else 1 x ADR):
    S PDL / PWL    prior day's / week's low - 0.02 x ADR
    S fib 0.382 / 0.618   retracement into the range: range high - x * width - 0.02 x ADR
    S swing        nearest untaken 15-min swing low below the entry - 0.02 x ADR
    S equal lo     nearest untaken equal-lows pair below the entry - 0.02 x ADR
  (The opposite side of the range, supply/demand-zone targets, VWAP, MA trails: tested before, all worse.)
  Costs 1 point + $1.24 per MNQ round trip. Luck check: each day's level distance (in ADR, from the range edge)
  shuffled between days that have a level, 200 draws.
Usage: python orb_levels.py ../nq_1m.parquet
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
rng = np.random.default_rng(5)
SWN, BPD = 3, 96          # swing strength, 15-min bars per day


@njit
def sim_day(O, H, L, C, d, ex, adr, offT_l, offT_s, offS_l, offS_s):
    rh = -1e18; rl = 1e18; nbar = 0; nflat = 0
    for m in range(RS, RE):
        h = H[d, m]
        if h == h:
            nbar += 1
            if h > rh: rh = h
            if L[d, m] < rl: rl = L[d, m]
            if h == L[d, m]: nflat += 1
    if nbar < (RE - RS) * 0.8 or nflat > nbar * 0.5 or rh <= rl or not adr > 0:
        return NAN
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
        return NAN
    edge = rh if side == 1 else rl
    ot = offT_l if side == 1 else offT_s
    os_ = offS_l if side == 1 else offS_s
    stop = px - side * adr
    if os_ == os_:
        lv = edge - side * os_ * adr
        dist = side * (px - lv)
        if 0.1 * adr <= dist <= 2 * adr:
            stop = lv
    tgt = NAN
    if ot == ot:
        lv = edge + side * ot * adr
        if side * (lv - px) >= 0.1 * adr:
            tgt = lv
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
            return side * (xp - px)
        if tgt == tgt and ((side == 1 and h >= tgt) or (side == -1 and lo <= tgt)):
            o = O[d, m]; xp = tgt
            if m > ent and ((side == 1 and o > tgt) or (side == -1 and o < tgt)):
                xp = o
            return side * (xp - px)
    return side * (last - px)


@njit
def run(O, H, L, C, exm, adr, tl, ts, sl, ss):
    out = np.full(O.shape[0], NAN)
    for d in range(O.shape[0]):
        out[d] = sim_day(O, H, L, C, d, exm[d], adr[d], tl[d], ts[d], sl[d], ss[d])
    return out


@njit
def swing_levels(H15, L15, nd, adr, rh, rl):
    """Per day: nearest untaken 15-min swing high above rh / low below rl (targets), swing low below rh / high above
    rl (stops), and the same for equal-high / equal-low pools. Levels as of 08:30 London (bars < 34 of day d)."""
    out = np.full((nd, 8), NAN)
    for d in range(nd):
        E = d * BPD + 34
        S = max(0, (d - 5) * BPD)
        hs = []; ls = []
        for k in range(S + 2 * SWN, E):
            c = k - SWN
            v = H15[c]
            if v == v:
                ok = True
                for q in range(c - SWN, k + 1):
                    if H15[q] == H15[q] and H15[q] > v: ok = False; break
                if ok:
                    unt = True
                    for q in range(c + 1, E):
                        if H15[q] == H15[q] and H15[q] >= v: unt = False; break
                    if unt: hs.append(v)
            v = L15[c]
            if v == v:
                ok = True
                for q in range(c - SWN, k + 1):
                    if L15[q] == L15[q] and L15[q] < v: ok = False; break
                if ok:
                    unt = True
                    for q in range(c + 1, E):
                        if L15[q] == L15[q] and L15[q] <= v: unt = False; break
                    if unt: ls.append(v)
        a = adr[d]
        if not a > 0 or rh[d] != rh[d]:
            continue
        tol = 0.05 * a
        # targets: swing high above rh (long), swing low below rl (short)
        for v in hs:
            if v > rh[d] and (out[d, 0] != out[d, 0] or v < out[d, 0]): out[d, 0] = v
            if v > rl[d] and (out[d, 3] != out[d, 3] or v < out[d, 3]): out[d, 3] = v       # short stop above rl
        for v in ls:
            if v < rl[d] and (out[d, 1] != out[d, 1] or v > out[d, 1]): out[d, 1] = v
            if v < rh[d] and (out[d, 2] != out[d, 2] or v > out[d, 2]): out[d, 2] = v       # long stop below rh
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                if abs(hs[i] - hs[j]) <= tol:
                    v = max(hs[i], hs[j]); w = min(hs[i], hs[j])
                    if w > rh[d] and (out[d, 4] != out[d, 4] or v < out[d, 4]): out[d, 4] = v
                    if w > rl[d] and (out[d, 7] != out[d, 7] or v < out[d, 7]): out[d, 7] = v
        for i in range(len(ls)):
            for j in range(i + 1, len(ls)):
                if abs(ls[i] - ls[j]) <= tol:
                    v = min(ls[i], ls[j]); w = max(ls[i], ls[j])
                    if w < rl[d] and (out[d, 5] != out[d, 5] or v > out[d, 5]): out[d, 5] = v
                    if w < rh[d] and (out[d, 6] != out[d, 6] or v > out[d, 6]): out[d, 6] = v
    return out


def main():
    df = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "nq_1m.parquet"))
    days, O, H, L, C = s.day_matrix(df, "Europe/London")
    wk = days.weekday < 5
    days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    nd = len(days)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dh, dl = np.nanmax(H[:, :1260], axis=1), np.nanmin(L[:, :1260], axis=1)
        dc = np.array([C[d, :1260][~np.isnan(C[d, :1260])][-1] if (~np.isnan(C[d, :1260])).any() else NAN for d in range(nd)])
        d_open = np.array([O[d, :RS][~np.isnan(O[d, :RS])][0] if (~np.isnan(O[d, :RS])).any() else NAN for d in range(nd)])
        rh, rl = np.nanmax(H[:, RS:RE], axis=1), np.nanmin(L[:, RS:RE], axis=1)
        H15 = np.nanmax(H.reshape(nd, BPD, 15), axis=2).ravel()
        L15 = np.nanmin(L.reshape(nd, BPD, 15), axis=2).ravel()
    adr = pd.Series(dh - dl).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    pdh, pdl, pdc = np.r_[NAN, dh[:-1]], np.r_[NAN, dl[:-1]], np.r_[NAN, dc[:-1]]
    wkey = pd.Series(days.to_period("W-SUN"))
    wh = pd.Series(dh).groupby(wkey).max(); wl = pd.Series(dl).groupby(wkey).min()
    pwh = wkey.map(wh.shift(1)).to_numpy(float); pwl = wkey.map(wl.shift(1)).to_numpy(float)
    sw = swing_levels(H15, L15, nd, adr, rh, rl)
    w = rh - rl
    ny = pd.DatetimeIndex([pd.Timestamp(x.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55)
                           for x in days]).tz_convert("Europe/London")
    exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)

    def near(levels, above, ref):
        M = np.vstack(levels)
        if above:
            M = np.where(M > ref, M, np.inf); v = M.min(axis=0); return np.where(np.isinf(v), NAN, v)
        M = np.where(M < ref, M, -np.inf); v = M.max(axis=0); return np.where(np.isinf(v), NAN, v)

    buf = 0.02 * adr
    # offsets in ADR from the range edge: target long = (level - rh)/adr; short = (rl - level)/adr;
    # stop long = (rh - level)/adr; short = (level - rl)/adr
    T = {"PDH": (pdh, pdl), "PWH": (pwh, pwl),
         "daily near": (near([pdh, pdc, pwh, d_open], True, rh), near([pdl, pdc, pwl, d_open], False, rl)),
         "fib 1.272": (rl + 1.272 * w, rh - 1.272 * w), "fib 1.618": (rl + 1.618 * w, rh - 1.618 * w),
         "fib 2.0": (rl + 2.0 * w, rh - 2.0 * w), "swing": (sw[:, 0], sw[:, 1]), "equal hi": (sw[:, 4], sw[:, 5])}
    S = {"PDL": (pdl - buf, pdh + buf), "PWL": (pwl - buf, pwh + buf),
         "fib 0.382": (rh - 0.382 * w - buf, rl + 0.382 * w + buf), "fib 0.618": (rh - 0.618 * w - buf, rl + 0.618 * w + buf),
         "swing": (sw[:, 2] - buf, sw[:, 3] + buf), "equal lo": (sw[:, 6] - buf, sw[:, 7] + buf)}
    nanv = np.full(nd, NAN)

    def usd(pts):
        return pd.Series((pts - 1.0) * 2 - 1.24, index=days)

    base = usd(run(O, H, L, C, exm, adr, nanv, nanv, nanv, nanv))

    def summarise(v, lo, hi):
        v = v[(v.index >= lo) & (v.index < hi)].dropna()
        yrs = (min(pd.Timestamp(hi), v.index[-1]) - pd.Timestamp(lo)).days / 365.25
        eq = v.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
        yr = v.groupby(v.index.year).sum()
        return v, yrs, dd, f"{(yr > 0).sum()}/{len(yr)}"

    rows = []
    for kind, D in (("target", T), ("stop", S)):
        for name, (lvl_l, lvl_s) in D.items():
            if kind == "target":
                ol, os_ = (lvl_l - rh) / adr, (rl - lvl_s) / adr
                ol = np.where(ol > 0, ol, NAN); os_ = np.where(os_ > 0, os_, NAN)
                args = lambda a_, b_: (a_, b_, nanv, nanv)
            else:
                ol, os_ = (rh - lvl_l) / adr, (lvl_s - rl) / adr
                ol = np.where(ol > 0, ol, NAN); os_ = np.where(os_ > 0, os_, NAN)
                args = lambda a_, b_: (nanv, nanv, a_, b_)
            real = usd(run(O, H, L, C, exm, adr, *args(ol, os_)))
            draws = []
            hl, hs_ = ~np.isnan(ol), ~np.isnan(os_)
            for _ in range(200):
                a2, b2 = ol.copy(), os_.copy()
                a2[hl] = rng.permutation(ol[hl]); b2[hs_] = rng.permutation(os_[hs_])
                draws.append(usd(run(O, H, L, C, exm, adr, *args(a2, b2))))
            for lab, lo, hi in PERIODS:
                v, yrs, dd, yp = summarise(real, lo, hi)
                bv = base.reindex(v.index)
                diff = v - bv
                tot = v.sum()
                luck = np.mean([dr[(dr.index >= lo) & (dr.index < hi)].sum() >= tot for dr in draws])
                used = np.mean(np.where(pd.Series(hl | hs_, index=days).reindex(v.index), 1, 0))
                rows.append(dict(kind=kind, level=name, period=lab, per_yr=tot / yrs, dd=dd, yrs=yp,
                                 d_yr=diff.sum() / yrs, t_diff=diff.mean() / diff.std() * np.sqrt(len(diff)) if diff.std() > 0 else 0,
                                 luck=luck, has_level=used))
    for lab, lo, hi in PERIODS:
        v, yrs, dd, yp = summarise(base, lo, hi)
        rows.append(dict(kind="base", level="E", period=lab, per_yr=v.sum() / yrs, dd=dd, yrs=yp, d_yr=0, t_diff=0,
                         luck=NAN, has_level=NAN))
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(HERE, "orb_levels_results.csv"), index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    r["row"] = r.kind + " " + r.level
    print(f"NQ ORB E, {len(T) + len(S)} level variants, $ per 1 MNQ after costs. d_yr = vs E per year (same days); "
          "luck = share of 200 shuffled-distance draws with at least the same total.\n")
    order = list(dict.fromkeys(["base E"] + list(r.row)))
    out = pd.concat({c: r.pivot_table(index="row", columns="period", values=c, sort=False).reindex(order)
                     for c in ("per_yr", "dd", "d_yr", "t_diff", "luck", "has_level")}, axis=1)
    print(out.round(2).to_string())
    print("\nYears positive:\n" + r.pivot_table(index="row", columns="period", values="yrs", aggfunc="first").reindex(order).to_string())
    v = r[r.kind != "base"]
    w = v.groupby("row").d_yr.apply(lambda x: (x > 0).all())
    print(f"\nBeat E in all three periods: {', '.join(w[w].index) or 'none'}")
    w2 = v.groupby("row").apply(lambda g: (g.d_yr > 0).all() and (g.luck <= 0.2).mean() >= 2 / 3)
    print(f"... and beat shuffled distances (luck <= 0.2) in 2+ periods: {', '.join(w2[w2].index) or 'none'}")


if __name__ == "__main__":
    main()
