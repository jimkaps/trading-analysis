"""Gap 8: limit (maker-first) entries on preset E, the user's London ORB and IBS-both. See PREREG.md.

Usage: python limit_entries.py [thr_ticks=1] [fb_slip_ticks=1]
Writes trades_<tag>.csv and summary_<tag>.csv next to this file.
Reads only 2013-2023 Dukascopy 1m pickles (2024+ deliberately not loaded).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = "C:/Users/jimka/work/nq-es-edge-search/data/idx"
ADATA = "C:/Users/jimka/work/nq-es-edge-search/data/adaptive"
YEARS = range(2013, 2024)  # 2024+ NOT read (possible locked NQ test window)
TICK, PV, COMM = 0.25, 2.0, 0.62
THR = float(sys.argv[1]) * TICK if len(sys.argv) > 1 else TICK      # trade-through needed for a limit fill
FBS = float(sys.argv[2]) * TICK if len(sys.argv) > 2 else TICK      # market / fallback slippage
SLIP = TICK                                                         # baseline market/stop slippage (fixed)
TAG = f"thr{int(round(THR / TICK))}_fb{int(round(FBS / TICK))}"


def window(d):
    d = pd.Timestamp(d)
    if pd.Timestamp("2014-01-01") <= d <= pd.Timestamp("2019-12-31"):
        return "V1_2014_19"
    if pd.Timestamp("2020-01-01") <= d <= pd.Timestamp("2022-12-31"):
        return "D_2020_22"
    if pd.Timestamp("2023-01-01") <= d <= pd.Timestamp("2023-12-31"):
        return "V2_2023"
    return None


def load():
    assert max(YEARS) <= 2023
    d = pd.concat([pd.read_pickle(f"{IDX}/USATECHIDXUSD_{y}_m1.pkl") for y in YEARS]).sort_index()
    d = d[~d.index.duplicated()]
    med = d.c.rolling(11, center=True, min_periods=3).median()
    bh = (d.h / med - 1).abs() > 0.01
    bl = (d.l / med - 1).abs() > 0.01
    d.loc[bh, "h"] = d.loc[bh, ["o", "c"]].max(axis=1)
    d.loc[bl, "l"] = d.loc[bl, ["o", "c"]].min(axis=1)
    lon = d.index.tz_convert("Europe/London")
    ny = d.index.tz_convert("America/New_York")
    d["lmin"] = lon.hour * 60 + lon.minute
    d["nmin"] = ny.hour * 60 + ny.minute
    d["ndate"] = pd.to_datetime(ny.date)
    d["gdate"] = pd.to_datetime((ny + pd.Timedelta(hours=6)).date)  # Globex day 18:00-17:00 NY
    print(f"loaded {len(d):,} bars {d.index[0]} -> {d.index[-1]}; spikes clipped h {bh.sum()} l {bl.sum()}")
    return d


def first(mask, a, b):
    """first index i in [a, b] with mask[i], else -1"""
    if b < a:
        return -1
    m = mask[a:b + 1]
    k = np.argmax(m)
    return a + k if m[k] else -1


def sim(o, h, l, c, dr, ep, sl, tp, sl_from, tp_from, last, exit_px):
    """Walk bars sl_from..last. SL stop (gap -> open), 1 tick slip; TP limit needs 1 tick through. SL first."""
    for j in range(min(sl_from, tp_from), last + 1):
        if j >= sl_from and sl is not None:
            if dr == 1 and l[j] <= sl:
                return (min(sl, o[j]) if j > sl_from else sl) - SLIP, "sl"
            if dr == -1 and h[j] >= sl:
                return (max(sl, o[j]) if j > sl_from else sl) + SLIP, "sl"
        if j >= tp_from and tp is not None:
            if dr == 1 and h[j] >= tp + TICK:
                return tp, "tp"
            if dr == -1 and l[j] <= tp - TICK:
                return tp, "tp"
    return exit_px - dr * SLIP, "time"


def pnl(dr, ep, xp):
    return dr * (xp - ep) * PV - 2 * COMM


def limit_fill(l, h, dr, L, a, b):
    if dr == 1:
        return first(l <= L - THR, a, b)
    return first(h >= L + THR, a, b)


# ------------------------------------------------------------------ (a) preset E
def run_E(day, adr):
    o, h, l, c = (day[k].to_numpy() for k in "ohlc")
    lm, nm = day.lmin.to_numpy(), day.nmin.to_numpy()
    rmask = (lm >= 450) & (lm < 510)
    if rmask.sum() < 50 or not np.isfinite(adr):
        return []
    rh, rl = h[rmask].max(), l[rmask].min()
    a0 = np.where(rmask)[0][-1] + 1          # first bar after the range (London 08:30)
    ixs = np.where(nm >= 955)[0]
    ixs = ixs[ixs > a0]
    if a0 >= len(o) or len(ixs) == 0:
        return []
    ix = ixs[0]
    t = first((h >= rh) | (l <= rl), a0, ix - 1)
    if t < 0:
        return []
    both = h[t] >= rh and l[t] <= rl
    if both:
        dr = 1 if abs(o[t] - rh) <= abs(o[t] - rl) else -1
    else:
        dr = 1 if h[t] >= rh else -1
    lvl = rh if dr == 1 else rl
    sl = lvl - dr * adr
    ep = (max(lvl, o[t]) if dr == 1 else min(lvl, o[t])) + dr * SLIP
    xp, why = sim(o, h, l, c, dr, ep, sl, None, t, t + 1, ix - 1, o[ix])
    base = pnl(dr, ep, xp)
    rows = [dict(strat="E", var="base", dr=dr, base=base, pnl=base, status="market", flag_both=both)]
    for k in (0, 2, 4, 8):
        L = lvl - dr * k * TICK
        for T in (1, 5, 15, "skip"):
            dl = ix - 1 if T == "skip" else min(t + T, ix - 1)
            j = limit_fill(l, h, dr, L, t + 1, dl)
            var = f"k{k}_T{T}"
            if j >= 0:
                xp, _ = sim(o, h, l, c, dr, L, sl, None, j, j + 1, ix - 1, o[ix])
                rows.append(dict(strat="E", var=var, dr=dr, base=base, pnl=pnl(dr, L, xp), status="filled"))
            elif T == "skip" or t + T >= ix:
                rows.append(dict(strat="E", var=var, dr=dr, base=base, pnl=0.0, status="missed"))
            else:
                f = t + T
                fp = c[f] + dr * FBS
                xp, _ = sim(o, h, l, c, dr, fp, sl, None, f + 1, f + 1, ix - 1, o[ix])
                rows.append(dict(strat="E", var=var, dr=dr, base=base, pnl=pnl(dr, fp, xp), status="fallback",
                                 adverse_pts=dr * (fp - L)))
    return rows


# ------------------------------------------------------------------ (b) user's London ORB
def run_U(day):
    o, h, l, c = (day[k].to_numpy() for k in "ohlc")
    lm, nm = day.lmin.to_numpy(), day.nmin.to_numpy()
    rmask = (lm >= 450) & (lm < 500)
    if rmask.sum() < 40:
        return []
    rh, rl = h[rmask].max(), l[rmask].min()
    ixs = np.where(nm <= 959)[0]
    if len(ixs) == 0:
        return []
    ix = ixs[-1]
    if nm[ix] < 950:
        return []
    rend = np.where(rmask)[0][-1]
    cand = np.where((lm >= 500) & (lm < 1020))[0]
    cand = cand[cand > rend]
    if len(cand) == 0:
        return []
    bins = (lm[cand] - 500) // 5
    e = sig_close = None
    for b in np.unique(bins):
        idx = cand[bins == b]
        last = idx[-1]
        if c[last] > rh or c[last] < rl:
            sig_close, dr, e = c[last], (1 if c[last] > rh else -1), last + 1
            break
    if e is None or e >= ix or nm[e] >= 955:
        return []
    ep = o[e] + dr * SLIP
    xp, _ = sim(o, h, l, c, dr, ep, ep - dr * 211, ep + dr * 205, e, e, ix, c[ix])
    base = pnl(dr, ep, xp)
    rows = [dict(strat="U", var="base", dr=dr, base=base, pnl=base, status="market")]
    ix955 = np.where(nm < 955)[0][-1]
    refs = [(f"k{k}", sig_close - dr * k * TICK) for k in (0, 2, 4, 8)] + [("lvl", rh if dr == 1 else rl)]
    for name, L in refs:
        for T in (1, 5, 15, "skip"):
            dl = ix955 if T == "skip" else min(e + T - 1, ix955)
            j = limit_fill(l, h, dr, L, e, dl)
            var = f"{name}_T{T}"
            if j >= 0:
                xp, _ = sim(o, h, l, c, dr, L, L - dr * 211, L + dr * 205, j, j + 1, ix, c[ix])
                rows.append(dict(strat="U", var=var, dr=dr, base=base, pnl=pnl(dr, L, xp), status="filled"))
            elif T == "skip" or e + T - 1 >= ix955:
                rows.append(dict(strat="U", var=var, dr=dr, base=base, pnl=0.0, status="missed"))
            else:
                f = e + T - 1
                fp = c[f] + dr * FBS
                xp, _ = sim(o, h, l, c, dr, fp, fp - dr * 211, fp + dr * 205, f + 1, f + 1, ix, c[ix])
                rows.append(dict(strat="U", var=var, dr=dr, base=base, pnl=pnl(dr, fp, xp), status="fallback",
                                 adverse_pts=dr * (fp - L)))
    return rows


# ------------------------------------------------------------------ (c) IBS-both
def ibs_trades():
    nd = pd.read_csv(f"{ADATA}/NDX_1d.csv", index_col=0, parse_dates=True)
    sp = pd.read_csv(f"{ADATA}/SPX_1d.csv", index_col=0, parse_dates=True)
    j = nd.join(sp, lsuffix="_n", rsuffix="_s", how="inner")
    j = j[(j.index >= "2013-06-01") & (j.index <= "2023-12-31")]
    ibn = (j.c_n - j.l_n) / (j.h_n - j.l_n)
    ibs = (j.c_s - j.l_s) / (j.h_s - j.l_s)
    dates = list(j.index)
    out, i = [], 0
    while i < len(dates):
        if ibn.iloc[i] < 0.2 and ibs.iloc[i] < 0.2:
            x = None
            for q in range(i + 1, min(i + 6, len(dates))):
                if ibn.iloc[q] > 0.8 or q == i + 5:
                    x = q
                    break
            if x is None:
                break  # exit beyond 2023: dropped
            out.append((dates[i], dates[x]))
            i = x + 1
        else:
            i += 1
    return out


def run_I(m1):
    by = {d: g for d, g in m1[(m1.nmin >= 955) & (m1.nmin < 975)].groupby("ndate")}
    rows_all = []
    for ed, xd in ibs_trades():
        if window(ed) is None or ed not in by or xd not in by:
            continue
        g, gx = by[ed], by[xd]
        nm = g.nmin.to_numpy()
        if not ((nm == 958).any() and (nm == 959).any()) or not (gx.nmin == 959).any():
            continue
        o, h, l, c = (g[k].to_numpy() for k in "ohlc")
        i58, i59 = np.where(nm == 958)[0][0], np.where(nm == 959)[0][0]
        xp = gx.c.to_numpy()[np.where(gx.nmin.to_numpy() == 959)[0][0]] - SLIP
        ep = c[i59] + SLIP
        base = (xp - ep) * PV - 2 * COMM
        rows = [dict(strat="I", var="base", dr=1, base=base, pnl=base, status="market")]
        R = c[i58]
        for k in (0, 2, 4, 8, 16):
            L = R - k * TICK
            for W in ("1600", "1605", "1615", "skip"):
                end = {"1600": 959, "1605": 964, "1615": 974, "skip": 974}[W]
                last = np.where(nm <= end)[0][-1]
                jf = first(l <= L - THR, i59, last)
                var = f"k{k}_W{W}"
                if jf >= 0:
                    rows.append(dict(strat="I", var=var, dr=1, base=base, pnl=(xp - L) * PV - 2 * COMM,
                                     status="filled"))
                elif W == "skip":
                    rows.append(dict(strat="I", var=var, dr=1, base=base, pnl=0.0, status="missed"))
                else:
                    fp = c[last] + FBS
                    rows.append(dict(strat="I", var=var, dr=1, base=base, pnl=(xp - fp) * PV - 2 * COMM,
                                     status="fallback", adverse_pts=fp - L))
        for r in rows:
            r["date"] = ed
        rows_all += rows
    return rows_all


def main():
    m1 = load()
    # ADR14 from Globex days
    gd = m1.groupby("gdate").agg(h=("h", "max"), l=("l", "min"), n=("c", "size"))
    gd = gd[gd.n >= 300]
    adr = (gd.h - gd.l).rolling(14).mean().shift(1)
    rows = []
    for d, day in m1.groupby("gdate"):
        if window(d) is None or d.weekday() >= 5:
            continue
        day = day.reset_index(drop=True)
        for r in run_E(day, adr.get(d, np.nan)) + run_U(day):
            r["date"] = d
            rows.append(r)
    rows += run_I(m1)
    T = pd.DataFrame(rows)
    T["win"] = T.date.map(window)
    T.to_csv(f"{HERE}/trades_{TAG}.csv", index=False)

    out = []
    for (s, v, w), g in T[T["var"] != "base"].groupby(["strat", "var", "win"]):
        diff = g.pnl - g.base
        n = len(g)
        filled, fb, miss = (g.status == "filled"), (g.status == "fallback"), (g.status == "missed")
        notfilled = ~filled
        out.append(dict(strat=s, var=v, win=w, n=n, fill=filled.mean(), fallback=fb.mean(), missed=miss.mean(),
                        base=g.base.mean(), var_pnl=g.pnl.mean(), diff=diff.mean(),
                        t=diff.mean() / diff.std(ddof=1) * np.sqrt(n) if diff.std() > 0 else np.nan,
                        base_if_filled=g.base[filled].mean(), base_if_unfilled=g.base[notfilled].mean(),
                        diff_if_filled=diff[filled].mean(), diff_if_fallback=diff[fb].mean() if fb.any() else np.nan,
                        adverse_pts=g.adverse_pts[fb].mean() if "adverse_pts" in g and fb.any() else np.nan))
    S = pd.DataFrame(out)
    S.to_csv(f"{HERE}/summary_{TAG}.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    print(S.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
