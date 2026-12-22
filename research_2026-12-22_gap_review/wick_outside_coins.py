"""Deep wick rule (4% below the last 1m close, sell at that close, else after 120 min) on coins left out of the study.
Binance USD-M 1-minute bars, $1,000 a trade, one position per coin; rule code from deep/wick_search/engine.py.
1. Collapsed coins: LUNA, FTT, SRM (no cap on open trades).  2. 30 coins drawn at random (seed 1) from the 130 other
USDT perps trading in Dec 2022, 2023 to Nov 2026.   Usage: python wick_outside_coins.py CACHE_DIR"""
import io, os, sys, time, zipfile, urllib.request, urllib.error
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../research_2026-12-20_gaps_and_wick/deep/wick_search'))
from engine import trades, ct, T23
RULE = (1, ('pct', 4), 120, 1.0)
RANDOM30 = ('1000LUNC 1INCH ARPA AUDIO AXS C98 CHR CTK FLM FLOW GRT HBAR ICP IMX INJ IOTA LPT LUNA2 NKN OP QTUM ROSE RSR RVN '
            'SC SPELL TLM XMR XTZ ZRX').split()
MONTHS = [f'{y}-{m:02d}' for y in range(2020, 2027) for m in range(1, 13) if f'{y}-{m:02d}' <= '2026-11']
DEAD = {'LUNA': ('2021-01', '2022-05', '2022-05'), 'FTT': ('2022-04', '2022-12', '2022-11'), 'SRM': ('2020-09', '2022-12', '2022-11')}

def raw(a):
    u = 'https://data.binance.vision/data/futures/um/monthly/klines/%sUSDT/1m/%sUSDT-1m-%s.zip' % (a[0], a[0], a[1])
    for k in range(5):
        try: return urllib.request.urlopen(u, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(1 + k)
        except Exception: time.sleep(1 + k)
    raise RuntimeError(u)

def parse(r):
    z = zipfile.ZipFile(io.BytesIO(r)); t = z.read(z.namelist()[0])
    return pd.read_csv(io.BytesIO(t), header=0 if t[:1] == b'o' else None, usecols=range(6)).to_numpy(float)

def coin(job):
    s, a, b, t0, out = job; f = f'{out}/{s}_{a}_{b}.csv'
    if not os.path.exists(f):
        with ThreadPoolExecutor(12) as ex: R = [r for r in ex.map(raw, [(s, m) for m in MONTHS if a <= m <= b]) if r]
        x = np.concatenate([parse(r) for r in R]); x = x[np.argsort(x[:, 0], kind='stable')]
        x = x[np.r_[True, np.diff(x[:, 0]) > 0]]; x = x[x[:, 5] > 0]
        B = {s: dict(t=(x[:, 0] // 1000).astype(np.int64), o=x[:, 1], h=x[:, 2], l=x[:, 3], c=x[:, 4], sd=np.full(len(x), np.nan))}
        trades(B, [s], RULE, t0=t0).to_csv(f, index=False)
    return pd.read_csv(f)

def rep(n, d):
    m, t = ct(d.net, d.day)
    print(f'{n:24} n {len(d):5} avg {m:+7.1f}bp t {t:+.2f} win {(d.net > 0).mean():.0%} worst closed {d.net.min()/100:+.1f}% '
          f'worst open {d.mae.min():+.1f}% total ${d.net.sum()/10:+,.0f}')

def cap(D, K, n=100):
    """first fill first, same-minute ties in random order, mean of n orders"""
    T, X, N, r = D.t.values, D.x.values, D.net.values, []
    for q in range(n):
        o = np.lexsort((np.random.default_rng(q).random(len(D)), T)); op, k = [], []
        for i in o:
            op = [x for x in op if x >= T[i]]
            if len(op) < K: op.append(X[i]); k.append(i)
        c = np.r_[0, np.cumsum(N[k] / 10)]
        r.append((len(k), N[k].mean(), c[-1], (c - np.maximum.accumulate(c)).min()))
    r = np.mean(r, axis=0); print(f'max {K} open: {r[0]:.0f} trades, avg {r[1]:+.0f}bp, total ${r[2]:+,.0f}, closed drawdown ${r[3]:,.0f}')

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    jobs = [(s, a, b, 0, out) for s, (a, b, _) in DEAD.items()] + [(s, '2022-12', '2026-11', T23, out) for s in RANDOM30]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(coin, jobs))
    print('Collapsed coins, no cap')
    for (s, (_, _, m)), d in zip(DEAD.items(), R):
        rep(s + ' all dates', d); rep(f'{s} {m}', d[pd.to_datetime(d.t, unit='s').dt.strftime('%Y-%m') == m])
    L = [d for d in R[3:] if len(d)]; D = pd.concat(L)
    print(f'\nRandom 30 coins, 2023 to Nov 2026 ({len(L)} traded, {sum(d.net.mean() > 0 for d in L)} with a positive average)')
    rep('all', D)
    for y, g in D.groupby('year'): rep(str(y), g)
    o = pd.to_datetime(D.t, unit='s').dt.strftime('%Y-%m-%d').isin(['2025-10-10', '2025-10-11'])
    rep('10-11 Oct 2025', D[o]); rep('without 10-11 Oct 2025', D[~o]); cap(D, 2); cap(D, 5)
