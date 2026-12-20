"""Pooled (monthly, cross-market) tests of the family picks, Holm correction, variant counts -> out/summary.txt"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

O = lib.OUT
res = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{O}/res_*.csv'))], ignore_index=True)
out = []


def pooled(name, trs, vid, years_from=2023, until=None):
    """equal-weight across markets: monthly mean net bp per trade -> t of monthly means (handles co-movement)."""
    parts = []
    for m, tr in trs.items():
        t = tr[(tr.vid == vid) & (tr.year >= years_from)]
        if until is not None:
            t = t[t.entry <= until.tz_convert(t.entry.dt.tz) if t.entry.dt.tz is not None else until]
        if len(t):
            parts.append(t.assign(mkt=m))
    if not parts:
        return
    a = pd.concat(parts)
    mon = a.groupby(a.entry.dt.tz_localize(None).dt.to_period('M') if a.entry.dt.tz is not None else a.entry.dt.to_period('M'))
    mm = mon.net.mean(); mm2 = mon.apply(lambda g: (g.net - g.cost_bp).mean())
    t1 = mm.mean() / mm.std(ddof=1) * np.sqrt(len(mm)); t2 = mm2.mean() / mm2.std(ddof=1) * np.sqrt(len(mm2))
    pos = sum(1 for m in a.mkt.unique() if a[a.mkt == m].net.mean() > 0)
    out.append(f'{name}: vid {vid}, {a.mkt.nunique()} markets ({pos} positive), {len(a)} trades, {len(mm)} months; '
               f'per-trade {a.net.mean():+.1f} bp (2x cost {(a.net - a.cost_bp).mean():+.1f}); monthly-mean t {t1:.2f} '
               f'(2x {t2:.2f}), one-sided p {stats.t.sf(t1, len(mm) - 1):.4f}')


for f, name in (('trades_bb_crypto.pkl', 'F3 BB crypto'), ('trades_wick.pkl', 'F4 wick'), ('trades_event.pkl', 'F1 event fade'),
                ('trades_bb_futures.pkl', 'F3 BB futures')):
    z = pd.read_pickle(f'{O}/{f}')
    fam = res[(res.family.str.startswith(name.split()[0])) & (res.pick == 'family')]
    key = {'F3 BB crypto': 'F3_bb_crypto', 'F4 wick': 'F4_wick', 'F1 event fade': 'F1_event_fade', 'F3 BB futures': 'F3_bb_futures'}[name]
    vid = int(res[(res.family == key) & (res.pick == 'family')].vid.iloc[0])
    pooled(name + ' test 2023+', z['trs'], vid)
    pooled(name + ' design 2019-22', {m: t[(t.year <= 2022)] for m, t in z['trs'].items()}, vid, 2019)
    if name == 'F3 BB crypto':
        pooled(name + ' last 12 months (Dec 2025+)', {m: t[t.entry >= pd.Timestamp('2025-12-01', tz='UTC')] for m, t in z['trs'].items()}, vid)
    if name == 'F4 wick':
        pooled(name + ' last 12 months (Dec 2025+)', {m: t[t.entry >= pd.Timestamp('2025-12-01', tz='UTC')] for m, t in z['trs'].items()}, vid)

# Holm across all S19 family-pick test p-values
fp = res[(res.pick == 'family') & res.test_p.notna()].copy()
fp = fp.sort_values('test_p').reset_index(drop=True)
k = len(fp)
adj = np.maximum.accumulate([(k - i) * p for i, p in enumerate(fp.test_p)])
fp['holm_p'] = np.minimum(adj, 1)
out.append('\nHolm-adjusted one-sided p (S19 family picks, test window), smallest first:')
for r in fp.itertuples():
    out.append(f'  {r.family:16s} {r.market:14s} test {r.test_bp:+7.1f} bp t {r.test_t:5.2f} p {r.test_p:.4f} holm {r.holm_p:.3f} rand_p {r.rand_p:.3f} DSR {r.DSR:.2f}')

# variants tried
nv = res[res.pick == 'family'].groupby('family').agg(nvar=('nvar', 'first'), markets=('market', 'nunique'))
nv['cells'] = nv.nvar * nv.markets
out.append('\nVariants tried (grid x markets):\n' + nv.to_string() + f'\nTOTAL cells {int(nv.cells.sum())}')
open(f'{O}/summary.txt', 'w').write('\n'.join(out))
print('\n'.join(out))
