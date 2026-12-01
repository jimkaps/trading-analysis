"""The two BTC strategies, rebuilt on Binance BTCUSDT perpetual 1-minute bars, producing a trade list.

Every trade: signal time (bar close = when the order goes in), direction, the 1-minute-open entry a
TradingView backtest would use, and the exit (time, price, kind). Exits are taker by nature (stops,
trailing stops, time exits sent as market orders), so the execution study only changes the entry.

BB60 : BTC 60-min Bollinger(20, 3.0) breakout (FINDINGS_bollinger.md). First 60-min close outside the band,
       trade with the break; stop 1.5 x ATR14(60m), trailed to the middle band; 50-bar (50 h) time stop.
SFP  : 4h swing-failure half of "BTC 4h SFP+VOL" (STRATEGIES.md, rebuilt from the written rules):
       wick through the 20-bar low (high) that closes back inside, with the EMA50/EMA200 trend;
       chandelier stop 2 x ATR14(4h); 60-bar (240 h) time exit.
VOL  : volume half: volume > 2 x its 50-bar average, body > 0.8 x ATR14, bar in the trend direction;
       chandelier stop 2.5 x ATR14(4h); 60-bar time exit.
One open position at a time per strategy.
"""
import numpy as np
import pandas as pd
from numba import njit


def bars(m1, tf):
    b = m1.resample(f"{tf}min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    return b


def atr(b, n=14):
    pc = b.close.shift()
    tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


@njit(cache=True)
def sim(sig_pos, sig_dir, sig_dist, O, H, L, C, mid, mode, max_min):
    """mode 0: chandelier trail by sig_dist; mode 1: initial stop then trail to `mid` (middle band)."""
    n = len(O)
    m = len(sig_pos)
    ent = np.full(m, -1, np.int64)
    xj = np.full(m, -1, np.int64)
    xpx = np.full(m, np.nan)
    kind = np.zeros(m, np.int64)          # 1 stop, 2 time
    busy_until = -1
    for s in range(m):
        p = sig_pos[s] + 1
        if p >= n or p <= busy_until or not (sig_dist[s] > 0):
            continue
        d = sig_dir[s]
        e = O[p]
        dist = sig_dist[s]
        stop = e - d * dist
        ext = e
        end = min(p + max_min, n)
        ent[s] = p
        xj[s] = end - 1
        xpx[s] = C[end - 1]
        kind[s] = 2
        for j in range(p, end):
            if j > p:
                if mode == 1:
                    mm = mid[j - 1]
                    if d > 0 and mm > stop:
                        stop = mm
                    elif d < 0 and mm < stop:
                        stop = mm
                else:
                    if d > 0:
                        ext = max(ext, H[j - 1])
                        stop = max(stop, ext - dist)
                    else:
                        ext = min(ext, L[j - 1])
                        stop = min(stop, ext + dist)
            if d > 0 and L[j] <= stop:
                xpx[s] = min(O[j], stop); xj[s] = j; kind[s] = 1; break
            if d < 0 and H[j] >= stop:
                xpx[s] = max(O[j], stop); xj[s] = j; kind[s] = 1; break
        busy_until = xj[s]
    return ent, xj, xpx, kind


def _run(m1, name, b, end_pos, dirs, dist, mode, max_min, mid1m=None):
    idx = m1.index
    O, H, L, C = (m1[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    mid = mid1m if mid1m is not None else np.zeros(len(O))
    ent, xj, xpx, kind = sim(end_pos.astype(np.int64), dirs.astype(np.int64), dist.astype(float),
                             O, H, L, C, mid, mode, max_min)
    ok = ent >= 0
    t = pd.DataFrame({
        "strategy": name,
        "signal": idx[ent[ok]],                       # = bar close; order goes in now
        "dir": dirs[ok].astype(int),
        "entry_1m_open": O[ent[ok]],
        "exit_time": idx[xj[ok]] + pd.Timedelta(minutes=1),
        "exit_px": xpx[ok],
        "exit_kind": np.where(kind[ok] == 1, "stop", "time"),
    })
    t["gross_tv"] = t.dir * (t.exit_px / t.entry_1m_open - 1) * 100
    return t.reset_index(drop=True)


def end_positions(m1, b, tf):
    """Index of the last 1-minute bar inside each tf bar (signal known at its close)."""
    return np.searchsorted(m1.index.values, (b.index + pd.Timedelta(minutes=tf)).values) - 1


def bb60(m1, k=3.0, sl=1.5):
    b = bars(m1, 60)
    e = end_positions(m1, b, 60)
    mid = b.close.rolling(20).mean()
    sd = b.close.rolling(20).std(ddof=0)
    up, dn = mid + k * sd, mid - k * sd
    lg = (b.close > up) & ~(b.close.shift() > up.shift())
    sh = (b.close < dn) & ~(b.close.shift() < dn.shift())
    a = atr(b).to_numpy()
    sel = np.where(lg | sh)[0]
    dirs = np.where(lg.to_numpy()[sel], 1, -1)
    mid1m = np.full(len(m1), np.nan)
    mid1m[e] = mid.to_numpy()
    mid1m = pd.Series(mid1m).ffill().to_numpy()
    return _run(m1, "BB60", b, e[sel], dirs, sl * a[sel], 1, 50 * 60, mid1m)


def sfp_vol(m1):
    b = bars(m1, 240)
    e = end_positions(m1, b, 240)
    a = atr(b)
    up = b.close.ewm(span=50, adjust=False).mean() > b.close.ewm(span=200, adjust=False).mean()
    dn = ~up
    lo20, hi20 = b.low.rolling(20).min().shift(), b.high.rolling(20).max().shift()
    sfp_l = (b.low < lo20) & (b.close > lo20) & up
    sfp_s = (b.high > hi20) & (b.close < hi20) & dn
    body = (b.close - b.open).abs()
    big = (b.volume > 2 * b.volume.rolling(50).mean().shift()) & (body > 0.8 * a)
    vol_l = big & (b.close > b.open) & up
    vol_s = big & (b.close < b.open) & dn
    out = []
    for name, l, s, k in (("SFP", sfp_l, sfp_s, 2.0), ("VOL", vol_l, vol_s, 2.5)):
        sel = np.where((l | s).to_numpy())[0]
        sel = sel[sel >= 200]                         # EMA200 warm-up
        dirs = np.where(l.to_numpy()[sel], 1, -1)
        out.append(_run(m1, name, b, e[sel], dirs, k * a.to_numpy()[sel], 0, 60 * 240))
    return pd.concat(out, ignore_index=True)


def all_trades(m1, start="2023-01-01", end="2026-11-01"):
    t = pd.concat([bb60(m1), sfp_vol(m1)], ignore_index=True)
    t = t[(t.signal >= start) & (t.signal < end)]
    return t.sort_values("signal").reset_index(drop=True)
