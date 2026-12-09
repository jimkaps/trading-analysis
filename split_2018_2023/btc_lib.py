"""BTC bar-level simulator shared by the BTC strategy tests (Binance BTCUSDT spot 1-min, 2017-12 -> 2026-12).

Conventions (backtest-standards.md):
  * a signal is known at the bar close; entry at the next bar's open (or a limit order on the 1-min data);
  * stops are updated only at bar closes and checked on the next bar: a bar that opens through the stop exits
    at its open, otherwise at the stop price (stop first; no target to clash with);
  * costs: Phemex taker 0.06 % a side, maker 0.01 %, funding 0.0005 % an hour held (~0.02 % on a 40 h hold);
  * R = net % move / initial stop distance in %; one position at a time per strategy.
"""
import numpy as np
import pandas as pd
from numba import njit

TAKER, MAKER, FUND_H = 0.0006, 0.0001, 0.000005
_M1 = None


def m1():
    global _M1
    if _M1 is None:
        _M1 = pd.read_parquet("data/btc_1m.parquet")
    return _M1


def bars(tf_min, df=None):
    df = m1() if df is None else df
    return df.resample(f"{tf_min}min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


def atr(b, n=14):
    pc = b.close.shift()
    tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


@njit(cache=True)
def sim(sig, d, dist, O, H, L, C, trail_ref, mode, k_atr, A, max_bars, ent_px_in):
    """sig: signal bar index (entry at sig+1 open unless ent_px_in given). mode:
       0 fixed stop; 1 chandelier: extreme of closed bars -/+ dist; 2 close -/+ k_atr*ATR[j] (ratchet);
       3 trail to trail_ref (middle band) once it is better than the stop."""
    n = len(O); m = len(sig)
    ei = np.full(m, -1, np.int64); xi = np.full(m, -1, np.int64)
    ep = np.full(m, np.nan); xp = np.full(m, np.nan)
    busy = -1
    for s in range(m):
        p = sig[s] + 1
        if p >= n or p <= busy or not (dist[s] > 0):
            continue
        dd = d[s]
        e = O[p] if np.isnan(ent_px_in[s]) else ent_px_in[s]
        stop = e - dd * dist[s]
        ext = e
        end = min(p + max_bars, n)
        ei[s] = p; ep[s] = e; xi[s] = end - 1; xp[s] = C[end - 1]
        for j in range(p, end):
            if dd > 0:
                if O[j] <= stop and j > p:
                    xp[s] = O[j]; xi[s] = j; break
                if L[j] <= stop:
                    xp[s] = min(stop, O[j]) if j > p else stop; xi[s] = j; break
            else:
                if O[j] >= stop and j > p:
                    xp[s] = O[j]; xi[s] = j; break
                if H[j] >= stop:
                    xp[s] = max(stop, O[j]) if j > p else stop; xi[s] = j; break
            # update the stop at the close of bar j
            if mode == 1:
                if dd > 0:
                    ext = max(ext, H[j]); stop = max(stop, ext - dist[s])
                else:
                    ext = min(ext, L[j]); stop = min(stop, ext + dist[s])
            elif mode == 2:
                if dd > 0:
                    stop = max(stop, C[j] - k_atr * A[j])
                else:
                    stop = min(stop, C[j] + k_atr * A[j])
            elif mode == 3:
                r = trail_ref[j]
                if dd > 0 and r > stop:
                    stop = r
                elif dd < 0 and r < stop:
                    stop = r
        busy = xi[s]
    return ei, xi, ep, xp


def run(b, sig_idx, dirs, dist, mode=0, k_atr=0.0, A=None, trail_ref=None, max_bars=60, tf_min=240,
        entry="market", limit_bp=10, limit_min=15, name=""):
    """Returns a trade table: time, dir, entry, exit, pct (net % move), R (net R), bars."""
    O, H, L, C = (b[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    A = np.zeros(len(O)) if A is None else np.asarray(A, float)
    tr_ref = np.zeros(len(O)) if trail_ref is None else np.asarray(trail_ref, float)
    sig_idx = np.asarray(sig_idx, np.int64); dirs = np.asarray(dirs, np.int64); dist = np.asarray(dist, float)
    ent_in = np.full(len(sig_idx), np.nan)
    maker = np.zeros(len(sig_idx), bool)
    if entry == "limit":
        # post-only limit limit_bp better than the signal close for limit_min minutes, else market
        mm = m1(); t1 = mm.index.values; lo1 = mm.low.to_numpy(); hi1 = mm.high.to_numpy(); op1 = mm.open.to_numpy()
        tclose = (b.index[np.minimum(sig_idx + 1, len(b) - 1)]).values
        start = np.searchsorted(t1, tclose)
        for s in range(len(sig_idx)):
            if sig_idx[s] + 1 >= len(O):
                continue
            c = C[sig_idx[s]]; lvl = c * (1 - dirs[s] * limit_bp / 1e4)
            w0, w1 = start[s], min(start[s] + limit_min, len(t1) - 1)
            if dirs[s] > 0:
                hit = (lo1[w0:w1] < lvl).any()
            else:
                hit = (hi1[w0:w1] > lvl).any()
            if hit:
                ent_in[s] = lvl; maker[s] = True
            else:
                ent_in[s] = op1[w1]
    ei, xi, ep, xp = sim(sig_idx, dirs, dist, O, H, L, C, tr_ref, mode, k_atr, A, max_bars, ent_in)
    ok = ei >= 0
    t = pd.DataFrame({"time": b.index[ei[ok]], "dir": dirs[ok], "entry": ep[ok], "exit": xp[ok],
                      "bars": xi[ok] - ei[ok] + 1, "dist": dist[ok]})
    fee = np.where(maker[ok], MAKER, TAKER) + TAKER + FUND_H * t.bars * tf_min / 60
    t["pct"] = (t.dir * (t.exit / t.entry - 1) - fee) * 100
    t["R"] = t.pct / 100 * t.entry / t.dist
    t["name"] = name
    return t


def random_like(b, n_sig, allowed_mask, dirs_from_mask, seed, **kw):
    """Random entries on bars where `allowed_mask` (e.g. the trend filter) holds, same count as the strategy."""
    rng = np.random.default_rng(seed)
    pool = np.where(allowed_mask)[0]
    pick = np.sort(rng.choice(pool, size=min(n_sig, len(pool)), replace=False))
    return pick, dirs_from_mask[pick]
