"""Vol breakout: Lucid Flex 50K funded account vs own money, using the same rules as funded_vs_own.py."""
import numpy as np, pandas as pd, vb_bt
src = open('funded_vs_own.py', encoding='utf-8').read()
ns = {"np": np}; exec(src[src.index('FEE, TGT'):src.index("P('=== Lucid Flex")], ns); flex = ns['flex_timeline']
E = vb_bt.Engine()
V = {'Branch, all day': dict(narrow=0),
     'Branch, entries to 10:30': dict(narrow=0, last_entry=630),
     'Branch + narrow filter': dict(narrow=20),
     'Grid pick (hindsight)': dict(k=0.4, sl=0.25, tg=1.0, adr_n=7, narrow=10, last_entry=630)}
days = None; S = {}
for n, kw in V.items():
    t = E.trades(**kw); S[n] = t.groupby('day').usd.sum()
S = pd.DataFrame(S).fillna(0.0).sort_index(); S.index = pd.to_datetime(S.index)
S.to_csv('vb_streams.csv')
x = S.loc['2019':]; yrs = (x.index[-1] - x.index[0]).days / 365.25
out = []; P = lambda s='': (print(s), out.append(str(s)))
P(f'2019 - {x.index[-1]:%d %b %Y} ({yrs:.1f} yr), per 1 MNQ unless stated')
for n in V:
    e = x[n].cumsum(); dd = (e.cummax() - e).max(); yr = x[n].groupby(x.index.year).sum()
    P(f'\n== {n}: own money 1 MNQ total ${e.iloc[-1]:+,.0f} (${e.iloc[-1]/yrs:+,.0f}/yr), max DD ${dd:,.0f}, worst yr ${yr.min():+,.0f}, '
      f'trades {int((x[n] != 0).sum())}, 2013-18 ${S[n].loc[:"2018"].sum():+,.0f}')
    v = x[n].to_numpy()
    for qe, qf in ((2, 1), (3, 1), (3, 2), (4, 2), (3, 3), (4, 3)):
        c, k = flex(v, qe, qf)
        P(f'   Lucid eval {qe} / funded {qf} MNQ: net ${c.sum():+,.0f} (fees ${-c[c<0].sum():,.0f}, payouts ${c[c>0].sum():,.0f}), '
          f"evals {k['evals']}, passes {k['passes']}, payouts {k['payouts']}, funded busts {k['funded_busts']}")
    for qe, qf in ((3, 1), (3, 2)):
        r = []
        for s in range(0, len(v) - 252, 5):
            c, k = flex(v[s:s + 252], qe, qf); r.append(c.sum())
        r = np.array(r)
        P(f'   random 12-month start, eval {qe}/funded {qf}: median ${np.median(r):+,.0f}, P25 ${np.percentile(r,25):+,.0f}, lost money {np.mean(r<0):.0%}')
open('vb_funded.txt', 'w', encoding='utf-8').write('\n'.join(out))
