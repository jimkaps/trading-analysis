import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from event_fade_bt import load, Engine, tstat, maxdd
eng = Engine(load())
C = {'frozen 0830+1400 k3 L10 W90 1/1': ((510, 840), 3.0, 10, 90, 1.0, 1.0),
     'best-all 3slot k2.5 L5 W60 1/1': ((510, 600, 840), 2.5, 5, 60, 1.0, 1.0),
     'centre 3slot k2.5 L10 W60 1/1': ((510, 600, 840), 2.5, 10, 60, 1.0, 1.0),
     'centre 3slot k3 L10 W60 1/1': ((510, 600, 840), 3.0, 10, 60, 1.0, 1.0),
     'frozen +1000 (3slot k3 L10 W90 1/1)': ((510, 600, 840), 3.0, 10, 90, 1.0, 1.0),
     '1000 only k3 L10 W90 1/1': ((600,), 3.0, 10, 90, 1.0, 1.0),
     '1000 only k2.5 L5 W60 1/1': ((600,), 2.5, 5, 60, 1.0, 1.0),
     '0830 only k3 L10 W90 1/1': ((510,), 3.0, 10, 90, 1.0, 1.0),
     '1400 only k3 L10 W90 1/1': ((840,), 3.0, 10, 90, 1.0, 1.0)}
rows = []
for name, a in C.items():
    tr = eng.trades(*a); tr['y'] = tr.entry.dt.year
    tr.to_csv('trades_' + name.split(' ')[0] + '_' + str(len(rows)) + '.csv', index=False)
    yr = tr.groupby('y').r.agg(['mean', 'size'])
    s19 = tr[tr.y >= 2019]
    print(f"\n{name}: all n {len(tr)} R {tr.r.mean():+.3f} | 2019+ n {len(s19)} R {s19.r.mean():+.3f} t {tstat(s19.bp):.2f} "
          f"${s19.usd.sum():.0f} ddR {maxdd(s19.r.to_numpy()):.1f} win {(s19.pts>0).mean():.0%} exits {s19.why.value_counts().to_dict()}")
    print('  ' + ' '.join(f"{y}:{m:+.2f}({n})" for y, (m, n) in yr.iterrows()))
    if name.startswith('1000 only'):
        for slot_name in ['2019+']:
            pass
# 10:00-only mini grid
g = []
for k in [2.0, 2.5, 3.0, 3.5]:
    for L in [5, 10, 20]:
        for W in [30, 60, 90]:
            tr = eng.trades((600,), k, L, W, 1.0, 1.0); tr['y'] = tr.entry.dt.year
            g.append(dict(k=k, L=L, W=W, n1318=(tr.y < 2019).sum(), R1318=tr[tr.y < 2019].r.mean(), n19=(tr.y >= 2019).sum(),
                          R19=tr[tr.y >= 2019].r.mean(), R23=tr[tr.y >= 2023].r.mean()))
g = pd.DataFrame(g); print('\n10:00 only, stop=target=1: share positive 2019+', f"{(g.R19>0).mean():.0%}", ' 2013-18', f"{(g.R1318>0).mean():.0%}")
print(g.round(3).to_string(index=False))
