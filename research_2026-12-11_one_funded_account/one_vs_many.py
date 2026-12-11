"""One Lucid Flex 50K account with a mix of NQ intraday strategies vs one account per strategy.
Uses saved daily $ streams per 1 MNQ (costs included) and the repo's flex_timeline model.
Pick on 2018-22 (median net/yr over quarterly starts), report 2023-26 and 2013-17 untouched."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'research_2026-12-09_event_fade_vol_breakout'
OUT = HERE / 'results'
os.chdir(SRC); sys.path.insert(0, str(SRC))
import numpy as np, pandas as pd, itertools, sys, os
src = open('funded_vs_own.py', encoding='utf-8').read()
ns = {'np': np}; exec(src[src.index('FEE, TGT'):src.index("P('=== Lucid Flex")], ns); flex = ns['flex_timeline']
S = pd.read_csv('results/streams.csv', index_col=0, parse_dates=True)[['MethodE', 'EventFade', 'ORB15']]
V = pd.read_csv('results/vb_streams.csv', index_col=0, parse_dates=True)['Branch, entries to 10:30'].rename('VB')
D = S.join(V, how='outer').fillna(0.0); D = D[D.index.dayofweek < 5].loc['2013-07':'2026-11-13']
names = list(D.columns)
periods = {'2013-17': ('2013-07', '2017-12'), '2018-22': ('2018-01', '2022-12'), '2023-26': ('2023-01', '2026-11-13')}

def score(v, idx, qe, qf):
    """median and worst net $/yr over quarterly start dates, each run to the end of the period"""
    starts = [i for i, d in enumerate(idx) if d.month in (1, 4, 7, 10) and (i == 0 or idx[i - 1].month != d.month)]
    starts = [s for s in starts if len(idx) - s > 250]
    r = []
    for s in starts:
        c, _ = flex(v[s:], qe, qf); r.append(c.sum() / ((len(idx) - s) / 252))
    return np.median(r), np.min(r)

def evalp(w, qe, qf, per):
    a, b = periods[per]; X = D.loc[a:b]; v = (X.to_numpy() * np.array(w)).sum(1)
    return score(v, X.index, qe, qf)

rows = []
for w in itertools.product((0, 1, 2, 3), repeat=len(names)):
    if sum(w) == 0: continue
    for qe, qf in ((1, 1), (2, 1)):
        m, lo = evalp(w, qe, qf, '2018-22'); rows.append((w, qe, qf, m, lo))
R = pd.DataFrame(rows, columns=['w', 'qe', 'qf', 'train_med', 'train_worst'])
R['n'] = R.w.apply(lambda w: sum(x > 0 for x in w))
lab = lambda w, qe, qf: ' + '.join(f"{n} {x*qe}/{x*qf}" for n, x in zip(names, w) if x) + '  (eval/funded MNQ)'
print('ONE ACCOUNT: best mix by number of strategies (picked on 2018-22), then untouched periods. Net $/yr, median [worst] quarterly start')
for n in range(1, len(names) + 1):
    top = R[R.n == n].sort_values('train_med', ascending=False).head(3)
    for _, r in top.iterrows():
        res = {p: evalp(r.w, r.qe, r.qf, p) for p in ('2013-17', '2023-26')}
        print(f"  {lab(r.w, r.qe, r.qf):55s} 2018-22 {r.train_med:7,.0f} [{r.train_worst:7,.0f}] | 2023-26 {res['2023-26'][0]:7,.0f} [{res['2023-26'][1]:7,.0f}] | 2013-17 {res['2013-17'][0]:7,.0f} [{res['2013-17'][1]:7,.0f}]")
print('\nSINGLE STRATEGY, every size (one account):')
for i, nm in enumerate(names):
    for x in (1, 2, 3):
        w = [0] * len(names); w[i] = x
        for qe, qf in ((1, 1), (2, 1)):
            res = {p: evalp(w, qe, qf, p) for p in periods}
            print(f"  {lab(w, qe, qf):40s} " + ' | '.join(f"{p} {res[p][0]:7,.0f} [{res[p][1]:7,.0f}]" for p in periods))
print('\nSEPARATE ACCOUNTS, each at its 2018-22-best single size, cash summed:')
best = {}
for i, nm in enumerate(names):
    sub = R[(R.n == 1) & R.w.apply(lambda w: w[i] > 0)].sort_values('train_med', ascending=False).iloc[0]
    best[nm] = (sub.w[i] * sub.qe, sub.w[i] * sub.qf)
print('  sizes:', best)
for combo in [('MethodE',), ('MethodE', 'VB'), ('MethodE', 'EventFade'), ('MethodE', 'VB', 'EventFade'), ('MethodE', 'VB', 'EventFade', 'ORB15')]:
    out = []
    for p in periods:
        a, b = periods[p]; X = D.loc[a:b]
        cash = sum(flex(X[s].to_numpy(), *best[s])[0] for s in combo)
        c = pd.Series(cash, X.index); C = c.cumsum()
        yrs = len(X) / 252; m = c.resample('ME').sum()
        out.append(f"{p} {C.iloc[-1]/yrs:7,.0f}/yr, worst cash dip {(C - C.cummax()).min():7,.0f}, months paid {(m > 0).mean():.0%}")
    print(f"  {' + '.join(combo):35s} " + ' | '.join(out))
