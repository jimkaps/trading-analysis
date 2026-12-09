"""Dense parameter grids for every indicator family and for trend-filter x timing-signal combinations,
NQ, ES, gold, BTC on 1h / 4h / daily bars; long-short and long-only. Split 2018-22 (choose) / 2023-26 (unseen).
Families and grids:
  MA cross     EMA/SMA, fast {3,5,8,10,13,15,20,25,30,40,50,60} x slow {20,30,40,50,60,80,100,120,150,200,250,300}
  Price vs MA  EMA/SMA, n {5,8,10,13,15,20,25,30,40,50,60,80,100,120,150,175,200,225,250,300}
  MACD         fast {5,8,12,16} x slow {17,21,26,35,50} x signal {5,9,12}, vs signal line or vs zero
  RSI momentum n {3,5,7,9,11,14,18,21,25,30} x band {0,5,10} (long above 50+band, short below 50-band, else hold)
  RSI reversion n {2,3,4,5,7,14} x entry {5,10,15,20,25,30} x exit {40,50,60,70}
  Stochastic   k {5,9,14,21} x entry {10,15,20,25,30} x exit {40,50,60}
  Bollinger reversion n {10,15,20,30,50} x k {1.5,2,2.5,3} x exit {mid, opposite band}
  Donchian     entry {10,15,20,30,40,55,80,100} x exit {5,10,15,20,30,40} (exit < entry)
  Keltner      EMA {10,20,30,50} x k {1,1.5,2,2.5,3}, out at the EMA
  Supertrend   ATR {5,7,10,14,20} x mult {1.5,2,2.5,3,3.5,4,5}
  Ichimoku     (9,26,52) (7,22,44) (12,30,60) (20,60,120) x {cloud only, cloud + tenkan/kijun}
  ADX + EMA    EMA {20,50,100,200} x ADX threshold {15,20,25,30,35}
  T x E combos trend EMA/SMA {20,50,100,150,200} x timing {RSI rev n{2,3,5} x entry{5,10,20}, Stoch k{9,14} x {10,20},
               BB 20 x {1.5,2,2.5}, Donchian {10/5,20/10,40/20}, EMA cross {5/20,10/30,20/50}}
Picks per market x timeframe x family x mode: (a) best training Sharpe, (b) best plateau = median training Sharpe of
the setting and its grid neighbours. Grid luck ("reality check"): the whole grid re-run on 10 random circular shifts
of all positions (one shift per draw for the grid) -> distribution of the BEST training Sharpe a grid finds by chance.
Costs as ind_suite.py. Usage: python grid_ind.py MKT"""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from numba import njit
from ind_suite import load_m, resample, ema, sma, atr, rsi, supertrend, adx, COST
from common import TRAIN, TEST

@njit(cache=True)
def hold_nb(el, xl, es, xs):
    p = np.zeros(len(el)); cur = 0
    for i in range(len(el)):
        if cur == 1 and xl[i]: cur = 0
        elif cur == -1 and xs[i]: cur = 0
        if cur == 0:
            if el[i]: cur = 1
            elif es[i]: cur = -1
        p[i] = cur
    return p
def H(a, b, c, d): return hold_nb(*(np.asarray(x.fillna(False), bool) for x in (a, b, c, d)))
def sg(x): return np.nan_to_num(np.sign(np.asarray(x, float)))

def grid(b):
    """yield family, params dict, param-index tuple, position (long-short, numpy)"""
    c = b.close; hi, lo = b.high, b.low
    cache_ma = {}
    def MA(t, n):
        k = (t, n)
        if k not in cache_ma: cache_ma[k] = (ema if t == "EMA" else sma)(c, n)
        return cache_ma[k]
    F = [3, 5, 8, 10, 13, 15, 20, 25, 30, 40, 50, 60]; S = [20, 30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 300]
    for t in ("EMA", "SMA"):
        for i, f in enumerate(F):
            for j, s in enumerate(S):
                if f < s: yield f"MA cross {t}", dict(fast=f, slow=s), (i, j), sg(MA(t, f) - MA(t, s))
    N = [5, 8, 10, 13, 15, 20, 25, 30, 40, 50, 60, 80, 100, 120, 150, 175, 200, 225, 250, 300]
    for t in ("EMA", "SMA"):
        for i, n in enumerate(N): yield f"Price vs {t}", dict(n=n), (i,), sg(c - MA(t, n))
    for (i, f), (j, s), (k, g) in itertools.product(enumerate([5, 8, 12, 16]), enumerate([17, 21, 26, 35, 50]), enumerate([5, 9, 12])):
        if f >= s: continue
        m = ema(c, f) - ema(c, s); sl = ema(m, g)
        yield "MACD signal", dict(fast=f, slow=s, sig=g), (i, j, k), sg(m - sl)
        if k == 0: yield "MACD zero", dict(fast=f, slow=s), (i, j), sg(m)
    R = {}
    for i, n in enumerate([2, 3, 4, 5, 7, 9, 11, 14, 18, 21, 25, 30]): R[n] = rsi(c, n)
    for (i, n), (j, bd) in itertools.product(enumerate([3, 5, 7, 9, 11, 14, 18, 21, 25, 30]), enumerate([0, 5, 10])):
        r = R[n]; yield "RSI momentum", dict(n=n, band=bd), (i, j), H(r > 50 + bd, r < 50 - bd if bd else r < 50, r < 50 - bd, r > 50 + bd if bd else r > 50) if bd else sg(r - 50)
    for (i, n), (j, en), (k, ex) in itertools.product(enumerate([2, 3, 4, 5, 7, 14]), enumerate([5, 10, 15, 20, 25, 30]), enumerate([40, 50, 60, 70])):
        r = R[n]; yield "RSI reversion", dict(n=n, entry=en, exit=ex), (i, j, k), H(r < en, r > ex, r > 100 - en, r < 100 - ex)
    for (i, kk), (j, en), (k, ex) in itertools.product(enumerate([5, 9, 14, 21]), enumerate([10, 15, 20, 25, 30]), enumerate([40, 50, 60])):
        st = (100 * (c - lo.rolling(kk).min()) / (hi.rolling(kk).max() - lo.rolling(kk).min())).rolling(3).mean()
        yield "Stochastic", dict(k=kk, entry=en, exit=ex), (i, j, k), H(st < en, st > ex, st > 100 - en, st < 100 - ex)
    for (i, n), (j, kk), (k, ex) in itertools.product(enumerate([10, 15, 20, 30, 50]), enumerate([1.5, 2, 2.5, 3]), enumerate(["mid", "opposite"])):
        mid = sma(c, n); sd = c.rolling(n).std(ddof=0); up, dn = mid + kk * sd, mid - kk * sd
        yield "Bollinger reversion", dict(n=n, k=kk, exit=ex), (i, j, k), (H(c < dn, c > mid, c > up, c < mid) if ex == "mid" else H(c < dn, c > up, c > up, c < dn))
    EN = [10, 15, 20, 30, 40, 55, 80, 100]; EX = [5, 10, 15, 20, 30, 40]
    for (i, en), (j, ex) in itertools.product(enumerate(EN), enumerate(EX)):
        if ex >= en: continue
        yield "Donchian", dict(entry=en, exit=ex), (i, j), H(c > hi.rolling(en).max().shift(), c < lo.rolling(ex).min().shift(), c < lo.rolling(en).min().shift(), c > hi.rolling(ex).max().shift())
    a14 = atr(b)
    for (i, n), (j, kk) in itertools.product(enumerate([10, 20, 30, 50]), enumerate([1, 1.5, 2, 2.5, 3])):
        e = ema(c, n); yield "Keltner", dict(ema=n, k=kk), (i, j), H(c > e + kk * a14, c < e, c < e - kk * a14, c > e)
    for (i, n), (j, kk) in itertools.product(enumerate([5, 7, 10, 14, 20]), enumerate([1.5, 2, 2.5, 3, 3.5, 4, 5])):
        yield "Supertrend", dict(atr=n, mult=kk), (i, j), np.asarray(supertrend(b, n, kk), float)
    for i, (a_, b_, s_) in enumerate([(7, 22, 44), (9, 26, 52), (12, 30, 60), (20, 60, 120)]):
        tk = (hi.rolling(a_).max() + lo.rolling(a_).min()) / 2; kj = (hi.rolling(b_).max() + lo.rolling(b_).min()) / 2
        sa = ((tk + kj) / 2).shift(b_); sb = ((hi.rolling(s_).max() + lo.rolling(s_).min()) / 2).shift(b_)
        top, bot = np.maximum(sa, sb), np.minimum(sa, sb)
        yield "Ichimoku", dict(set=f"{a_}/{b_}/{s_}", tk=0), (i, 0), np.where(c > top, 1, np.where(c < bot, -1, 0)).astype(float)
        yield "Ichimoku", dict(set=f"{a_}/{b_}/{s_}", tk=1), (i, 1), np.where((c > top) & (tk > kj), 1, np.where((c < bot) & (tk < kj), -1, 0)).astype(float)
    ad = adx(b)
    for (i, n), (j, th) in itertools.product(enumerate([20, 50, 100, 200]), enumerate([15, 20, 25, 30, 35])):
        yield "ADX + EMA", dict(ema=n, adx=th), (i, j), sg(c - MA("EMA", n)) * np.asarray(ad > th, float)
    # T x E with parameters
    E = {}
    for (n, en) in itertools.product([2, 3, 5], [5, 10, 20]):
        r = R[n]; E[f"RSI{n}<{en}"] = H(r < en, r > 50, r > 100 - en, r < 50)
    for kk, en in itertools.product([9, 14], [10, 20]):
        st = (100 * (c - lo.rolling(kk).min()) / (hi.rolling(kk).max() - lo.rolling(kk).min())).rolling(3).mean()
        E[f"Stoch{kk}<{en}"] = H(st < en, st > 50, st > 100 - en, st < 50)
    for kk in (1.5, 2, 2.5):
        mid = sma(c, 20); sd = c.rolling(20).std(ddof=0); E[f"BB20 {kk}"] = H(c < mid - kk * sd, c > mid, c > mid + kk * sd, c < mid)
    for en, ex in ((10, 5), (20, 10), (40, 20)):
        E[f"Donch{en}/{ex}"] = H(c > hi.rolling(en).max().shift(), c < lo.rolling(ex).min().shift(), c < lo.rolling(en).min().shift(), c > hi.rolling(ex).max().shift())
    for f, s in ((5, 20), (10, 30), (20, 50)): E[f"EMA{f}/{s}"] = sg(MA("EMA", f) - MA("EMA", s))
    for (i, t), (j, n), (k, en) in itertools.product(enumerate(["EMA", "SMA"]), enumerate([20, 50, 100, 150, 200]), enumerate(E)):
        tr = sg(c - MA(t, n)); e = E[en]
        yield "T x E", dict(trend=f"{t}{n}", timing=en), (i, j, k), np.where(np.sign(e) == tr, e, 0.0)

def run(mk):
    m = load_m(mk); out = []; null = []
    for tf in ("1h", "4h", "1D"):
        b = resample(m, tf, mk); b = b[b.index >= "2017-01-01"]
        r = b.close.pct_change().fillna(0).to_numpy()
        fund = 0.000005 * {"1h": 1, "4h": 4, "1D": 24}[tf] if mk == "btc" else 0.0
        idx = b.index.tz_convert(None) if b.index.tz is not None else b.index
        days, day_id = np.unique(idx.normalize(), return_inverse=True); days = pd.DatetimeIndex(days)
        mtr = (days >= TRAIN[0]) & (days < TRAIN[1]); mte = days >= TEST[0]
        ann = 365 if mk == "btc" else 252; cost = COST[mk]
        def sh(p):
            held = np.r_[0, p[:-1]]
            ret = held * r - np.abs(np.diff(np.r_[0, p])) * cost - np.abs(held) * fund
            d = np.bincount(day_id, weights=ret, minlength=len(days))
            res = []
            for mm in (mtr, mte):
                x = d[mm]; s = x.std(); res.append((x.mean() / s * np.sqrt(ann) if s > 0 else np.nan, x.mean() * ann * 100))
            return res
        G = list(grid(b))
        rng = np.random.default_rng(0); shifts = rng.integers(len(r) // 10, len(r) * 9 // 10, 10)
        for fam, prm, ix, p in G:
            p = np.nan_to_num(p)
            for mode in ("long-short", "long-only"):
                pp = p if mode == "long-short" else np.clip(p, 0, None)
                (a, ar), (t_, tr_) = sh(pp)
                row = dict(mkt=mk, tf=tf, family=fam, mode=mode, params=str(prm), ix=ix, train_sh=a, train_ret=ar, test_sh=t_, test_ret=tr_,
                           trades=int((np.diff(np.r_[0, pp]) != 0).sum()))
                # null: best of the shifted grid per draw, stored per config (max taken later)
                row["null_train"] = [sh(np.roll(pp, s))[0][0] for s in shifts]
                out.append(row)
        print(mk, tf, len(G), flush=True)
    return pd.DataFrame(out)

if __name__ == "__main__":
    mk = sys.argv[1]
    D = run(mk)
    D["null_train"] = D.null_train.apply(lambda v: ",".join(f"{x:.4f}" for x in v))
    D.to_csv(f"results/grid_ind_{mk}.csv", index=False)
