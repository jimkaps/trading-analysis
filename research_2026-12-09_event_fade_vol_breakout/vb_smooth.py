"""Smoother funded-account cash: sizing, equity filter, and one Lucid Flex 50K account per strategy (2019 - Nov 2026)."""
import numpy as np, pandas as pd, itertools
src = open('funded_vs_own.py', encoding='utf-8').read()
ns = {'np': np}; exec(src[src.index('FEE, TGT'):src.index("P('=== Lucid Flex")], ns); flex = ns['flex_timeline']
S = pd.read_csv('streams.csv', index_col=0, parse_dates=True)[['EventFade', 'ORB15', 'MethodE']]
V = pd.read_csv('vb_streams.csv', index_col=0, parse_dates=True)
D = S.join(V['Branch, entries to 10:30'].rename('VB'), how='outer').fillna(0.0)
D = D[D.index.dayofweek < 5]
X = D.loc['2019':]
out = []; P = lambda s='': (print(s), out.append(str(s)))

def metrics(cash):
    c = pd.Series(cash, X.index); C = c.cumsum()
    hi = C.cummax(); newhi = C[(C >= hi) & (C > 0)].index
    pts = [X.index[0]] + list(newhi) + [X.index[-1]]
    flat = max((b - a).days for a, b in zip(pts[:-1], pts[1:]))
    m = c.resample('ME').sum()
    r6 = m.rolling(6).sum().dropna(); r3 = m.rolling(3).sum().dropna()
    return dict(net=C.iloc[-1], flat=flat, pos3=(r3 > 0).mean(), pos6=(r6 > 0).mean(), worst6=r6.min(), paymo=(m > 0).mean())

def fmt(k, m):
    return (f"{k:46s} net ${m['net']:>8,.0f} | longest flat {int(m['flat']):>4d} d | 3-mo up {m['pos3']:.0%} | 6-mo up {m['pos6']:.0%} | "
            f"worst 6-mo ${m['worst6']:>7,.0f} | months with cash in {m['paymo']:.0%}")

P('Per 1 MNQ, own money, by year:')
P(X.groupby(X.index.year).sum().round(0).astype(int).to_string())

P('\n=== One account, each strategy, eval/funded sizes ===')
best = {}
for s in X.columns:
    v = X[s].to_numpy(); rows = []
    for qe, qf in itertools.product((1, 2, 3, 4, 6), (1, 2, 3)):
        if qf > qe: continue
        c, k = flex(v, qe, qf); m = metrics(c); m.update(qe=qe, qf=qf, busts=k['funded_busts'], evals=k['evals']); rows.append(m)
    R = pd.DataFrame(rows).sort_values(['pos6', 'net'], ascending=False)
    for _, r in R.head(4).iterrows():
        P(fmt(f"{s} eval {r.qe:.0f}/funded {r.qf:.0f} (evals {r.evals:.0f}, busts {r.busts:.0f})", r))
    best[s] = (int(R.iloc[0].qe), int(R.iloc[0].qf))

P('\n=== VB with an equity-curve filter (trade only when the 1-MNQ VB equity is above its N-day average; else sit out) ===')
eqv = D['VB'].cumsum()
for N in (0, 40, 60, 100, 150, 200):
    on = (eqv > eqv.rolling(N).mean()).shift(1, fill_value=False) if N else pd.Series(True, D.index)
    v = (D['VB'] * on).loc['2019':]
    for qe, qf in ((2, 1), (3, 2)):
        c, k = flex(v.to_numpy(), qe, qf)
        P(fmt(f"VB filter {N or 'none'}, eval {qe}/funded {qf}, own 1 MNQ ${v.sum():,.0f}", metrics(c)))

P('\n=== Several accounts, one per strategy (best sizes above), cash summed ===')
cash = {s: flex(X[s].to_numpy(), *best[s])[0] for s in X.columns}
for combo in [('VB',), ('VB', 'EventFade'), ('VB', 'ORB15'), ('VB', 'MethodE'), ('VB', 'EventFade', 'ORB15'),
              ('VB', 'EventFade', 'MethodE'), ('VB', 'EventFade', 'ORB15', 'MethodE')]:
    P(fmt(' + '.join(combo), metrics(sum(cash[s] for s in combo))))
P('\n  sizes used: ' + ', '.join(f"{s} eval {a}/funded {b}" for s, (a, b) in best.items()))

P('\n=== Two accounts on VB only (second one started 6 months later) ===')
v = X['VB'].to_numpy(); c1 = flex(v, *best['VB'])[0]; c2 = np.zeros_like(c1); c2[126:] = flex(v[126:], *best['VB'])[0]
P(fmt('VB x2 staggered', metrics(c1 + c2)))
open('vb_smooth.txt', 'w', encoding='utf-8').write('\n'.join(out))
pd.to_pickle((best, {k: list(v) for k, v in cash.items()}), 'vb_smooth.pkl')
