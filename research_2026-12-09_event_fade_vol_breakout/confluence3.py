import pickle, numpy as np, pandas as pd
res = pickle.load(open('confluence2_trades.pkl', 'rb'))
ns = {}; exec(open('funded_vs_own.py', encoding='utf-8').read().split("P('=== Lucid Flex")[0], ns)
flex = ns['flex_timeline']
days = pd.bdate_range('2019-01-01', '2026-11-13')
for lab, key in (('base W90', (90, 'wait', 0.0)), ('W60 only', (60, 'wait', 0.0)), ('W60 skip 0.05', (60, 'skip', 0.05)),
                 ('W60 skip 0.10', (60, 'skip', 0.10)), ('W90 skip 0.10', (90, 'skip', 0.10))):
    t = res[key]; t = t[t.entry >= pd.Timestamp('2019', tz='America/New_York')]
    d = t.groupby(t.entry.dt.tz_localize(None).dt.normalize()).usd.sum().reindex(days).fillna(0)
    v = d.to_numpy(); yrs = d.groupby(d.index.year).sum()
    cont = {q: flex(v, *q)[0].sum() for q in ((4, 1), (6, 2))}
    two = []
    for qe, qf in ((6, 2), (4, 1)):
        r = [flex(v[s:s + 504], qe, qf)[0].sum() for s in range(0, len(v) - 504, 5)]
        two.append(np.median(r))
    print(f"{lab:14s} own 1 MNQ ${v.sum():,.0f} | years " + ' '.join(f"{y % 100}:{x:+.0f}" for y, x in yrs.items()) +
          f" | funded 2019-26: 4->1 ${cont[(4,1)]:,.0f}, 6->2 ${cont[(6,2)]:,.0f} | 2-yr median 6->2 ${two[0]:,.0f}, 4->1 ${two[1]:,.0f}")
