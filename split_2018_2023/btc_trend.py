"""BTC trend strategies: SFP+VOL (live-like and rebuild rules), BB-B 4h, BB60 1h.
For each: (1) the live / candidate settings as written in the repo, (2) a settings grid where the pick is made
on 2018-22 only and then read on 2023-26, (3) random entries with the same filter and exits.
Run: python btc_trend.py   -> results/btc_trend_*.csv"""
import itertools, sys
import numpy as np, pandas as pd
from btc_lib import bars, atr, run
from common import both, row, fmt_row, grid_report, split, TRAIN, TEST, by_year

B = {tf: bars(tf) for tf in (60, 120, 240)}
for b in B.values():
    b["atr"] = atr(b)
    b["e50"] = b.close.ewm(span=50, adjust=False).mean()
    b["e200"] = b.close.ewm(span=200, adjust=False).mean()
WARM = 250


def as_R(t):
    return t.assign(pnl=t.R)


def sfp(b, look=20, k=2.0, trend="live", tmax=60, trail="close", entry="market"):
    up = b.e50 > b.e200
    if trend == "live":          # correction file: the live script also needs close > EMA200
        tl, ts = up & (b.close > b.e200), ~up & (b.close < b.e200)
    elif trend == "ema":
        tl, ts = up, ~up
    else:
        tl = ts = pd.Series(True, index=b.index)
    lo, hi = b.low.rolling(look).min().shift(), b.high.rolling(look).max().shift()
    L = (b.low < lo) & (b.close > lo) & tl
    S = (b.high > hi) & (b.close < hi) & ts
    return _go(b, L, S, k, trail, tmax, entry, "SFP")


def vol(b, vm=2.0, body=0.8, k=2.5, trend="live", tmax=60, trail="close", entry="market"):
    up = b.e50 > b.e200
    if trend == "live":
        tl, ts = up & (b.close > b.e200), ~up & (b.close < b.e200)
    elif trend == "ema":
        tl, ts = up, ~up
    else:
        tl = ts = pd.Series(True, index=b.index)
    big = (b.volume > vm * b.volume.rolling(50).mean().shift()) & ((b.close - b.open).abs() > body * b.atr)
    return _go(b, big & (b.close > b.open) & tl, big & (b.close < b.open) & ts, k, trail, tmax, entry, "VOL")


def _go(b, L, S, k, trail, tmax, entry, name, tf=240):
    sel = np.where((L | S).to_numpy())[0]
    sel = sel[sel >= WARM]
    d = np.where(L.to_numpy()[sel], 1, -1)
    a = b.atr.to_numpy()
    mode = 2 if trail == "close" else 1
    return run(b, sel, d, k * a[sel], mode=mode, k_atr=k, A=a, max_bars=tmax, tf_min=tf, entry=entry, name=name)


def bb(b, tf, n=30, kk=2.5, sl=1.5, trend=True, tmax=100, entry="limit", name="BB"):
    mid = b.close.rolling(n).mean(); sd = b.close.rolling(n).std(ddof=0)
    up, dn = mid + kk * sd, mid - kk * sd
    L = (b.close > up) & ~(b.close.shift() > up.shift())
    S = (b.close < dn) & ~(b.close.shift() < dn.shift())
    if trend:
        L &= b.close > b.e200; S &= b.close < b.e200
    sel = np.where((L | S).to_numpy())[0]; sel = sel[sel >= WARM]
    d = np.where(L.to_numpy()[sel], 1, -1)
    return run(b, sel, d, sl * b.atr.to_numpy()[sel], mode=3, trail_ref=mid.to_numpy(), max_bars=tmax,
               tf_min=tf, entry=entry, name=name)


def random_bench(b, t, mask_l, mask_s, k, mode, tmax, tf, seeds=20, trail_ref=None):
    """Same number of trades per period, random bars inside the same trend filter, same stop/trail/time exit."""
    out = []
    a = b.atr.to_numpy()
    for s in range(seeds):
        rng = np.random.default_rng(s)
        both_ = (mask_l | mask_s).to_numpy().copy(); both_[:WARM] = False
        pool = np.where(both_)[0]
        pick = np.sort(rng.choice(pool, size=min(len(pool), int(len(t) * 1.6)), replace=False))
        d = np.where(mask_l.to_numpy()[pick], 1, -1)
        r = run(b, pick, d, k * a[pick], mode=mode, k_atr=k if mode == 2 else 0, A=a, trail_ref=trail_ref,
                max_bars=tmax, tf_min=tf, entry="market")
        out.append(r.assign(seed=s))
    return pd.concat(out)


def summarize_random(rb):
    res = []
    for s, g in rb.groupby("seed"):
        a, c = both(as_R(g))
        res.append((a["avg"], c["avg"]))
    res = np.array(res)
    return res[:, 0].mean(), res[:, 1].mean(), np.percentile(res[:, 1], 95)


rows, lines = [], []

def rep(name, t, note=""):
    r = row(name, as_R(t), "R/trade", note=note); rows.append(r); lines.append(fmt_row(r)); print(lines[-1], flush=True)
    return r

b4 = B[240]
# ---------------- 1. live / candidate settings ----------------
t_sfp = sfp(b4); t_vol = vol(b4)
rep("SFP live-like (close-2ATR trail, EMA trend+close>EMA200)", t_sfp)
rep("VOL live-like (close-2.5ATR trail)", t_vol)
rep("SFP rebuild (chandelier from extreme, EMA50/200)", sfp(b4, trend="ema", trail="ext"))
rep("VOL rebuild (chandelier from extreme)", vol(b4, trend="ema", trail="ext"))
t_bbb = bb(b4, 240, name="BB-B")
rep("BB-B 4h (30, 2.5, 1.5ATR, EMA200, limit, 100 bars)", t_bbb)
t_bb60 = bb(B[60], 60, n=20, kk=3.0, sl=1.5, trend=False, tmax=50, entry="limit", name="BB60")
rep("BB60 1h (20, 3.0, 1.5ATR, no trend, 50 bars)", t_bb60)
for nm, t in (("SFP", t_sfp), ("VOL", t_vol), ("BB-B", t_bbb), ("BB60", t_bb60)):
    print(nm, "by year R:", by_year(as_R(t)).round(1).to_dict())
pd.concat([t_sfp, t_vol, t_bbb, t_bb60]).to_csv("results/btc_live_trades.csv", index=False)

# ---------------- 2. random-entry benchmarks ----------------
up = b4.e50 > b4.e200
ml, ms = up & (b4.close > b4.e200), ~up & (b4.close < b4.e200)
for nm, t, k in (("SFP", t_sfp, 2.0), ("VOL", t_vol, 2.5)):
    rb = random_bench(b4, t, ml, ms, k, 2, 60, 240)
    tr_, te_, p95 = summarize_random(rb)
    lines.append(f"RANDOM entries, {nm} filter+exits: train avg {tr_:.3f}R, test avg {te_:.3f}R (95th pct of 20 seeds {p95:.3f})")
    print(lines[-1], flush=True)
mid = b4.close.rolling(30).mean().to_numpy()
rb = random_bench(b4, t_bbb, b4.close > b4.e200, b4.close < b4.e200, 1.5, 3, 100, 240, trail_ref=mid)
tr_, te_, p95 = summarize_random(rb)
lines.append(f"RANDOM entries, BB-B filter+exits: train avg {tr_:.3f}R, test avg {te_:.3f}R (95th pct {p95:.3f})"); print(lines[-1])
b1 = B[60]; mid1 = b1.close.rolling(20).mean().to_numpy(); allt = pd.Series(True, index=b1.index)
rb = random_bench(b1, t_bb60, allt & (b1.close > b1.close.shift()), allt & (b1.close <= b1.close.shift()), 1.5, 3, 50, 60, trail_ref=mid1)
tr_, te_, p95 = summarize_random(rb)
lines.append(f"RANDOM entries, BB60 exits (direction = last bar): train avg {tr_:.3f}R, test avg {te_:.3f}R (95th pct {p95:.3f})"); print(lines[-1])

# ---------------- 3. grids: pick on 2018-22, read 2023-26 ----------------
def gridrun(fn, space, keys, label):
    res = []
    for combo in itertools.product(*space):
        kw = dict(zip(keys, combo))
        t = as_R(fn(**kw))
        a, c = both(t)
        res.append({**kw, "train_n": a["n"], "train_avg": a["avg"], "train_t": a["t"], "test_n": c["n"],
                    "test_avg": c["avg"], "test_t": c["t"]})
    res = pd.DataFrame(res); res.to_csv(f"results/btc_grid_{label}.csv", index=False)
    g, _ = grid_report(res, keys, min_n_train=40)
    lines.append(f"GRID {label}: {g}"); print(lines[-1], flush=True)

gridrun(lambda look, k, trend, tmax: sfp(b4, look, k, trend, tmax),
        [[10, 20, 30, 50], [1.5, 2, 2.5, 3], ["live", "ema", "none"], [30, 60, 100]], ["look", "k", "trend", "tmax"], "SFP")
gridrun(lambda vm, body, k, trend: vol(b4, vm, body, k, trend),
        [[1.5, 2, 2.5, 3], [0.5, 0.8, 1.0], [2, 2.5, 3], ["live", "ema", "none"]], ["vm", "body", "k", "trend"], "VOL")
gridrun(lambda tf, n, kk, sl, trend, tmax: bb(B[tf], tf, n, kk, sl, trend, tmax, entry="market"),
        [[60, 120, 240], [20, 30, 50], [2.0, 2.5, 3.0], [1.0, 1.5, 2.0], [True, False], [50, 100]],
        ["tf", "n", "kk", "sl", "trend", "tmax"], "BB")

pd.DataFrame(rows).to_csv("results/btc_trend_summary.csv", index=False)
open("results/btc_trend_out.txt", "w").write("\n".join(lines) + "\n")
