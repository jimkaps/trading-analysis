"""Day matrices and an opening-range-breakout simulator for 1-minute index / gold data (HistData, UTC).

Matrix rows = New York trading dates, columns = New York minute of day (0..1439). London times are mapped per
date (London-NY gap is 5 h, or 4 h in the DST-mismatch weeks).
ORB fills (match nq_orb_strategy.pine / orb_sweep.py): stop entries at range high / low from the range end,
first fill only; a minute that opens beyond the level fills at the open; SL / TP measured from the range level;
stop and target in the same minute = stop; a bar that triggers both entries is decided by the open's distance.
Costs, 1 MNQ: 1 point slippage a round trip (2 ticks a side) + $1.24 commission; $2 a point.
"""
import numpy as np
import pandas as pd
from numba import njit


def load(name):
    return pd.read_parquet(f"data/{name}_1m.parquet")


def matrices(df):
    loc = df.tz_convert("America/New_York")
    d = loc.index.normalize().tz_localize(None)
    mins = (loc.index.hour * 60 + loc.index.minute).to_numpy()
    days, di = np.unique(d.to_numpy(), return_inverse=True)
    sh = (len(days), 1440)
    M = {k: np.full(sh, np.nan) for k in ("open", "high", "low", "close")}
    for k in M:
        M[k][di, mins] = loc[k].to_numpy()
    days = pd.DatetimeIndex(days)
    # London 00:00 expressed in NY minutes for each date (usually -300)
    lon0 = []
    for dd in days:
        t = pd.Timestamp(dd.date(), tz="Europe/London").tz_convert("America/New_York")
        lon0.append((t - pd.Timestamp(dd.date(), tz="America/New_York")).total_seconds() / 60)
    return days, M["open"], M["high"], M["low"], M["close"], np.array(lon0, np.int64)


def adr(days, H, L, n=14):
    """14-day average of the daily high-low range of completed futures-style days (18:00 -> 17:00 NY)."""
    # futures day d = NY 18:00 of d-1 .. 17:00 of d
    hi = np.nanmax(np.where(np.arange(1440) < 17 * 60, H, np.nan), axis=1)
    lo = np.nanmin(np.where(np.arange(1440) < 17 * 60, L, np.nan), axis=1)
    hi_prev = np.r_[np.nan, np.nanmax(np.where(np.arange(1440) >= 18 * 60, H, np.nan), axis=1)[:-1]]
    lo_prev = np.r_[np.nan, np.nanmin(np.where(np.arange(1440) >= 18 * 60, L, np.nan), axis=1)[:-1]]
    rng = np.fmax(hi, hi_prev) - np.fmin(lo, lo_prev)
    s = pd.Series(rng, index=days)
    s = s[s.index.dayofweek < 5]
    return s.rolling(n, min_periods=10).mean().shift(1).reindex(days).to_numpy()


@njit(cache=True)
def orb(O, H, L, C, rs, re_, ex, sl, tp, entry_close5):
    """Per day: rs/re_/ex = NY minute arrays; sl/tp = distances in points (tp nan = none).
    entry_close5: 1 -> enter at the first 5-minute close outside the range instead of a stop order.
    Returns dir, entry px, exit px, entry minute, exit kind (1 sl, 2 tp, 3 time)."""
    nd = O.shape[0]
    dr = np.zeros(nd, np.int64); ep = np.full(nd, np.nan); xp = np.full(nd, np.nan)
    em = np.full(nd, -1, np.int64); kind = np.zeros(nd, np.int64)
    for d in range(nd):
        a, b, e = rs[d], re_[d], ex[d]
        if a < 0 or b > 1440 or e > 1440 or not (sl[d] > 0):
            continue
        rh = -1e18; rl = 1e18; nb = 0
        for m in range(a, b):
            if H[d, m] == H[d, m]:
                nb += 1; rh = max(rh, H[d, m]); rl = min(rl, L[d, m])
        if nb < (b - a) * 0.6 or rh <= rl:
            continue
        side = 0; px = 0.0; m0 = -1
        for m in range(b, e):
            if H[d, m] != H[d, m]:
                continue
            if entry_close5 == 1:
                if (m + 1) % 5 == 0:
                    if C[d, m] > rh:
                        side = 1; px = C[d, m]; m0 = m + 1; break
                    if C[d, m] < rl:
                        side = -1; px = C[d, m]; m0 = m + 1; break
                continue
            o = O[d, m]; up = H[d, m] >= rh; dn = L[d, m] <= rl
            if up or dn:
                if o >= rh: side = 1; px = o
                elif o <= rl: side = -1; px = o
                elif up and dn:
                    if rh - o <= o - rl: side = 1; px = rh
                    else: side = -1; px = rl
                elif up: side = 1; px = rh
                else: side = -1; px = rl
                m0 = m; break
        if side == 0:
            continue
        lvl = rh if side == 1 else rl
        if entry_close5 == 1:
            lvl = px
        stop = lvl - side * sl[d]
        tgt = lvl + side * tp[d] if tp[d] == tp[d] else np.nan
        dr[d] = side; ep[d] = px; em[d] = m0
        xp[d] = np.nan
        last = px
        for m in range(m0, e):
            if H[d, m] != H[d, m]:
                continue
            last = C[d, m]
            hs = (L[d, m] <= stop) if side == 1 else (H[d, m] >= stop)
            ht = False
            if tgt == tgt:
                ht = (H[d, m] >= tgt) if side == 1 else (L[d, m] <= tgt)
            if hs:
                o = O[d, m]
                xp[d] = (min(o, stop) if side == 1 else max(o, stop)) if m > m0 else stop
                kind[d] = 1; break
            if ht:
                o = O[d, m]
                xp[d] = (max(o, tgt) if side == 1 else min(o, tgt)) if m > m0 else tgt
                kind[d] = 2; break
        if kind[d] == 0:
            xp[d] = last; kind[d] = 3
    return dr, ep, xp, em, kind


def trades(days, res, pt_value=2.0, slip_pts=1.0, comm=1.24, price_ref=None):
    dr, ep, xp, em, kind = res
    ok = dr != 0
    pts = dr[ok] * (xp[ok] - ep[ok]) - slip_pts
    t = pd.DataFrame({"time": days[ok], "dir": dr[ok], "entry": ep[ok], "exit": xp[ok], "kind": kind[ok],
                      "pts": pts, "usd": pts * pt_value - comm})
    t["pct"] = t.pts / t.entry * 100
    return t


def lon_min(lon0, hhmm):
    h, m = divmod(hhmm, 100)
    return lon0 + h * 60 + m
