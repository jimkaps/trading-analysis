"""Supplementary numbers after rs.py analyse. Items marked POST-HOC were not in PREREG and are exploratory only."""
import os, json
import numpy as np, pandas as pd
import rs
from rs import EQ, CR, LAST, CRISES, st, win, ser, pooled, pct, NAME2I, VARS, NB

DD = {m: rs.loadS(m) for m in EQ + CR}
L = []
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); L.append(s)

v0 = NAME2I['sma200|rsi95|both|x1_ibs']

P('## Frozen variant sma200|rsi95|both|x1_ibs by period (pre-registered periods)')
rows = []
for per, a, b in [('2012+', '2011-12-31', LAST), ('2019+', '2018-12-31', LAST), ('2012+ ex-2022', '2011-12-31', LAST)]:
    streams = []
    for m in EQ:
        s = win(ser(DD[m], v0), a, b)
        if per.endswith('ex-2022'):
            s = s[s.index.year != 2022]
        streams.append(s)
    p = pooled(streams); r = st(p)
    npos = sum(st(s)['ann'] > 0 for s in streams)
    ent = sum(int(pd.Series(DD[m]['E'][v0], index=DD[m]['dates']).pipe(lambda e: win(e, a, b)).sum()) for m in EQ)
    rows.append([per, pct(r['ann']), f"{r['sh']:.2f}", f"{r['t']:.2f}", f'{npos}/9', ent])
P(rs.show(pd.DataFrame(rows, columns=['period', 'pooled net/yr', 'Sharpe', 't', 'mkts > 0', 'entries (all 9)'])))
for lab, a, b in [('to 2024-03', '2011-12-31', '2024-03-31'), ('from 2024-04', '2024-03-31', LAST)]:
    s = win(ser(DD['NDX'], v0), a, b); r = st(s)
    e = int(win(pd.Series(DD['NDX']['E'][v0], index=DD['NDX']['dates']), a, b).sum())
    P(f'NDX frozen {lab}: net/yr {pct(r["ann"])} t {r["t"]:.2f} entries {e}')
s = win(ser(DD['NDX'], v0), '2011-12-31', LAST)
P('NDX frozen validation calendar-year %: ' + ' '.join(f'{y}:{v*100:+.1f}' for y, v in s.groupby(s.index.year).sum().items() if v != 0))

P('\n## Plateau check: validation 2012+ of the frozen variant and its one-step neighbours (pooled 9 indices)')
rows = []
for j in NB[v0]:
    p = pooled([win(ser(DD[m], j), '2011-12-31', LAST) for m in EQ]); r = st(p)
    p19 = pooled([win(ser(DD[m], j), '2018-12-31', LAST) for m in EQ]); r19 = st(p19)
    rows.append([VARS[j]['name'], pct(r['ann']), f"{r['t']:.2f}", pct(r19['ann']), f"{r19['t']:.2f}"])
P(rs.show(pd.DataFrame(rows, columns=['variant', 'val 2012+ /yr', 't', '2019+ /yr', 't'])))

P('\n## POST-HOC: IBS-both + WF-expanding NDX stream with k re-estimated each year from that year\'s chosen variant')
P('(k_Y = 0.5 x sd(IBS) / sd(chosen variant on NDX), both over 2001..Y-1; the PREREG used the frozen variant\'s k,')
P(' which is 5x too large for the more active variants the walk-forward picked after 2015)')
ibs = rs.ibs_both()
chosen = json.load(open(os.path.join(rs.OUT, 'wf_expanding_chosen.json')))
parts = []
for Y in range(2012, 2027):
    i = NAME2I[chosen[str(Y)][0]]
    sN = ser(DD['NDX'], i).reindex(ibs.index).fillna(0)
    tr = win(sN, None, f'{Y-1}-12-31'); ti = win(ibs, None, f'{Y-1}-12-31')
    k = 0.5 * ti.std() / tr.std()
    parts.append(k * win(sN, f'{Y-1}-12-31', f'{Y}-12-31'))
ov = pd.concat(parts).reindex(ibs.index).fillna(0)
rows = []
for per, a, b in [('2012+', '2011-12-31', LAST), ('2019+', '2018-12-31', LAST),
                  ('2012-2024Q1', '2011-12-31', '2024-03-31'), ('2024Q2+', '2024-03-31', LAST)]:
    ri = st(win(ibs, a, b)); rc = st(win(ibs + ov, a, b))
    rows.append([per, f"{ri['sh']:.2f}", pct(ri['mdd']), f"{rc['sh']:.2f}", pct(rc['mdd']), pct(rc['ann'] - ri['ann'])])
P(rs.show(pd.DataFrame(rows, columns=['period', 'IBS Sharpe', 'IBS maxDD', 'comb Sharpe', 'comb maxDD', 'added/yr'])))

P('\n## Crisis returns of IBS-both alone (context: how much crash risk is left to hedge)')
P(' '.join(f"{k} {pct(win(ibs, *CRISES[k]).sum())}" for k in CRISES))

open(os.path.join(rs.OUT, 'supp_log.txt'), 'w', encoding='utf-8').write('\n'.join(L))
