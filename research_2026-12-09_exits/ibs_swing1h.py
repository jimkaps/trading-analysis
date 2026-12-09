"""1-hour swing-low stops with bigger buffers on the IBS app rule, on Nasdaq-100 1-minute data at the real 15:50
decision time (Jun 2013 - Nov 2026).

Rules written before running (9 Dec 2026):
  App rule at 15:50 New York (as FINDINGS_2026-12-01_ibs_methods.md): today's IBS and RSI(2) from the 09:30-15:50
  high, low and last price; yesterday's IBS and the RSI history from full 09:30-16:00 bars. Buy at the 15:50 price when
  (IBS < 0.3 today and yesterday) or IBS < 0.1 or RSI(2) < 10, not on Fridays; sell at 15:50 the next day unless the
  rule fires again. Base: no stop. Costs as ibs_exits.py (CFD spread, financing, FX); £2,000 a trade.
  1h bars on New York clock hours, all hours (the CFD trades overnight). Swing = 1h bar whose low is the lowest of n
  bars each side, usable once confirmed. Buffer = k x ATR14 of the 1h bars.
    first stop : at entry, a stop at the most recent confirmed 1h swing low below the entry - buffer (used if it is
                 0.2-3 x the daily ATR14 below the entry; otherwise no stop)
    trail      : no first stop; at every 1h close after entry the stop ratchets to the last confirmed 1h swing low - buffer
    first+trail: both
  Stops are checked minute by minute through the night; a gap through the stop fills at the next price.
  After a stop-out the rule can buy again at a later 15:50 decision. n = 2, 3, 5; k = 0.5, 1.0, 1.5, 2.0.
  Luck check (first-stop variants): stop distances shuffled between trades, 100 draws.
Usage: python ibs_swing1h.py ../nq_1m.parquet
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
import ibs_exits as ie  # noqa: E402

NAN = np.nan
NS, KS = (2, 3, 5), (0.5, 1.0, 1.5, 2.0)
MODES = {"first stop": 1, "trail": 2, "first+trail": 3}
DEC, OPEN_M, CLOSE_M = 950, 570, 960            # 15:50, 09:30, 16:00 New York
PERIODS = (("2013-19", "2013-06-01", "2020-01-01"), ("2020-26", "2020-01-01", "2026-12-01"))
POS = 2000.0
rng = np.random.default_rng(13)


@njit
def scan(Of, Hf, Lf, Cf, a, b, stop, mode, lsl, atr1, k):
    """Minutes a..b-1 (flat index). Returns (exit_index or -1, exit_price). Trail updates at each 1h close."""
    last = NAN
    for t in range(a, b):
        h = Hf[t]
        if h != h:
            continue
        if stop == stop:
            o = Of[t]
            if last != last and o <= stop:          # first price after a gap (or the first minute) below the stop
                return t, o
            if Lf[t] <= stop:
                return t, min(stop, o) if o == o else stop
        last = Cf[t]
        if (mode == 2 or mode == 3) and (t + 1) % 60 == 0:
            q = t // 60
            v = lsl[q]; a1 = atr1[q]
            if v == v and a1 == a1:
                new = v - k * a1
                if stop != stop or new > stop:
                    stop = new
    return -1, NAN


def main():
    df = pd.read_parquet(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "nq_1m.parquet"))
    days, O, H, L, C = s.day_matrix(df, "America/New_York")
    nd = len(days)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        cnt = np.sum(~np.isnan(C[:, OPEN_M:DEC]), axis=1)
        dH, dL = np.nanmax(H[:, OPEN_M:DEC], axis=1), np.nanmin(L[:, OPEN_M:DEC], axis=1)
        rH, rL = np.nanmax(H[:, OPEN_M:CLOSE_M], axis=1), np.nanmin(L[:, OPEN_M:CLOSE_M], axis=1)
        dP = pd.DataFrame(C[:, OPEN_M:DEC]).ffill(axis=1).iloc[:, -1].to_numpy()
        rC = pd.DataFrame(C[:, OPEN_M:CLOSE_M]).ffill(axis=1).iloc[:, -1].to_numpy()
        h1 = np.nanmax(H.reshape(nd, 24, 60), axis=2).ravel()
        l1 = np.nanmin(L.reshape(nd, 24, 60), axis=2).ravel()
        c1 = pd.DataFrame(C.reshape(nd * 24, 60)).ffill(axis=1).iloc[:, -1].to_numpy()
    valid = (cnt >= 300) & (days.weekday < 5) & (rH > rL)
    vi = np.flatnonzero(valid)
    # daily series on valid sessions
    ibs_full = (rC - rL) / (rH - rL)
    ibs_dec = (dP - dL) / (dH - dL)
    rsi_dec = np.full(nd, NAN); ag = al = NAN
    prev = None
    for d in vi:
        if prev is not None:
            ch = dP[d] - rC[prev]
            g, lo_ = max(ch, 0), max(-ch, 0)
            if ag == ag:
                a2 = ag + 0.5 * (g - ag); l2 = al + 0.5 * (lo_ - al)
                rsi_dec[d] = 100 - 100 / (1 + a2 / l2) if l2 > 0 else 100.0
            chf = rC[d] - rC[prev]
            gf, lf = max(chf, 0), max(-chf, 0)
            ag = gf if ag != ag else ag + 0.5 * (gf - ag)
            al = lf if al != al else al + 0.5 * (lf - al)
        prev = d
    prev_ibs = np.full(nd, NAN); prev_ibs[vi[1:]] = ibs_full[vi[:-1]]
    sig = valid & (((ibs_dec < 0.3) & (prev_ibs < 0.3)) | (ibs_dec < 0.1) | (rsi_dec < 10)) & (days.weekday != 4)
    sig_any = valid & (((ibs_dec < 0.3) & (prev_ibs < 0.3)) | (ibs_dec < 0.1) | (rsi_dec < 10))
    # daily ATR14 (full sessions) for the stop bounds
    s_rC = pd.Series(rC[vi]); tr = pd.concat([pd.Series(rH[vi] - rL[vi]), (pd.Series(rH[vi]) - s_rC.shift()).abs(),
                                              (pd.Series(rL[vi]) - s_rC.shift()).abs()], axis=1).max(axis=1)
    datr = np.full(nd, NAN); datr[vi] = tr.rolling(14).mean().to_numpy()
    # 1h ATR and swings
    bars = pd.DataFrame({"h": h1, "l": l1, "c": c1}); v = bars.dropna(); pc = v.c.shift()
    trh = pd.concat([v.h - v.l, (v.h - pc).abs(), (v.l - pc).abs()], axis=1).max(axis=1)
    atr1 = trh.ewm(alpha=1 / 14, adjust=False).mean().reindex(bars.index).ffill().to_numpy()
    sw = {}
    for n in NS:
        w = 2 * n + 1
        sl = v.l.where(v.l == v.l.rolling(w, center=True).min()).shift(n).reindex(bars.index).to_numpy()
        sw[n] = (sl, pd.Series(sl).ffill().to_numpy())
    Of, Hf, Lf, Cf = O.ravel(), H.ravel(), L.ravel(), C.ravel()
    nxt = np.full(nd, -1); nxt[vi[:-1]] = vi[1:]

    def run(mode=0, n=2, k=0.0, over=None):
        sl, lsl = sw[n]
        out, d = [], vi[0]
        sds = {}
        while d >= 0 and d < nd:
            if not sig[d]:
                d = nxt[d]; continue
            e = dP[d]; t0 = d * 1440 + DEC
            stop = NAN; sdist = NAN
            if mode in (1, 3):
                if over is not None:
                    sdist = over.get(d, NAN)
                else:
                    hb = d * 24 + 14                         # last 1h bar closed before 15:50 (14:00-15:00)
                    for q in range(hb, max(hb - 24 * 10, 0), -1):
                        lv = sl[q]
                        if lv == lv and lv < e:
                            dd = e - (lv - k * atr1[hb])
                            if 0.2 * datr[d] <= dd <= 3 * datr[d]:
                                sdist = dd
                            break
                if sdist == sdist:
                    stop = e - sdist; sds[d] = sdist
            # hold until a 15:50 where the rule does not fire again, or the stop
            j = nxt[d]
            while j >= 0 and sig_any[j]:
                j = nxt[j]
            if j < 0:
                break
            t1 = j * 1440 + DEC
            ti, xp = scan(Of, Hf, Lf, Cf, t0, t1, stop, mode, lsl, atr1, k)
            if ti >= 0:
                xd = ti // 1440; x = xp
                # next possible entry: the 15:50 decision of the stop day if the stop came before it, else the next session
                if (ti % 1440) < DEC and valid[xd] and xd > d:
                    d2 = xd
                else:                                        # first valid session after the stop day
                    q = np.searchsorted(vi, xd, side="right")
                    d2 = vi[q] if q < len(vi) else -1
            else:
                xd = j; x = dP[j]; d2 = nxt[j]
            nights = (days[xd] - days[d]).days
            net = x / e - 1 - ie.RT - ie.FIN * nights
            net -= ie.FX * abs(net)
            out.append(dict(t=days[xd], ret=net, d=d, stopped=ti >= 0))
            d = d2
        return pd.DataFrame(out), sds

    def summ(t, lo, hi):
        t = t[(t.t >= lo) & (t.t < hi)]
        r = t.ret.values; yrs = (min(pd.Timestamp(hi), t.t.iloc[-1]) - pd.Timestamp(lo)).days / 365.25
        pnl = r * POS; eq = np.cumsum(pnl); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
        yr = pd.Series(pnl, index=t.t).groupby(t.t.dt.year).sum()
        return dict(n=len(r), per=r.mean() * 100, t=r.mean() / r.std(ddof=1) * np.sqrt(len(r)), py=pnl.sum() / yrs,
                    dd=dd, score=pnl.sum() / yrs / dd * 1000 if dd > 0 else NAN, yrs=f"{(yr > 0).sum()}/{len(yr)}",
                    stopped=t.stopped.mean())

    rows = []
    base, _ = run()
    for lab, lo, hi in PERIODS:
        rows.append(dict(variant="app rule, no stop", period=lab, **summ(base, lo, hi), used=NAN, luck=NAN))
    full = summ(base, "2013-06-01", "2026-12-01")
    for mname, mode in MODES.items():
        for n in NS:
            for k in KS:
                t, sds = run(mode, n, k)
                draws = []
                if mode == 1 and sds:
                    keys = list(sds); vals = np.array([sds[x] for x in keys])
                    for _ in range(100):
                        sh = dict(zip(keys, rng.permutation(vals)))
                        draws.append(run(mode, n, k, over=sh)[0])
                for lab, lo, hi in PERIODS:
                    sm = summ(t, lo, hi)
                    tot = t[(t.t >= lo) & (t.t < hi)].ret.sum()
                    luck = np.mean([x[(x.t >= lo) & (x.t < hi)].ret.sum() >= tot for x in draws]) if draws else NAN
                    ents = t[(t.t >= lo) & (t.t < hi)].d
                    used = np.mean([x in sds for x in ents]) if mode != 2 else 1.0
                    rows.append(dict(variant=f"{mname} n{n} buf {k} ATR", period=lab, **sm, used=used, luck=luck))
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(HERE, "ibs_swing1h_results.csv"), index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    print(f"IBS app rule at 15:50 on Nasdaq-100 1-min data, 36 1h swing-stop variants. £2,000 a trade, CFD costs.\n"
          f"Check vs FINDINGS_2026-12-01_ibs_methods.md (0.35%/trade, t 3.9, 26 trades/yr, £182/yr): this rebuild "
          f"{full['per']:.2f}%/trade, t {full['t']:.1f}, {full['n'] / 13.5:.0f} trades/yr, £{full['py']:.0f}/yr.\n"
          "score = £/yr per £1,000 of worst drawdown; stopped = share of trades closed by the stop; used = share of trades "
          "with a first stop; luck = share of 100 shuffled-distance draws as good.\n")
    order = list(dict.fromkeys(r.variant))
    out = pd.concat({c: r.pivot_table(index="variant", columns="period", values=c, sort=False).reindex(order)
                     for c in ("n", "per", "t", "py", "dd", "score", "stopped", "used", "luck")}, axis=1)
    print(out.round(2).to_string())
    b = r[r.variant.str.startswith("app")].set_index("period")
    vv = r[~r.variant.str.startswith("app")]
    w = vv.groupby("variant", sort=False).apply(lambda g: (g.set_index("period").score > b.score).all())
    w2 = vv.groupby("variant", sort=False).apply(lambda g: (g.set_index("period").py > b.py).all())
    print(f"\nBetter score than no stop in both periods: {', '.join(w[w].index) or 'none'}")
    print(f"More £/yr than no stop in both periods: {', '.join(w2[w2].index) or 'none'}")


if __name__ == "__main__":
    main()
