"""T3 with other funds and IBS with Friday trades (PREREG.md, C and D). Yahoo daily bars, downloaded at run time."""
import itertools, json, time, urllib.request, numpy as np, pandas as pd
def y(t):
    u = f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2=1796000000&interval=1d&events=div,split'
    for k in range(4):
        try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60))['chart']['result'][0]; break
        except Exception: time.sleep(3)
    q = d['indicators']['quote'][0]; i = pd.to_datetime(d['timestamp'], unit='s', utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    f = pd.DataFrame(dict(high=q['high'], low=q['low'], close=q['close'], adj=d['indicators']['adjclose'][0]['adjclose']), i).dropna(); return f[~f.index.duplicated()][:'2026-11-30']
N = 'QQQ SPY IWM EFA EEM TLT IEF GLD DBC VNQ'.split(); D = {t: y(t) for t in N}
P = pd.concat({t: D[t].adj for t in N}, axis=1, sort=True).dropna(); R = P.pct_change().fillna(0); print('common history', P.index[0].date(), P.index[-1].date())
m = P.resample('ME').last(); on = (m / m.shift(12) - 1 > 0).astype(float).reindex(P.index, method='ffill').shift(2).fillna(0)
W = on.copy(); W.loc[W.index < m.index[12]] = 0.0
def leg(t): return W[t] * R[t] - W[t].diff().abs().fillna(0) * 0.0017
L = pd.concat({t: leg(t) for t in N}, axis=1)[P.index[P.index > m.index[12]][0]:]
def st(r):
    e = (1 + r).cumprod(); return r.mean() / r.std() * 252 ** .5, (e.iloc[-1] ** (252 / len(r)) - 1) * 100, (e / e.cummax() - 1).min() * 100
H = (('to 2015', slice(None, '2015-12-31')), ('2016-26', slice('2016-01-01', None)))
A = pd.DataFrame({'/'.join(c): {(h, k): v for h, s in H for k, v in zip(('Sharpe', '%/yr', 'DD%'), st(L[list(c)][s].mean(axis=1)))} for c in itertools.combinations(N, 3)}).T
rk = {h: A[(h, 'Sharpe')].rank(ascending=False).astype(int) for h, _ in H}
print('\nT3 rule, sets of three funds; rank of 120 by Sharpe')
for c in ('QQQ/TLT/GLD', 'SPY/TLT/GLD', 'EFA/TLT/GLD', 'EEM/IEF/DBC', 'SPY/IEF/DBC', 'SPY/IEF/GLD', 'QQQ/IEF/GLD'):
    print(f'{c:14}', ' | '.join(f'{h}: Sharpe {A.loc[c,(h,"Sharpe")]:.2f} {A.loc[c,(h,"%/yr")]:.1f}%/yr DD {A.loc[c,(h,"DD%")]:.0f}% rank {rk[h][c]}' for h, _ in H))
for h, s in H: print(h, 'median set Sharpe', round(A[(h, 'Sharpe')].median(), 2), 'worst', round(A[(h, 'Sharpe')].min(), 2), '| all ten: Sharpe %.2f, %.1f%%/yr, DD %.0f%%' % st(L[s].mean(axis=1)))
print('rank agreement between halves (Spearman)', round(rk['to 2015'].corr(rk['2016-26']), 2))

print('\nIBS app rule on QQQ daily closes, CFD costs (0.02% slippage, 6.5%/yr financing, 0.01% spread, 0.5% FX on P&L), GBP 2,000 a trade')
d = D['QQQ']['1999-03-15':]; c = d.close; ibs = (c - d.low) / (d.high - d.low).replace(0, np.nan)
g = c.diff(); au, ad = g.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-g).clip(lower=0).ewm(alpha=.5, adjust=False).mean(); rsi = 100 - 100 / (1 + au / ad)
sig = (((ibs < .3) & (ibs.shift() < .3)) | (ibs < .1) | (rsi < 10)).to_numpy(); fri = d.index.dayofweek == 4
def run(allow):
    o, i, n, p = [], 5, len(d), c.to_numpy(); can = sig & (allow | ~fri)
    while i < n - 1:
        if not can[i]: i += 1; continue
        j = i + 1
        while j < n - 1 and can[j]: j += 1
        x = p[j] / p[i] - 1; nt = (d.index[j] - d.index[i]).days; o.append((d.index[j], x - .0003 - .065 * nt / 365 - .005 * abs(x))); i = j
    return pd.Series(dict(o))
S = {'no Fridays (app)': run(False), 'Fridays allowed': run(True)}
for a, z in (('1999', '2005'), ('2006', '2012'), ('2013', '2017'), ('2018', '2022'), ('2023', '2026')):
    yrs = (min(pd.Timestamp(z + '-12-31'), d.index[-1]) - max(pd.Timestamp(a + '-01-01'), d.index[0])).days / 365.25; o = f'{a}-{z}: '
    for k, t in S.items():
        x = t[a:z]; e = x.cumsum(); o += f'{k}: {len(x)/yrs:.0f}/yr, {x.mean()*100:+.2f}% t {x.mean()/x.std()*len(x)**.5:.1f}, GBP {x.sum()*2000/yrs:.0f}/yr, DD {(e-e.cummax().clip(lower=0)).min()*2000:.0f}  |  '
    print(o)
