"""Exit methods not tested before, on NQ ORB preset E (Nasdaq-100 1-min, Dukascopy, 2014-19 / 2020-23 / 2024-26).

Rules written before running (9 Dec 2026):
  Entry (E, unchanged): range 07:30-08:30 London; buy stop at the range high, sell stop at the low, first fill only.
  Base exit (E): stop 1 x 14-day average daily range (ADR), no take-profit, flat at 15:55 New York.
  Fills minute by minute; the entry minute's low/high counts for the stop (as in the earlier ORB tests); stop before
  target in the same minute; trail and break-even moves act from the next minute. Costs: 1 point + $1.24 a round
  trip per MNQ ($2 a point). Partial exits assume 2 MNQ (half each); P&L is per MNQ.
  Methods (bars for swing / PSAR are 5- or 15-min bars from midnight London):
    swing trail T n      : stop ratchets to the last confirmed swing low (n bars each side) - 0.02 x ADR
    swing init T n       : initial stop at the last confirmed swing low before entry - 0.02 x ADR (0.25-1.5 x ADR)
    psar T a/m           : stop ratchets to Parabolic SAR on T-min bars, started at the initial stop
    regime wide-hi f     : regime = ADR14 vs its median over the past 250 days. High: stop x f, low: / f (f 1.25, 1.5)
    regime tight-hi f    : the reverse
    regime TP-hi / -lo   : 0.5 x ADR take-profit in high- (or low-) vol regimes only
    regime psar-hi / -lo : PSAR 5-min 0.02/0.2 in high- (or low-) vol regimes only
    partial 50% at y     : half off at +y x ADR (0.25, 0.5, 1.0); rest on the base exit
    BE at y              : stop to entry + 0.5 pt once +y x ADR (0.25, 0.5, 1.0) was reached
    partial+BE y         : both (0.25, 0.5)
  (Fixed-point, % and ADR TPs, partials at +1/1.5/2%, BE after +1%, MA/VWAP trails were tested before.)
Usage: python orb_exits.py ../nq_1m.parquet
"""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import orb_sweep as s  # noqa: E402

RS, RE = 450, 510
PERIODS = [("2014-19", "2014-01-01", "2020-01-01"), ("2020-23", "2020-01-01", "2024-01-01"),
           ("2024-26", "2024-01-01", "2026-12-31")]
NAN = np.nan


@njit
def one_day(O, H, L, C, d, ex, adr, hi, trail, T, sn, pa, pm, init, kh, kl, tp, tp_reg, tr_reg, pf, pr, be):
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
    # bars of T minutes for the whole day (for swing / PSAR)
    nb = 1440 // T
    bh = np.full(nb, NAN); bl = np.full(nb, NAN)
    for m in range(0, ex):
        h = H[d, m]
        if h != h:
            continue
        k = m // T
        if bh[k] != bh[k] or h > bh[k]: bh[k] = h
        if bl[k] != bl[k] or L[d, m] < bl[k]: bl[k] = L[d, m]
    kf = kh if hi else kl
    dist = kf * adr
    if init == 1:                                         # last confirmed swing before the entry bar
        eb = ent // T
        lvl = NAN
        for c in range(eb - 1, 2 * sn - 1, -1):           # bar c closed before entry; swing centre c - sn
            ctr = c - sn
            ok = True; v = bl[ctr] if side == 1 else bh[ctr]
            if v != v:
                continue
            for q in range(ctr - sn, c + 1):
                w = bl[q] if side == 1 else bh[q]
                if w != w:
                    continue
                if (side == 1 and w < v) or (side == -1 and w > v):
                    ok = False; break
            if ok:
                lvl = v; break
        if lvl == lvl:
            sd = side * (px - lvl) + 0.02 * adr
            dist = min(max(sd, 0.25 * adr), 1.5 * adr)
    stop = px - side * dist
    use_tp = tp == tp and (tp_reg == 0 or (tp_reg == 1 and hi) or (tp_reg == 2 and not hi))
    tgt = px + side * tp * adr if use_tp else NAN
    use_trail = trail > 0 and (tr_reg == 0 or (tr_reg == 1 and hi) or (tr_reg == 2 and not hi))
    ptgt = px + side * pr * adr if pf > 0 else NAN
    bet = px + side * be * adr if be > 0 else NAN
    left = 1.0; pnl = 0.0; be_on = False
    sar = stop; ep = px; af = pa
    last = px
    for m in range(ent, ex):
        h = H[d, m]
        if h != h:
            continue
        lo = L[d, m]; last = C[d, m]
        if (side == 1 and lo <= stop) or (side == -1 and h >= stop):
            o = O[d, m]
            xp = stop
            if m > ent and ((side == 1 and o < stop) or (side == -1 and o > stop)):
                xp = o
            return pnl + left * side * (xp - px)
        if use_tp and ((side == 1 and h >= tgt) or (side == -1 and lo <= tgt)):
            return pnl + left * side * (tgt - px)
        if pf > 0 and left == 1.0 and ((side == 1 and h >= ptgt) or (side == -1 and lo <= ptgt)):
            pnl += pf * side * (ptgt - px); left -= pf
        if be > 0 and not be_on and ((side == 1 and h >= bet) or (side == -1 and lo <= bet)):
            be_on = True
            stop = max(stop, px + 0.5) if side == 1 else min(stop, px - 0.5)
        if use_trail and (m + 1) % T == 0 and m // T >= ent // T:   # a T-bar closed with the trade open
            k = m // T
            new = NAN
            if trail == 1 and k - 2 * sn >= 0:
                ctr = k - sn; v = bl[ctr] if side == 1 else bh[ctr]; ok = v == v
                for q in range(k - 2 * sn, k + 1):
                    w = bl[q] if side == 1 else bh[q]
                    if w == w and ((side == 1 and w < v) or (side == -1 and w > v)):
                        ok = False
                if ok:
                    new = v - side * 0.02 * adr
            elif trail == 2 and bh[k] == bh[k]:
                if side == 1:
                    if bh[k] > ep: ep = bh[k]; af = min(af + pa, pm)
                    sar = sar + af * (ep - sar)
                    lim = bl[k]
                    if k > 0 and bl[k - 1] == bl[k - 1]: lim = min(lim, bl[k - 1])
                    sar = min(sar, lim)
                else:
                    if bl[k] < ep: ep = bl[k]; af = min(af + pa, pm)
                    sar = sar + af * (ep - sar)
                    lim = bh[k]
                    if k > 0 and bh[k - 1] == bh[k - 1]: lim = max(lim, bh[k - 1])
                    sar = max(sar, lim)
                new = sar
            if new == new:
                stop = max(stop, new) if side == 1 else min(stop, new)
    return pnl + left * side * (last - px)


@njit
def run(O, H, L, C, exm, adr, hiv, trail, T, sn, pa, pm, init, kh, kl, tp, tp_reg, tr_reg, pf, pr, be):
    out = np.full(O.shape[0], NAN)
    for d in range(O.shape[0]):
        out[d] = one_day(O, H, L, C, d, exm[d], adr[d], hiv[d], trail, T, sn, pa, pm, init, kh, kl,
                         tp, tp_reg, tr_reg, pf, pr, be)
    return out


BASE = dict(trail=0, T=5, sn=2, pa=0.02, pm=0.2, init=0, kh=1.0, kl=1.0, tp=NAN, tp_reg=0, tr_reg=0, pf=0.0, pr=0.0, be=0.0)


def methods():
    ms = [("base (E)", {})]
    for T in (5, 15):
        for n in (2, 3, 5):
            ms.append((f"swing trail {T}m n{n}", dict(trail=1, T=T, sn=n)))
            ms.append((f"swing init {T}m n{n}", dict(init=1, T=T, sn=n)))
        for a, mx in ((0.01, 0.1), (0.02, 0.2), (0.03, 0.3)):
            ms.append((f"psar {T}m {a}/{mx}", dict(trail=2, T=T, pa=a, pm=mx)))
    for f in (1.25, 1.5):
        ms.append((f"regime wide-hi {f}", dict(kh=f, kl=1 / f)))
        ms.append((f"regime tight-hi {f}", dict(kh=1 / f, kl=f)))
    for r, w in ((1, "hi"), (2, "lo")):
        ms.append((f"regime TP 0.5 ADR {w}", dict(tp=0.5, tp_reg=r)))
        ms.append((f"regime psar {w}", dict(trail=2, T=5, tr_reg=r)))
    for y in (0.25, 0.5, 1.0):
        ms.append((f"partial 50% at {y} ADR", dict(pf=0.5, pr=y)))
        ms.append((f"BE at {y} ADR", dict(be=y)))
    for y in (0.25, 0.5):
        ms.append((f"partial+BE {y} ADR", dict(pf=0.5, pr=y, be=y)))
    return ms


def main():
    df = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "nq_1m.parquet"))
    days, O, H, L, C = s.day_matrix(df, "Europe/London")
    wk = days.weekday < 5
    days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    rng = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
    adr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    med = pd.Series(adr).rolling(250, min_periods=120).median().shift(1).to_numpy()
    hiv = np.where(np.isnan(med), False, adr > med)
    ny = pd.DatetimeIndex([pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55)
                           for d in days]).tz_convert("Europe/London")
    exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    rows, base_pnl = [], None
    for name, kw in methods():
        p = dict(BASE, **kw)
        pts = run(O, H, L, C, exm, adr, hiv, p["trail"], p["T"], p["sn"], p["pa"], p["pm"], p["init"], p["kh"], p["kl"],
                  p["tp"], p["tp_reg"], p["tr_reg"], p["pf"], p["pr"], p["be"])
        usd = pd.Series((pts - 1.0) * 2 - 1.24, index=days)
        if base_pnl is None:
            base_pnl = usd
        for lab, lo, hi in PERIODS:
            v = usd[(usd.index >= lo) & (usd.index < hi)].dropna()
            bv = base_pnl.reindex(v.index)
            yrs = (min(pd.Timestamp(hi), v.index[-1]) - pd.Timestamp(lo)).days / 365.25
            eq = v.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
            yr = v.groupby(v.index.year).sum()
            diff = v - bv
            rows.append(dict(method=name, period=lab, n=len(v), per_yr=v.sum() / yrs, per_trade=v.mean(), dd=dd,
                             t=v.mean() / v.std() * np.sqrt(len(v)), yrs=f"{(yr > 0).sum()}/{len(yr)}",
                             d_yr=diff.sum() / yrs, t_diff=diff.mean() / diff.std() * np.sqrt(len(diff)) if diff.std() > 0 else 0.0))
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(HERE, "orb_exits_results.csv"), index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print(f"NQ ORB preset E, {len(methods()) - 1} exit variants, $ per 1 MNQ after costs. d_yr = method - base per year "
          f"(same days); t_diff = t-stat of the daily difference.\n")
    piv = r.pivot_table(index="method", columns="period", values=["per_yr", "dd", "t", "d_yr", "t_diff"], sort=False)
    print(piv[["per_yr", "dd", "t", "d_yr", "t_diff"]].round(1).to_string())
    yrs = r.pivot_table(index="method", columns="period", values="yrs", aggfunc="first", sort=False)
    print("\nYears positive:\n" + yrs.to_string())
    b = r[r.method == "base (E)"].set_index("period")
    w = r[r.method != "base (E)"].groupby("method", sort=False).apply(
        lambda g: (g.set_index("period").per_yr > b.per_yr).all())
    print(f"\nBeat E's $/yr in all three periods: {', '.join(w[w].index) or 'none'}")
    w2 = r[r.method != "base (E)"].groupby("method", sort=False).apply(
        lambda g: ((g.set_index("period").per_yr / g.set_index("period").dd) > (b.per_yr / b.dd)).all())
    print(f"Better $/yr per $ of drawdown in all three periods: {', '.join(w2[w2].index) or 'none'}")


if __name__ == "__main__":
    main()
