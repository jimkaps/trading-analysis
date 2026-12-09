"""Analyse grid_results.pkl: top variants, plateau-based walk-forward picks, parameter sensitivity."""
import numpy as np
import pandas as pd

G = pd.read_pickle('grid_results.pkl')
NUM = ['k', 'L', 'W', 'sm', 'tm']
CAT = ['slots', 'mode']
lv = {c: sorted(G[c].unique()) for c in NUM}
G['vid'] = range(len(G))
key = {tuple(r): v for v, r in zip(G.vid, G[CAT + NUM].itertuples(index=False))}
nb = {}
for v, r in zip(G.vid, G[CAT + NUM].itertuples(index=False)):
    r = list(r); ns = [v]
    for i, c in enumerate(NUM):
        k = lv[c].index(r[len(CAT) + i])
        for j in (k - 1, k + 1):
            if 0 <= j < len(lv[c]):
                rr = r.copy(); rr[len(CAT) + i] = lv[c][j]
                ns.append(key[tuple(rr)])
    nb[v] = ns


def plateau(col, min_n_col, min_n):
    s = G[col].where(G[min_n_col] >= min_n).to_numpy()
    return np.array([np.nanmedian(s[nb[v]]) if np.isfinite(s[v]) else np.nan for v in G.vid])


COLS = ['slots', 'mode', 'k', 'L', 'W', 'sm', 'tm']
SHOW = COLS + ['2013-18_n', '2013-18_R', '2019-22_n', '2019-22_R', '2019-22_t', '2023-Mar24_R', 'Apr24+_n', 'Apr24+_R',
               'Apr24+_t', '2023+_n', '2023+_R', '2023+_t', '2023+_usd', '2023+_ddR', 'all_n', 'all_R', 'all_t', 'all_usd']
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
fmt = lambda df: df[SHOW].round(3).to_string(index=False)

out = []
P = lambda s: (print(s), out.append(s))
P(f'variants: {len(G)}  (fade {int((G["mode"] == "fade").sum())}, follow {int((G["mode"] == "follow").sum())})')
fp = G[(G.slots == '0830+1400') & (G['mode'] == 'fade') & (G.k == 3) & (G.L == 10) & (G.W == 90) & (G.sm == 1) & (G.tm == 1)]
P('\n== Frozen pick 115 (k3 L10 W90 stop1 target1, 08:30+14:00, fade)\n' + fmt(fp))

for per, mn in (('all', 150), ('2019+', 80), ('2023+', 40)):
    top = G[G[f'{per}_n'] >= mn].sort_values(f'{per}_t', ascending=False).head(10)
    P(f'\n== Top 10 by {per} t-stat (n >= {mn}) [IN-SAMPLE: best of {len(G)}]\n' + fmt(top))

P('\n== Share of variants with positive average R, by period')
for m in ('fade', 'follow'):
    g = G[G['mode'] == m]
    P(f'  {m:6s} ' + '  '.join(f"{p}: {(g[p + '_R'] > 0).mean():.0%}" for p in ('2013-18', '2019-22', '2023-Mar24', 'Apr24+')))

# walk-forward: choose on a training period by plateau (median t of the variant and its grid neighbours)
P('\n== Walk-forward picks (plateau of t on the training period, then the untouched later period)')
for train, test, mn in (('2013-18', '2019-22', 60), ('2019-22', '2023+', 50), ('2019-22', 'Apr24+', 50),
                        ('2013-18', '2023+', 60)):
    pl = plateau(f'{train}_t', f'{train}_n', mn)
    G['_pl'] = pl
    for m in ('fade', 'any'):
        g = G if m == 'any' else G[G['mode'] == 'fade']
        b = g.loc[g._pl.idxmax()]
        P(f"  train {train} -> test {test} [{m}]: {b.slots} {b['mode']} k{b.k} L{b.L} W{b.W} sm{b.sm} tm{b.tm} | "
          f"train n {b[train + '_n']} R {b[train + '_R']:+.3f} t {b[train + '_t']:.2f} | "
          f"test n {b[test + '_n']} R {b[test + '_R']:+.3f} t {b[test + '_t']:.2f} ${b[test + '_usd']:.0f}")
    # top-20 plateau picks on training: how did they do in test?
    g = G[G['mode'] == 'fade'].sort_values('_pl', ascending=False).head(20)
    P(f"     top-20 fade plateau picks: test R median {g[test + '_R'].median():+.3f}, positive {(g[test + '_R'] > 0).mean():.0%}")

P('\n== Parameter sensitivity: median 2019+ R and share positive in 2023+ (fade only, n>=40 in 2019+)')
f = G[(G['mode'] == 'fade') & (G['2019+_n'] >= 40)]
for c in ['slots'] + NUM:
    s = f.groupby(c).agg(med_R_2019=('2019+_R', 'median'), med_t_2019=('2019+_t', 'median'),
                         pos_2023=('2023+_R', lambda x: (x > 0).mean()), med_R_1318=('2013-18_R', 'median'), n=('vid', 'size'))
    P(f'\n{c}\n' + s.round(3).to_string())

open('grid_report.txt', 'w', encoding='utf-8').write('\n'.join(out))
