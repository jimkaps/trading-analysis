"""Parameter grids for daily-bar patterns (definitions as in dailies.py), split 2018-22 / 2023-26.
  NR-n breakout: n 3-10 x hold {1,2,3,5,10} days (stop orders at the setup day's high/low, stop the other side,
                 both touched on the entry day = entered and stopped)
  Inside-day breakout: hold {1,2,3,5,10}
  Volatility breakout: k 0.1-1.0 step 0.1 x {follow, fade} (fade: sell the buy-stop level / buy the sell-stop level), exit at the close
  N down days -> buy the close: N 2-5 x hold {1,2,3,5,10} x filter {none, close > SMA200}
  N-day breakout close: lookback {5,10,20,55} x hold {1,5,10} x {follow, fade}
Grid luck: setup-based rules -> every setup mask shifted in time by the same random amount (20 draws); volatility
breakout -> random side each day. The best training t over the whole grid in each draw = the best found by chance.
Long-only rules (N down days) are also compared with buying every day with the same hold."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from ind_suite import load_m, resample
from common import TRAIN, TEST, tstat

COST = {"nq": 0.00012, "es": 0.00012, "xau": 0.0002, "btc": 0.0012}
mk = sys.argv[1]
b = resample(load_m(mk), "1D", mk)
if b.index.tz is not None: b.index = b.index.tz_localize(None)
b = b[b.index >= "2017-01-01"]
o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close")); n = len(b); idx = b.index
fund = 0.00012 if mk == "btc" else 0.0; cost = COST[mk]
rng_ = h - l
mtr = (idx >= TRAIN[0]) & (idx < TRAIN[1]); mte = idx >= TEST[0]
SH = np.random.default_rng(7).integers(n // 10, n * 9 // 10, 20); RSD = np.random.default_rng(8).choice([-1.0, 1.0], (20, n))

def stop_break(setup, hold):
    res = np.full(n, np.nan)
    for i in np.where(setup)[0]:
        j = i + 1
        if j + hold - 1 >= n: continue
        H0, L0 = h[i], l[i]; up = h[j] >= H0; dn = l[j] <= L0
        if up and dn: res[j] = -(H0 - L0) / H0 - cost; continue
        if not (up or dn): continue
        side = 1 if up else -1; e = max(o[j], H0) if up else min(o[j], L0); stop = L0 if up else H0; x = c[j + hold - 1]
        for k in range(j + 1, j + hold):
            if (side == 1 and l[k] <= stop) or (side == -1 and h[k] >= stop): x = stop; break
        res[j] = side * (x / e - 1) - cost - fund * hold
    return res * 100
def down_buy(setup, hold):
    fwd = np.r_[c[hold:] / c[:-hold] - 1, [np.nan] * hold]
    return np.where(setup, fwd - cost - fund * hold, np.nan) * 100      # stamped on the setup day (bought at its close)
def nday(sig, hold):
    fwd = np.r_[c[hold:] / c[:-hold] - 1, [np.nan] * hold]
    return np.where(sig != 0, sig * fwd - cost - fund * hold, np.nan) * 100
def tt(x):
    a, b_ = x[mtr], x[mte]; a, b_ = a[~np.isnan(a)], b_[~np.isnan(b_)]
    return len(a), a.mean(), tstat(pd.Series(a)), len(b_), b_.mean(), tstat(pd.Series(b_))

rows = []
def add(fam, prm, ix, f, mask_or_none, null_kind, extra=None):
    x = f(mask_or_none) if mask_or_none is not None else f(None)
    n1, a1, t1, n2, a2, t2 = tt(x)
    nulls = []
    for s, rs in zip(SH, RSD):
        if null_kind == "shift": y = f(np.roll(mask_or_none, s))
        else: y = f(rs)
        yt = y[mtr]; yt = yt[~np.isnan(yt)]; nulls.append(tstat(pd.Series(yt)) if len(yt) > 2 else np.nan)
    r = dict(mkt=mk, family=fam, params=str(prm), ix=ix, train_n=n1, train_avg=a1, train_t=t1, test_n=n2, test_avg=a2, test_t=t2,
             null_train=",".join(f"{v:.3f}" for v in nulls))
    if extra: r.update(extra)
    rows.append(r)

HOLDS = [1, 2, 3, 5, 10]
for (i, nn), (j, hd) in itertools.product(enumerate(range(3, 11)), enumerate(HOLDS)):
    m = rng_ == pd.Series(rng_).rolling(nn).min().to_numpy()
    add("NR-n breakout", dict(n=nn, hold=hd), (i, j), lambda s, hd=hd: stop_break(s, hd), m, "shift")
inside = (h < np.r_[np.nan, h[:-1]]) & (l > np.r_[np.nan, l[:-1]])
for j, hd in enumerate(HOLDS):
    add("Inside-day breakout", dict(hold=hd), (j,), lambda s, hd=hd: stop_break(s, hd), inside, "shift")
for (i, k), (j, mode) in itertools.product(enumerate(np.round(np.arange(0.1, 1.01, 0.1), 1)), enumerate(["follow", "fade"])):
    bu = o + k * np.r_[np.nan, rng_[:-1]]; bd = o - k * np.r_[np.nan, rng_[:-1]]
    up, dn = h >= bu, l <= bd
    gross = np.where(up & dn, np.nan, np.where(up, c / bu - 1, np.where(dn, 1 - c / bd, np.nan)))
    both = up & dn
    def f(rs, gross=gross, both=both, bu=bu, bd=bd, mode=mode):
        sgn = 1.0 if mode == "follow" else -1.0
        g = sgn * gross if rs is None else rs * gross
        res = np.where(both, -(bu - bd) / bu, g) - cost      # both levels hit: worst case
        return res * 100
    add("Volatility breakout", dict(k=k, mode=mode), (i, j), f, None, "side")
sma200 = pd.Series(c).rolling(200).mean().to_numpy()
for (i, N), (j, hd), (k, flt) in itertools.product(enumerate([2, 3, 4, 5]), enumerate(HOLDS), enumerate(["none", "SMA200"])):
    m = np.ones(n, bool)
    for q in range(N): m &= np.r_[[False] * (q + 1), c[q + 1:] < c[q:-1]] if q == 0 else np.r_[[False] * (q + 1), c[1:n - q] < c[:n - q - 1]]
    if flt == "SMA200": m &= c > sma200
    bench = down_buy(np.ones(n, bool), hd)
    add("N down days -> buy", dict(N=N, hold=hd, filter=flt), (i, j, k), lambda s, hd=hd: down_buy(s, hd), m, "shift",
        extra=dict(bench_train=np.nanmean(bench[mtr]), bench_test=np.nanmean(bench[mte])))
for (i, lb), (j, hd), (k, mode) in itertools.product(enumerate([5, 10, 20, 55]), enumerate([1, 5, 10]), enumerate(["follow", "fade"])):
    hh = pd.Series(h).rolling(lb).max().shift().to_numpy(); ll = pd.Series(l).rolling(lb).min().shift().to_numpy()
    sig = np.where(c > hh, 1, np.where(c < ll, -1, 0)) * (1 if mode == "follow" else -1)
    add("N-day breakout close", dict(lookback=lb, hold=hd, mode=mode), (i, j, k), lambda s, sig=sig, hd=hd: nday(s, hd), sig, "shift")
pd.DataFrame(rows).to_csv(f"results/grid_dailies_{mk}.csv", index=False)
print(mk, "done", len(rows))
