"""Take-profits and stops at chart levels (daily / weekly levels, Fibonacci, swing points, liquidity pools) on the
three BTC 4h trend legs: SFP, VOL (live rules) and BB-B.

Rules written before running (9 Dec 2026):
  Entries fixed: the current exit's own trades (btc_exits.base_trades); every variant is applied to the same trades.
  Levels are taken from data before the entry (signal bar close); UTC days and ISO weeks. Shown for longs,
  mirrored for shorts.
  Targets (full exit when touched; a gap beyond fills at the open; stop first when both are in one bar). Only a
  level at least 0.5 x ATR beyond the entry counts; otherwise the trade keeps the current exit with no target.
    T PDH        prior UTC day's high
    T PWH        prior week's high
    T daily near nearest of prior-day high / close, prior-week high, today's open above the entry
    T fib 1.272 / 1.618   extension of the last confirmed swing (3 bars each side): low + x * (high - low)
    T swing      nearest untaken swing high (3 bars each side, last 30 days) above the entry
    T equal hi   nearest pair of untaken swing highs within 0.25 x ATR of each other (a liquidity pool)
  Stops (first stop; then the leg's normal trail). Only used if 0.5-4 x ATR from the entry, else the normal stop.
    S PDL        prior day's low - 0.1 x ATR
    S PWL        prior week's low - 0.1 x ATR
    S fib 0.618 / 0.786   retracement of the last swing: high - x * (high - low) - 0.1 x ATR
    S swing      nearest untaken swing low below the entry - 0.1 x ATR (30 days)
    S equal lo   nearest pair of untaken swing lows within 0.25 x ATR - 0.1 x ATR
  (Swing lows as stops one at a time were tested on 9 Dec: btc_exits.py, worse.)
  R per trade = profit / initial risk actually used, net of 0.06% fee a side and funding (as btc_exits.py).
  Luck check: the same rule with each trade's level distance (in ATR) swapped at random between trades that have
  a level (200 draws). A level that matters should beat its own shuffled distances.
Usage: python btc_levels.py
"""
import os

import numpy as np
import pandas as pd

import btc_exits as bx

HERE = os.path.dirname(os.path.abspath(__file__))
NAN = np.nan
rng = np.random.default_rng(11)
SWN, LOOK = 3, 180


def add_levels(b):
    day = b.index.floor("D")
    d = b.groupby(day).agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), o=("open", "first"))
    wk = b.index.to_period("W-SUN")
    w = b.groupby(wk).agg(h=("high", "max"), l=("low", "min"))
    prev_d = d.shift(1)
    b["pdh"], b["pdl"], b["pdc"] = (prev_d[x].reindex(day).values for x in ("h", "l", "c"))
    b["dopen"] = d.o.reindex(day).values
    prev_w = w.shift(1)
    b["pwh"], b["pwl"] = prev_w.h.reindex(wk).values, prev_w.l.reindex(wk).values
    n = SWN; win = 2 * n + 1
    b["is_sh"] = (b.high == b.high.rolling(win, center=True).max()).shift(n).fillna(False).astype(bool)  # confirmed at this bar
    b["is_sl"] = (b.low == b.low.rolling(win, center=True).min()).shift(n).fillna(False).astype(bool)
    return b


def levels_for(b, a, i, d):
    """Target and stop levels known at the close of signal bar i, for direction d. Returns dicts name -> price."""
    h, l, c, atr = a["high"], a["low"], a["close"], a["atr"]
    e = c[i]
    sw_h, sw_l = a[f"swh{SWN}"][i], a[f"swl{SWN}"][i]
    # untaken swing points in the last LOOK bars (centre = confirmation bar - n)
    lo0 = max(i - LOOK, SWN)
    conf = np.arange(lo0, i + 1)
    hi_c = conf[a["is_sh"][lo0:i + 1]] - SWN
    lo_c = conf[a["is_sl"][lo0:i + 1]] - SWN
    unt_h = [h[k] for k in hi_c if h[k + 1:i + 1].max() < h[k]] if len(hi_c) else []
    unt_l = [l[k] for k in lo_c if l[k + 1:i + 1].min() > l[k]] if len(lo_c) else []

    def pools(v, tol):
        v = sorted(v); out = []
        for x, y in zip(v, v[1:]):
            if y - x <= tol:
                out.append((x, y))
        return out

    T, S = {}, {}
    if d > 0:
        T["PDH"], T["PWH"] = a["pdh"][i], a["pwh"][i]
        cand = [x for x in (a["pdh"][i], a["pdc"][i], a["pwh"][i], a["dopen"][i]) if x == x and x > e]
        T["daily near"] = min(cand) if cand else NAN
        ab = [x for x in unt_h if x > e]; T["swing"] = min(ab) if ab else NAN
        pl = [max(p) for p in pools(unt_h, 0.25 * atr[i]) if max(p) > e]; T["equal hi"] = min(pl) if pl else NAN
        if sw_h == sw_h and sw_l == sw_l and sw_h > sw_l:
            for x in (1.272, 1.618):
                T[f"fib {x}"] = sw_l + x * (sw_h - sw_l)
            for x in (0.618, 0.786):
                S[f"fib {x}"] = sw_h - x * (sw_h - sw_l) - 0.1 * atr[i]
        S["PDL"], S["PWL"] = a["pdl"][i] - 0.1 * atr[i], a["pwl"][i] - 0.1 * atr[i]
        be = [x for x in unt_l if x < e]; S["swing"] = max(be) - 0.1 * atr[i] if be else NAN
        pl = [min(p) for p in pools(unt_l, 0.25 * atr[i]) if min(p) < e]; S["equal lo"] = max(pl) - 0.1 * atr[i] if pl else NAN
    else:
        T["PDH"], T["PWH"] = a["pdl"][i], a["pwl"][i]          # names kept for the table: the mirrored level
        cand = [x for x in (a["pdl"][i], a["pdc"][i], a["pwl"][i], a["dopen"][i]) if x == x and x < e]
        T["daily near"] = max(cand) if cand else NAN
        ab = [x for x in unt_l if x < e]; T["swing"] = max(ab) if ab else NAN
        pl = [min(p) for p in pools(unt_l, 0.25 * atr[i]) if min(p) < e]; T["equal hi"] = max(pl) if pl else NAN
        if sw_h == sw_h and sw_l == sw_l and sw_h > sw_l:
            for x in (1.272, 1.618):
                T[f"fib {x}"] = sw_h - x * (sw_h - sw_l)
            for x in (0.618, 0.786):
                S[f"fib {x}"] = sw_l + x * (sw_h - sw_l) + 0.1 * atr[i]
        S["PDL"], S["PWL"] = a["pdh"][i] + 0.1 * atr[i], a["pwh"][i] + 0.1 * atr[i]
        be = [x for x in unt_h if x > e]; S["swing"] = min(be) + 0.1 * atr[i] if be else NAN
        pl = [max(p) for p in pools(unt_h, 0.25 * atr[i]) if max(p) > e]; S["equal lo"] = min(pl) + 0.1 * atr[i] if pl else NAN
    # validity: distance in ATR from the signal close, on the right side
    Tv = {k: (d * (v - e) / atr[i] if v == v and d * (v - e) >= 0.5 * atr[i] else NAN) for k, v in T.items()}
    Sv = {k: (d * (e - v) / atr[i] if v == v and 0.5 * atr[i] <= d * (e - v) <= 4 * atr[i] else NAN) for k, v in S.items()}
    return Tv, Sv                                          # distances in ATR units (NaN = not usable)


def sim(b, leg, i, d, tdist=NAN, sdist=NAN):
    """The leg's own exit, plus a target tdist x ATR beyond the signal close and/or a first stop sdist x ATR behind it."""
    a = bx.arrays(b)
    o, h, l, c, atr, mid = a["open"], a["high"], a["low"], a["close"], a["atr"], a["mid"]
    n = len(o)
    k = {"SFP": 2.0, "VOL": 2.5, "BB-B": 1.5}[leg]
    cap = 100 if leg == "BB-B" else 60
    e = o[i + 1]
    atr0 = (a["atr_sma"] if leg == "BB-B" else atr)[i]
    stop = e - d * k * atr0
    if leg == "BB-B":
        stop = max(stop, mid[i]) if d > 0 else min(stop, mid[i])
    if sdist == sdist:
        s2 = c[i] - d * sdist * atr[i]
        if d * (e - s2) > 0:
            stop = s2
    tgt = c[i] + d * tdist * atr[i] if tdist == tdist else NAN
    if tgt == tgt and d * (tgt - e) <= 0:
        tgt = NAN
    risk = d * (e - stop)
    if not risk > 0:
        risk = 0.5 * atr[i]; stop = e - d * risk
    cost, bars, j = 0.0, 0, i + 1
    while True:
        bars += 1
        cost += bx.FUND_BAR * e / risk
        if d > 0 and o[j] <= stop or d < 0 and o[j] >= stop:
            x = o[j]; break
        if bars > cap or j == n - 1:
            x = o[j]; break
        if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
            x = stop; break
        if tgt == tgt and (d > 0 and h[j] >= tgt or d < 0 and l[j] <= tgt):
            x = max(tgt, o[j]) if d > 0 else min(tgt, o[j]); break
        new = mid[j] if leg == "BB-B" else c[j] - d * k * atr[j]
        stop = max(stop, new) if d > 0 else min(stop, new)
        j += 1
    R = d * (x - e) / risk - cost - bx.FEE * (e + x) / risk
    return R, b.index[j]


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    rows = []
    for label, f, lo, hi in bx.PERIODS:
        b = add_levels(bx.prep(os.path.join(bx.GAPS, f)))
        a = bx.arrays(b)
        for leg in ("SFP", "VOL", "BB-B"):
            base = [r for r in bx.base_trades(b, leg) if lo <= str(r["t"]) < hi]
            lv = [levels_for(b, a, r["i"], r["d"]) for r in base]
            bR = np.array([sim(b, leg, r["i"], r["d"])[0] for r in base])
            rows.append(dict(period=label, leg=leg, kind="base", level="current exit", n=len(base), used=0,
                             R=bR.mean(), totR=bR.sum(), dR=0.0, t_diff=0.0, luck=NAN))
            for kind, pos in (("target", 0), ("stop", 1)):
                names = list(dict.fromkeys(k for x in lv for k in x[pos]))     # union over trades, in order
                for name in names:
                    dist = np.array([x[pos].get(name, NAN) for x in lv])
                    has = ~np.isnan(dist)

                    def run(dd):
                        return np.array([sim(b, leg, r["i"], r["d"], *((dd[q], NAN) if kind == "target" else (NAN, dd[q])))[0]
                                         for q, r in enumerate(base)])
                    R = run(dist)
                    diff = R - bR
                    draws = []
                    for _ in range(200):
                        sh = dist.copy(); sh[has] = rng.permutation(dist[has]); draws.append(run(sh).sum())
                    draws = np.array(draws)
                    rows.append(dict(period=label, leg=leg, kind=kind, level=name, n=len(base), used=has.mean(),
                                     R=R.mean(), totR=R.sum(), dR=diff.mean(),
                                     t_diff=diff.mean() / diff.std(ddof=1) * np.sqrt(len(diff)) if diff.std() > 0 else 0.0,
                                     luck=(draws >= R.sum()).mean()))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "btc_levels_results.csv"), index=False)
    nv = df[df.kind != "base"].groupby(["kind", "level"]).ngroups
    print(f"BTC 4h legs, {nv} level variants x 3 legs x 3 periods. R/trade net; dR = vs current exit (same trades); "
          "used = share of trades with a usable level;\nluck = share of 200 shuffled-distance draws with total R at least as high "
          "(low = the level itself matters).  For shorts, PDH/PWH/equal hi mean the mirrored low levels.\n")
    for leg in ("SFP", "VOL", "BB-B"):
        g = df[df.leg == leg].copy(); g["row"] = g.kind + " " + g.level
        out = pd.concat({c: g.pivot_table(index="row", columns="period", values=c, sort=False)
                         for c in ("R", "dR", "t_diff", "used", "luck")}, axis=1)
        print(f"=== {leg}"); print(out.round(2).to_string()); print()
    v = df[df.kind != "base"]
    win = v.groupby(["leg", "kind", "level"]).apply(lambda g: (g.dR > 0).all() and (g.luck <= 0.2).mean() >= 2 / 3)
    print("Beat the current exit in all three periods AND beat shuffled distances (luck <= 0.2) in 2+ periods:")
    print(win[win].to_string() if win.any() else "  none")
    w2 = v.groupby(["leg", "kind", "level"]).dR.apply(lambda s: (s > 0).all())
    print(f"\nBeat the current exit in all three periods (any luck): {int(w2.sum())} of {len(w2)}")
    print(w2[w2].to_string() if w2.any() else "  none")


if __name__ == "__main__":
    main()
