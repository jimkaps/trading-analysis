"""Take-profits and stops at chart levels on the IBS app rule (QQQ daily, 2001-14 / 2015-26).

Rules written before running (9 Dec 2026):
  Entry and base exit as ibs_exits.py (app rule at the close; sell next close unless it fires again).
  Targets (limit sell while held; fills at the open if it opens above, else at the level if the day's high reaches
  it; only a level at least 0.1 x ATR above the entry counts, else the base exit):
    T sig-day high    the signal day's high (the prior-day high on the day after entry)
    T PDH             the high of the day before the signal day
    T PWH             prior week's high
    T 5-day high      highest high of the last 5 days (top of the down leg)
    T fib 0.382 / 0.5 / 0.618   retracement of the down leg: low + x * (5-day high - signal-day low)
    T swing           nearest untaken swing high (2 days each side) of the last 20 days
    T equal hi        nearest pair of untaken swing highs within 0.25 x ATR
  Stops (signal-day low, 3/5-day lows and ATR stops were tested on 9 Dec, all worse):
    S PWL             prior week's low - 0.1 x ATR (used if 0.1-4 x ATR below the entry)
    S fib 1.272 / 1.618   extension of the down leg below: high - x * (high - low) - 0.1 x ATR
    S equal lo        nearest pair of untaken swing lows within 0.25 x ATR, - 0.1 x ATR
  Costs and scoring as ibs_exits.py (CFD costs; score = £/yr per £1,000 of worst drawdown at £2,000 a trade).
  Luck check: level distances (in ATR) shuffled between trades, 200 draws.
Usage: python ibs_levels.py
"""
import os

import numpy as np
import pandas as pd

import ibs_exits as ie

HERE = os.path.dirname(os.path.abspath(__file__))
NAN = np.nan
rng = np.random.default_rng(3)
PERIODS = (("2001-14", "2001-01-01", "2015-01-01"), ("2015-26", "2015-01-01", "2026-12-01"))


def levels(d):
    h, l, c, atr = d.high.values, d.low.values, d.close.values, d.atr.values
    n = len(d)
    wk = d.index.to_period("W-SUN")
    w = d.groupby(wk).agg(h=("high", "max"), l=("low", "min")).shift(1)
    pwh, pwl = w.h.reindex(wk).values, w.l.reindex(wk).values
    h5 = d.high.rolling(5).max().values
    sh = (d.high == d.high.rolling(5, center=True).max()).values
    sl = (d.low == d.low.rolling(5, center=True).min()).values
    T = {k: np.full(n, NAN) for k in ("sig-day high", "PDH", "PWH", "5-day high", "fib 0.382", "fib 0.5", "fib 0.618",
                                       "swing", "equal hi")}
    S = {k: np.full(n, NAN) for k in ("PWL", "fib 1.272", "fib 1.618", "equal lo")}
    for i in range(25, n):
        e, a = c[i], atr[i]
        T["sig-day high"][i], T["PDH"][i], T["PWH"][i], T["5-day high"][i] = h[i], h[i - 1], pwh[i], h5[i]
        rngl = h5[i] - l[i]
        for x in (0.382, 0.5, 0.618):
            T[f"fib {x}"][i] = l[i] + x * rngl
        for x in (1.272, 1.618):
            S[f"fib {x}"][i] = h5[i] - x * rngl - 0.1 * a
        S["PWL"][i] = pwl[i] - 0.1 * a
        # swings confirmed by day i (centre <= i - 2), last 20 days, untaken up to day i
        hs = [h[k] for k in range(i - 20, i - 1) if sh[k] and h[k + 1:i + 1].max() < h[k]]
        ls = [l[k] for k in range(i - 20, i - 1) if sl[k] and l[k + 1:i + 1].min() > l[k]]
        ab = [x for x in hs if x > e]
        T["swing"][i] = min(ab) if ab else NAN
        hs_s = sorted(hs); pools = [y for x, y in zip(hs_s, hs_s[1:]) if y - x <= 0.25 * a and x > e]
        T["equal hi"][i] = min(pools) if pools else NAN
        ls_s = sorted(ls); pools = [x for x, y in zip(ls_s, ls_s[1:]) if y - x <= 0.25 * a and y < e]
        S["equal lo"][i] = max(pools) - 0.1 * a if pools else NAN
    tv = {k: np.where((v - c) >= 0.1 * atr, (v - c) / atr, NAN) for k, v in T.items()}
    sv = {k: np.where(((c - v) >= 0.1 * atr) & ((c - v) <= 4 * atr), (c - v) / atr, NAN) for k, v in S.items()}
    return tv, sv


def run(d, tdist=None, sdist=None):
    o, h, l, c = (d[x].values for x in ("open", "high", "low", "close"))
    atr, sig, sig_any = d.atr.values, d.sig.values, d.sig_any.values
    idx, out, i, n = d.index, [], 0, len(d)
    while i < n - 1:
        if not sig[i]:
            i += 1; continue
        e = c[i]
        tgt = e + tdist[i] * atr[i] if tdist is not None and tdist[i] == tdist[i] else None
        stop = e - sdist[i] * atr[i] if sdist is not None and sdist[i] == sdist[i] else None
        j = i + 1
        while True:
            if stop is not None and o[j] <= stop: x = o[j]; break
            if stop is not None and l[j] <= stop: x = stop; break
            if tgt is not None and o[j] >= tgt: x = o[j]; break
            if tgt is not None and h[j] >= tgt: x = tgt; break
            if not sig_any[j] or j == n - 1: x = c[j]; break
            j += 1
        net = x / e - 1 - ie.RT - ie.FIN * (idx[j] - idx[i]).days
        net -= ie.FX * abs(net)
        out.append(dict(t=idx[j], ret=net, i=i))
        i = j
    return pd.DataFrame(out)


def main():
    d = ie.load()
    tv, sv = levels(d)
    base = run(d)
    rows = []
    for lab, lo, hi in PERIODS:
        rows.append(dict(kind="base", level="next close", period=lab, **ie.summ(base, lo, hi), luck=NAN, used=NAN))
    for kind, D in (("target", tv), ("stop", sv)):
        for name, dist in D.items():
            kw = (lambda x: dict(tdist=x)) if kind == "target" else (lambda x: dict(sdist=x))
            real = run(d, **kw(dist))
            has = ~np.isnan(dist)
            draws = []
            for _ in range(200):
                dd = dist.copy(); dd[has] = rng.permutation(dist[has]); draws.append(run(d, **kw(dd)))
            for lab, lo, hi in PERIODS:
                s = ie.summ(real, lo, hi)
                tot = real[(real.t >= lo) & (real.t < hi)].ret.sum()
                luck = np.mean([x[(x.t >= lo) & (x.t < hi)].ret.sum() >= tot for x in draws])
                ents = real[(real.t >= lo) & (real.t < hi)].i.values
                rows.append(dict(kind=kind, level=name, period=lab, **s, luck=luck, used=has[ents].mean()))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "ibs_levels_results.csv"), index=False)
    df["row"] = df.kind + " " + df.level
    pd.set_option("display.width", 250)
    order = list(dict.fromkeys(df.row))
    print(f"IBS app rule, QQQ daily, {len(tv) + len(sv)} level variants. £2,000 a trade, CFD costs, 16:00 fills. "
          "score = £/yr per £1,000 of worst drawdown; luck = share of 200 shuffled-distance draws as good; "
          "used = share of trades with a usable level.\n")
    out = pd.concat({c: df.pivot_table(index="row", columns="period", values=c, sort=False).reindex(order)
                     for c in ("n", "per", "t", "py", "dd", "score", "luck", "used")}, axis=1)
    print(out.round(2).to_string())
    b = df[df.kind == "base"].set_index("period").score
    v = df[df.kind != "base"]
    w = v.groupby("row").apply(lambda g: (g.set_index("period").score > b).all())
    print(f"\nBetter score than next close in both periods: {', '.join(w[w].index) or 'none'}")
    w2 = v.groupby("row").apply(lambda g: (g.set_index("period").py > df[df.kind == 'base'].set_index('period').py).all())
    print(f"More £/yr than next close in both periods: {', '.join(w2[w2].index) or 'none'}")


if __name__ == "__main__":
    main()
