"""List the backtest's wick fills (family pick: 2% below prev 1m close, exit 60 min) for ETH/SOL 2023+,
with the limit price, fill minute and exit, straight from the 1m data and the backtest's own run()."""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, 'C:/Users/jimka/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/scratch-workspaces/a1003522-d68d-4762-ae07-f93fb5524a56/59237bc3-b039-42e5-a58d-7c45827789a2/scratch-2026-12-08-f40c70/deep/recent_regime/code')
import lib
from fam_wick import run
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for m in ('ETHUSDT', 'SOLUSDT', 'BTCUSDT'):
    d = pd.read_pickle(f'{lib.EDGE}/cryptok/{m}_m1.pkl'); d = d[d.v > 0]
    O, L, C = (d[c].to_numpy(float) for c in ('o', 'l', 'c'))
    e, g = run(O, L, C, np.full(len(C), 0.02), 60)
    for i, gr in zip(e, g):
        t = d.index[i]
        if t.year < 2023: continue
        rows.append(dict(coin=m, t=t, prev_c=C[i-1], lim=C[i-1]*0.98, o=O[i], l=L[i], exit_t=d.index[i+60], exit_c=C[i+60],
                         gross_model=gr, net_model=gr-7))
f = pd.DataFrame(rows)
f.to_csv(f'{HERE}/fills_1m.csv', index=False)
print(f.groupby('coin').agg(n=('net_model','size'), net=('net_model','mean')))
print('distinct coin-days:', f.assign(day=f.t.dt.date).groupby(['coin','day']).ngroups, 'tz', f.t.dt.tz)
print('opened below limit (gap fills):', (f.o <= f.lim).groupby(f.coin).mean().round(3).to_dict())
