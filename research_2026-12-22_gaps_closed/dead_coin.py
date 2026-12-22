"""Dead-coin rule for the deep wick catcher (PREREG.md, A).
Usage: python dead_coin.py DAILY.parquet CACHE_DIR design|test"""
import io, os, sys, zipfile, numpy as np, pandas as pd
from urllib.parse import quote
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from numba import njit
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H_, H_ + '/../research_2026-12-22_gap_review', H_ + '/../research_2026-12-20_gaps_and_wick/deep/wick_search']
from collapse_scan import get, K, V
from wick_outside_coins import RANDOM30, DEAD
from engine import NEW, OLD
DAY = 86400
# name: (look-back s, max drop) price filter | (loss bp, pause s) after a closed trade | max buys per 24 h
F = {'none': (0, 0, 0, 0, 0), 'D24-30': (DAY, .3, 0, 0, 0), 'D24-50': (DAY, .5, 0, 0, 0), 'D7-50': (7 * DAY, .5, 0, 0, 0), 'D7-70': (7 * DAY, .7, 0, 0, 0),
     'P10-7': (0, 0, 1000, 7 * DAY, 0), 'P10-30': (0, 0, 1000, 30 * DAY, 0), 'P20-X': (0, 0, 2000, 10**10, 0), 'N3': (0, 0, 0, 0, 3)}

@njit(cache=True)
def sim(t, H, L, C, W, drop, loss, pause, nmax, t0, t1, h=120, x=0.04, thr=1e-4, tk=6.0, mk=1.0):
    """engine.py rule (lag 1, 4%, 120 min, target = close before the drop) plus the filters."""
    n = len(C); out = []; dq = np.zeros(n, np.int64); a = b = 0; p = 0; until = 0; fills = [0]; fills.clear(); i = 1
    while i < n - h - 1:
        while W and p < i:                                        # highest close of the past W seconds, up to bar i-1
            while b > a and C[dq[b - 1]] <= C[p]: b -= 1
            dq[b] = p; b += 1; p += 1
        while W and b > a + 1 and t[dq[a]] < t[i] - W: a += 1
        if t[i] < t0 or t[i] - t[i - 1] > 660 or t[i] < until: i += 1; continue
        if t[i] >= t1: break
        if W and C[i - 1] <= C[dq[a]] * (1 - drop): i += 1; continue
        if nmax and len(fills) >= nmax and fills[-nmax] > t[i] - 86400: i += 1; continue
        ref = C[i - 1]; lim = ref * (1 - x)
        if L[i] > lim * (1 - thr): i += 1; continue
        j = i + h; net = (C[j] / lim - 1) * 1e4 - mk - tk; w = L[i] / lim - 1
        for k in range(i + 1, i + h + 1):
            w = min(w, L[k] / lim - 1)
            if H[k] >= ref * (1 + thr): j = k; net = (ref / lim - 1) * 1e4 - 2 * mk; break
        out.append((t[i], t[j], net, w * 100)); fills.append(t[i])
        if loss and net <= -loss: until = t[j] + pause
        i = j + 1
    return out

def load(s, a, b):
    def one(m):
        r = get(V + quote(f'{K}{s}USDT/1m/{s}USDT-1m-{m}.zip'))
        if r is None: return None
        z = zipfile.ZipFile(io.BytesIO(r)); q = z.read(z.namelist()[0])
        return pd.read_csv(io.BytesIO(q), header=0 if q[:1] == b'o' else None, usecols=range(6)).to_numpy(float)
    with ThreadPoolExecutor(12) as ex: R = [r for r in ex.map(one, pd.period_range(a, b, freq='M').astype(str)) if r is not None]
    if not R: return None
    x = np.concatenate(R); x = x[np.argsort(x[:, 0], kind='stable')]; x = x[np.r_[True, np.diff(x[:, 0]) > 0]]; x = x[x[:, 5] > 0]
    return (x[:, 0] // 1000).astype(np.int64), x[:, 2].copy(), x[:, 3].copy(), x[:, 4].copy()

def coin(job):
    g, s, t0, t1, out = job; f = f'{out}/{g}_{s}.csv'
    if not os.path.exists(f):
        c = ['f', 't', 'x', 'net', 'mae']; o = []
        d = load(s, pd.Timestamp(t0 - 8 * DAY, unit='s'), pd.Timestamp(t1 - 1, unit='s'))
        if d and len(d[0]): o = [(n, *r) for n, p in F.items() for r in sim(*d, float(p[0]) and int(p[0]), p[1], p[2], p[3], p[4], t0, t1)]
        pd.DataFrame(o, columns=c).assign(coin=s, group=g).to_csv(f, index=False)
    return pd.read_csv(f)

ts = lambda x: int(pd.Timestamp(x).timestamp())
def cap(D, K_=2, n=100):
    r = []
    for q in range(n):
        op, k = [], []
        for i in np.lexsort((np.random.default_rng(q).random(len(D)), D.t.values)):
            op = [x for x in op if x >= D.t.values[i]]
            if len(op) < K_: op.append(D.x.values[i]); k.append(i)
        c = np.r_[0, np.cumsum(D.net.values[k] / 10)]; r.append((len(k), c[-1], (c - np.maximum.accumulate(c)).min()))
    return np.mean(r, axis=0)
def table(D, names, c=False):
    b = D[D.f == 'none'].net.sum() / 10; r = []
    for f in names:
        d = D[D.f == f]; e = d.net / 10
        r.append(dict(filter=f, trades=len(d), avg_bp=d.net.mean(), win=(d.net > 0).mean() * 100, worst_closed=d.net.min() / 100, worst_open=d.mae.min(), total=e.sum(), vs_none=e.sum() / b * 100,
                      coins_losing=(d.groupby('coin').net.sum() < 0).sum(), worst_coin=d.groupby('coin').net.sum().min() / 10, **(dict(zip(('cap2_n', 'cap2_total', 'cap2_dd'), cap(d))) if c else {})))
    print(pd.DataFrame(r).round(1).to_string(index=False))
def collapses(f):
    d = pd.read_parquet(f); o = []
    for s, g in d.groupby('s'):
        g = g[g.v > 0]; c = g.c.values; day = g.t.values // 1000 // DAY
        for i in range(1, len(c)):
            p = c[max(0, i - 7):i][day[max(0, i - 7):i] >= day[i] - 7]
            if len(p) and c[i] <= .3 * p.max(): o.append((s, int(day[i]) * DAY, c[i] / p.max() - 1)); break
    return pd.DataFrame(o, columns=['s', 'day', 'drop']), d

if __name__ == '__main__':
    f, out, mode = sys.argv[1:4]; os.makedirs(out, exist_ok=True); T0, T1 = ts('2023-01-01'), ts('2026-12-01')
    if mode == 'design':
        J = [('crash', s, ts(m[2]), ts(pd.Timestamp(m[2]) + pd.offsets.MonthBegin(1)), out) for s, m in DEAD.items()] + [('rand30', s, T0, T1, out) for s in RANDOM30]
    else:
        E, d = collapses(f); dec = set(d[(d.t >= ts('2022-12-01') * 1e3) & (d.t < ts('2023-01-01') * 1e3)].s)
        E['date'] = pd.to_datetime(E.day, unit='s').dt.date; print(len(d.s.unique()), 'coins scanned;', len(E), 'collapses; by year', pd.to_datetime(E.day, unit='s').dt.year.value_counts().sort_index().to_dict())
        E = E[~E.s.isin(list(DEAD))]; E.to_csv(H_ + '/collapses.csv', index=False)
        N = sorted(dec - set(OLD) - set(NEW) - set(RANDOM30) - set(DEAD)); print(len(N), 'other normal coins')
        J = [('collapse', r.s, r.day - 7 * DAY, min(r.day + 31 * DAY, T1), out) for r in E.itertuples()] + [('normal', s, T0, T1, out) for s in N] + [('study16', s, T0, T1, out) for s in NEW if s != 'MATIC']
    with ProcessPoolExecutor(4) as ex: R = [r for r in ex.map(coin, J) if len(r)]
    D = pd.concat(R, ignore_index=True); D.groupby(['group', 'f', 'coin']).net.agg(['size', 'sum', 'min']).round(1).reset_index().to_csv(f'{H_}/dead_coin_{mode}_by_coin.csv', index=False)
    for g in D.group.unique():
        print('\n==', g, D[D.group == g].coin.nunique(), 'coins with trades'); table(D[D.group == g], ['none', sys.argv[4]] if mode == 'test' else list(F), g != 'crash')
