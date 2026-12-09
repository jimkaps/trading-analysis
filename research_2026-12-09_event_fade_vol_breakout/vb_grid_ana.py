import numpy as np, pandas as pd
g = pd.read_pickle('vb_grid.pkl')
g['tg_s'] = g.tg.fillna(0)
out = []
P = lambda s='': (print(s), out.append(str(s)))
P(f'{len(g)} variants. Share with positive $/trade by period:')
for p in ['2013-17', '2018-22', '2023-26', '2019+']:
    P(f"  {p}: {(g[f'avg_{p}'] > 0).mean():.0%}   t>=2: {(g[f't_{p}'] >= 2).mean():.0%}")
P('\nPositive in all three blocks (2013-17, 2018-22, 2023-26): ' + f"{((g['avg_2013-17'] > 0) & (g['avg_2018-22'] > 0) & (g['avg_2023-26'] > 0)).mean():.1%}")
P('\nMedian $/yr by single parameter (2013-17 | 2018-22 | 2023-26):')
for k in ['k', 'sl', 'tg_s', 'adr_n', 'band', 'narrow', 'last_entry']:
    m = g.groupby(k)[['yr_2013-17', 'yr_2018-22', 'yr_2023-26']].median().round(0)
    P(f'  {k}: ' + ' ; '.join(f"{i}: {r.iloc[0]:+.0f} | {r.iloc[1]:+.0f} | {r.iloc[2]:+.0f}" for i, r in m.iterrows()))
# branch pick
b = g[(g.k == 0.3) & (g.sl == 0.15) & (g.tg == 1.0) & (g.adr_n == 14) & (g.band == 'prior') & (g.last_entry == 954)]
P('\nBranch pick (k0.3 sl0.15 tg1.0 ADR14 prior-range band, no cutoff):')
for _, r in b.iterrows():
    P(f"  narrow {r.narrow}: " + ' | '.join(f"{p} n {r[f'n_{p}']:.0f} ${r[f'avg_{p}']:.1f} t {r[f't_{p}']:.2f} ${r[f'yr_{p}']:,.0f}/yr" for p in ['2013-17', '2018-22', '2023-26']))
# plateau pick on 2018-22: neighbour median of t over k/sl/tg grid steps with other dims fixed
keys = ['k', 'sl', 'tg_s', 'adr_n', 'band', 'narrow', 'last_entry']
lv = {k: sorted(g[k].unique()) for k in ['k', 'sl', 'tg_s']}
g = g.reset_index(drop=True)
idx = {tuple(r[k] for k in keys): i for i, r in g[keys].iterrows()}
def neigh(r, col):
    vals = []
    for kk in ['k', 'sl', 'tg_s']:
        L = lv[kk]; j = L.index(r[kk])
        for jj in (j - 1, j + 1):
            if 0 <= jj < len(L):
                key = tuple(L[jj] if q == kk else r[q] for q in keys)
                if key in idx: vals.append(g.at[idx[key], col])
    return np.median(vals + [r[col]])
for col in ['t_2018-22', 'yr_2018-22', 't_2013-17']:
    g['nb_' + col] = [neigh(r, col) for _, r in g.iterrows()]
P('\nTop 10 by 2018-22 plateau t (neighbour median), then how they did 2013-17 and 2023-26:')
top = g.sort_values('nb_t_2018-22', ascending=False).head(10)
for _, r in top.iterrows():
    P(f"  k{r.k} sl{r.sl} tg{r.tg_s} adr{r.adr_n} {r.band} nar{r.narrow} last{r.last_entry}: train t {r['t_2018-22']:.2f} (${r['yr_2018-22']:,.0f}/yr) | "
      f"2013-17 ${r['yr_2013-17']:,.0f}/yr t {r['t_2013-17']:.2f} | 2023-26 ${r['yr_2023-26']:,.0f}/yr t {r['t_2023-26']:.2f} | DD ${r.dd_2018:,.0f}")
P('\nTop 10 by 2019+ t (hindsight, all of the recent data):')
for _, r in g.sort_values('t_2019+', ascending=False).head(10).iterrows():
    P(f"  k{r.k} sl{r.sl} tg{r.tg_s} adr{r.adr_n} {r.band} nar{r.narrow} last{r.last_entry}: 2019+ t {r['t_2019+']:.2f} ${r['yr_2019+']:,.0f}/yr n {r['n_2019+']:.0f} | 2013-17 ${r['yr_2013-17']:,.0f}/yr | DD ${r.dd_2018:,.0f}")
P('\nBest that also made money 2013-17 (plateau t on 2013-17 > 0 and on 2018-22), ranked by min of the three t:')
g['tmin'] = g[['t_2013-17', 't_2018-22', 't_2023-26']].min(axis=1)
for _, r in g.sort_values('tmin', ascending=False).head(10).iterrows():
    P(f"  k{r.k} sl{r.sl} tg{r.tg_s} adr{r.adr_n} {r.band} nar{r.narrow} last{r.last_entry}: t {r['t_2013-17']:.2f} / {r['t_2018-22']:.2f} / {r['t_2023-26']:.2f}, "
      f"$/yr {r['yr_2013-17']:,.0f} / {r['yr_2018-22']:,.0f} / {r['yr_2023-26']:,.0f}, n/yr {r['n_2019+'] / 7.87:.0f}")
g.to_pickle('vb_grid_nb.pkl')
open('vb_grid_report.txt', 'w', encoding='utf-8').write('\n'.join(out))
