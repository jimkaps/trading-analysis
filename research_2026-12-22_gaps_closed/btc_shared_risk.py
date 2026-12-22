"""Shared risk limit for BTC SFP, VOL, BB-B (PREREG.md, B). Live rules, Binance perp 4h, 0.06% fee a side, marked to market at 4h closes."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../research_2026-12-09_gaps'))
import sfp_vol_live as s, bbb_vol_4h as g
F = 0.0006
b = s.load('binance_perp_4h.csv'); T = [s.trades(b, sg, k).assign(leg=n) for n, (sg, k) in s.signals(b).items()]
p = g.prep('binance_perp_4h.csv'); p['vol'] = 0
q = g.run(p, 1e9, short_scale=1.0)[0]          # huge account: no minimum-size skips; VOL switched off: no conflicts
i = p.index.get_indexer(q.entry_t); q['dist'] = 1.5 * p.atr_sma.values[i - 1]
D = pd.concat(T + [q[['leg', 'side', 'entry_t', 'exit_t', 'entry', 'exit', 'dist', 'R']]]); D = D[D.entry_t >= '2020-09-01'].sort_values('entry_t', kind='stable').reset_index(drop=True)
C, IX = b.close, b.index
def sim(legs, r, cap=None):
    """r = risk per leg in %, cap = most total open initial risk in %. Returns 4h equity in % of a fixed start balance."""
    eq = np.zeros(len(IX)); op = []; n = 0
    for t in D[D.leg.isin(legs)].itertuples():
        op = [x for x in op if x > t.entry_t]
        if cap and (len(op) + 1) * r > cap + 1e-9: continue
        op.append(t.exit_t); n += 1
        w = min(r, 300 * t.dist / t.entry)      # leverage at most 3x per leg
        a, z = IX.get_indexer([t.entry_t, t.exit_t]); m = t.side * (C.values[a:z] - t.entry) / t.dist
        fee = F * t.entry / t.dist; path = np.r_[m - fee, t.side * (t.exit - t.entry) / t.dist - F * (t.entry + t.exit) / t.dist] * w
        eq[a:z + 1] += path; eq[z + 1:] += path[-1]
    return pd.Series(eq, IX), n
H = (('2020-09-01', '2022-12-01'), ('2022-12-01', '2026-11-22'))
V = {'SFP+VOL 0.5% each (today)': (('SFP', 'VOL'), .5, None), 'all three 0.5% each': (('SFP', 'VOL', 'BB-B'), .5, None),
     'all three 0.33% each': (('SFP', 'VOL', 'BB-B'), 1 / 3, None), 'all three 0.5%, max 1.0% open': (('SFP', 'VOL', 'BB-B'), .5, 1.0)}
print(D.groupby('leg').R.agg(['size', 'mean']).round(3).to_string(), '\n')
print(f'{"":32}' + ''.join(f'{a[:7]+" to "+z[:7]:>34}' for a, z in H) + '\n' + f'{"":32}' + f'{"%/yr  worst DD  ret/DD  worst mo":>34}' * 2)
for n, v in V.items():
    e, k = sim(*v); o = f'{n:32}'
    for a, z in H:
        x = e[a:z]; x = x - x.iloc[0]; y = (x.index[-1] - x.index[0]).days / 365.25; d = (x - x.cummax().clip(lower=0)).min()
        o += f'{x.iloc[-1]/y:14.1f}{d:9.1f}{x.iloc[-1]/y/-d:7.2f}{x.resample("ME").last().diff().min():8.1f}'
    print(o, f'  {k} trades')
