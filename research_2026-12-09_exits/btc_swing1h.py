"""1-hour swing-low / swing-high stops with bigger buffers on the BTC 4h legs (SFP, VOL, BB-B).

Rules written before running (9 Dec 2026):
  Entries fixed: the current exit's own trades (btc_exits.base_trades on the 4h bars). Everything is simulated on
  Binance BTCUSDT 1h bars (spot 2017-19, perp 2020-26): stops checked every hour; the legs' own trails still move
  only at 4h closes; time exit after the leg's bar cap (60 / 100 four-hour bars).
  Swing = 1h bar whose low (high) is the lowest (highest) of n bars each side, usable once confirmed (n bars later).
  Buffer = k x ATR14 of the 1h bars. Shown for longs, mirrored for shorts.
    first stop : first stop at the most recent confirmed 1h swing low below the entry - buffer, then the leg's own
                 trail. Used only if 0.25-3 x the leg's normal stop distance; otherwise the normal stop.
    trail      : the leg's normal first stop, then at every 1h close the stop ratchets to the last confirmed 1h swing
                 low - buffer (instead of the leg's own trail).
    first+trail: both.
  Settings: n = 2, 3, 5; k = 0.5, 1.0, 1.5, 2.0  ->  36 variants per leg.
  R = profit / initial risk, net of 0.06% fee a side and 0.01% funding per 8h (as btc_exits.py).
  Luck check (first-stop variants): the trades' stop distances shuffled between trades, 100 draws.
Usage: python fetch_binance_1h.py; python btc_swing1h.py
"""
import os

import numpy as np
import pandas as pd

import btc_exits as bx

HERE = os.path.dirname(os.path.abspath(__file__))
NAN = np.nan
NS, KS, MODES = (2, 3, 5), (0.5, 1.0, 1.5, 2.0), ("first stop", "trail", "first+trail")
rng = np.random.default_rng(21)
H1 = {"binance_spot_4h.csv": "binance_spot_1h.csv", "binance_perp_4h.csv": "binance_perp_1h.csv"}


def load_1h(f):
    h = pd.read_csv(os.path.join(HERE, f), index_col=0)
    h.index = pd.to_datetime(h.index, format="mixed")          # timestamps with and without milliseconds
    c = h.close; pc = c.shift()
    tr = pd.concat([h.high - h.low, (h.high - pc).abs(), (h.low - pc).abs()], axis=1).max(axis=1)
    h["atr1"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    for n in NS:
        w = 2 * n + 1
        h[f"sl{n}"] = h.low.where(h.low == h.low.rolling(w, center=True).min()).shift(n)     # value at confirmation bar
        h[f"sh{n}"] = h.high.where(h.high == h.high.rolling(w, center=True).max()).shift(n)
        h[f"lsl{n}"], h[f"lsh{n}"] = h[f"sl{n}"].ffill(), h[f"sh{n}"].ffill()
    return h


class Ctx:
    def __init__(self, b, h):
        self.b, self.h = b, h
        self.o, self.hi, self.lo, self.c, self.atr1 = (h[x].values for x in ("open", "high", "low", "close", "atr1"))
        blk = h.index.floor("4h")
        self.b_of = b.index.get_indexer(blk)                       # 4h bar index of each 1h bar (-1 if none)
        self.end4 = ((h.index + pd.Timedelta(hours=1)).floor("4h") != blk)   # last hour of a 4h block
        self.sw = {n: (h[f"sl{n}"].values, h[f"sh{n}"].values, h[f"lsl{n}"].values, h[f"lsh{n}"].values) for n in NS}


def swing_below(cx, p, d, n, e, look=500):
    """Most recent confirmed 1h swing low (long) below e, confirmed by the close of bar p-1."""
    sl, sh, _, _ = cx.sw[n]
    arr = sl if d > 0 else sh
    for k in range(p - 1, max(p - look, 0), -1):
        v = arr[k]
        if v == v and (d > 0 and v < e or d < 0 and v > e):
            return v
    return NAN


def sim(cx, leg, i, d, mode=None, n=3, k=1.0, sdist_override=None):
    b, a = cx.b, bx.arrays(cx.b)
    p = cx.h.index.searchsorted(b.index[i + 1])
    if p >= len(cx.o):
        return NAN, NAN
    o, hi, lo, c, atr1 = cx.o, cx.hi, cx.lo, cx.c, cx.atr1
    kl = {"SFP": 2.0, "VOL": 2.5, "BB-B": 1.5}[leg]
    cap = (100 if leg == "BB-B" else 60) * 4
    e = o[p]
    atr0 = (a["atr_sma"] if leg == "BB-B" else a["atr"])[i]
    base_dist = kl * atr0
    stop = e - d * base_dist
    if leg == "BB-B":
        m = a["mid"][i]
        stop = max(stop, m) if d > 0 else min(stop, m)
    sdist = NAN
    if mode in ("first stop", "first+trail"):
        if sdist_override is not None:
            sdist = sdist_override
        else:
            v = swing_below(cx, p, d, n, e)
            if v == v:
                lv = v - d * k * atr1[p - 1]
                dd = d * (e - lv)
                if 0.25 * base_dist <= dd <= 3 * base_dist:
                    sdist = dd
        if sdist == sdist:
            stop = e - d * sdist
    risk = d * (e - stop)
    if not risk > 0:
        return NAN, sdist
    use_swing_trail = mode in ("trail", "first+trail")
    _, _, lsl, lsh = cx.sw[n]
    cost, j, nb = 0.0, p, 0
    N = len(o)
    while True:
        nb += 1
        cost += bx.FUND_BAR / 4 * e / risk
        if d > 0 and o[j] <= stop or d < 0 and o[j] >= stop:
            x = o[j]; break
        if nb > cap or j == N - 1:
            x = o[j]; break
        if d > 0 and lo[j] <= stop or d < 0 and hi[j] >= stop:
            x = stop; break
        new = NAN
        if use_swing_trail:
            lvl = lsl[j] if d > 0 else lsh[j]
            if lvl == lvl:
                new = lvl - d * k * atr1[j]
        elif cx.end4[j]:
            bi = cx.b_of[j]
            if bi >= 0:
                new = a["mid"][bi] if leg == "BB-B" else a["close"][bi] - d * kl * a["atr"][bi]
        if new == new:
            stop = max(stop, new) if d > 0 else min(stop, new)
        j += 1
    R = d * (x - e) / risk - cost - bx.FEE * (e + x) / risk
    return R, sdist


def stats(R):
    R = R[~np.isnan(R)]
    eq = np.cumsum(R); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    return R.mean(), R.sum(), dd


def main():
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 400)
    rows = []
    for label, f, lo, hi_ in bx.PERIODS:
        b = bx.prep(os.path.join(bx.GAPS, f))
        h = load_1h(H1[f])
        cx = Ctx(b, h)
        for leg in ("SFP", "VOL", "BB-B"):
            base = [r for r in bx.base_trades(b, leg) if lo <= str(r["t"]) < hi_]
            bR = np.array([sim(cx, leg, r["i"], r["d"])[0] for r in base])
            m, tot, dd = stats(bR)
            r4 = np.mean([r["R"] for r in base])
            rows.append(dict(period=label, leg=leg, variant="base (leg's own exit)", n=len(base), R=m, totR=tot, ddR=dd,
                             dR=0.0, t=0.0, used=NAN, luck=NAN, R_4h_sim=r4))
            for mode in MODES:
                for n in NS:
                    for k in KS:
                        out = [sim(cx, leg, r["i"], r["d"], mode, n, k) for r in base]
                        R = np.array([x[0] for x in out]); sd = np.array([x[1] for x in out])
                        diff = R - bR
                        ok = ~np.isnan(diff)
                        m, tot, dd = stats(R)
                        luck = NAN
                        if mode == "first stop":
                            has = ~np.isnan(sd); draws = []
                            for _ in range(100):
                                sh = sd.copy(); sh[has] = rng.permutation(sd[has])
                                draws.append(np.nansum([sim(cx, leg, r["i"], r["d"], mode, n, k,
                                                            sdist_override=(sh[q] if has[q] else NAN))[0]
                                                        for q, r in enumerate(base)]))
                            luck = float(np.mean(np.array(draws) >= tot))
                        rows.append(dict(period=label, leg=leg, variant=f"{mode} n{n} buf {k} ATR", n=len(base), R=m,
                                         totR=tot, ddR=dd, dR=np.nanmean(diff),
                                         t=np.nanmean(diff) / np.nanstd(diff[ok], ddof=1) * np.sqrt(ok.sum()) if np.nanstd(diff[ok]) > 0 else 0.0,
                                         used=(~np.isnan(sd)).mean() if mode != "trail" else 1.0, luck=luck, R_4h_sim=NAN))
    df = pd.DataFrame(rows)
    df["mar"] = df.totR / df.ddR
    df.to_csv(os.path.join(HERE, "btc_swing1h_results.csv"), index=False)
    print("BTC 4h legs with 1h swing stops, 36 variants per leg. R/trade net of costs; dR = vs the leg's own exit on the same "
          "trades (1h simulation); used = share of trades where the swing stop applied; luck = share of 100 shuffled-"
          "distance draws with total R as high.\n")
    chk = df[df.variant.str.startswith("base")][["period", "leg", "n", "R", "R_4h_sim"]]
    print("Check: base on 1h bars vs the 4h simulation (R/trade):\n" + chk.round(3).to_string(index=False) + "\n")
    for leg in ("SFP", "VOL", "BB-B"):
        g = df[df.leg == leg]
        out = pd.concat({c: g.pivot_table(index="variant", columns="period", values=c, sort=False)
                         for c in ("R", "dR", "t", "mar", "used", "luck")}, axis=1)
        print(f"=== {leg}\n{out.round(2).to_string()}\n")
    v = df[~df.variant.str.startswith("base")]
    w = v.groupby(["leg", "variant"], sort=False).dR.apply(lambda s: (s > 0).all())
    print(f"Beat the leg's own exit in all three periods: {int(w.sum())} of {len(w)} (about {len(w) // 8} by luck)")
    print(w[w].to_string() if w.any() else "  none")
    b = df[df.variant.str.startswith("base")].set_index(["leg", "period"]).mar
    w2 = v.groupby(["leg", "variant"], sort=False).apply(
        lambda g: (g.set_index("period").mar.values > b.loc[g.name[0]].reindex(g.period).values).all())
    print(f"\nBetter total R / worst drawdown in all three periods: {int(w2.sum())}")
    print(w2[w2].to_string() if w2.any() else "  none")


if __name__ == "__main__":
    main()
