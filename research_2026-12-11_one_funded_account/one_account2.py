"""Lucid Flex 50K, one account, re-buy after every failure. Same rules as flex_timeline, plus an intraday breach:
the account blows if equity + the day's worst open loss touches the floor. Size picked on 2018-22."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'research_2026-12-09_event_fade_vol_breakout'
OUT = HERE / 'results'
os.chdir(SRC); sys.path.insert(0, str(SRC))
import numpy as np, pandas as pd
SP = str(OUT) + '/'
FEE, TGT, DD, LOCK_AT, LOCK = 115.0, 3000.0, 2000.0, 2100.0, 100.0
def flex(v, w, qe, qf, split=0.9):
    cash = np.zeros(len(v)); n = dict(evals=0, passes=0, payouts=0, busts=0); st = 'buy'
    for i in range(len(v)):
        x, wo = v[i], w[i]
        if st == 'buy': cash[i] -= FEE; n['evals'] += 1; st = 'eval'; eq = peak = best = 0.0
        if st == 'eval':
            if eq + wo * qe <= peak - DD: st = 'buy'; continue
            pl = x * qe; eq += pl; best = max(best, pl)
            if eq <= peak - DD: st = 'buy'; continue
            peak = max(peak, eq)
            if eq >= TGT and best <= 0.4 * eq: st = 'fund'; n['passes'] += 1; eq = peak = 0.0; good = 0; continue
        elif st == 'fund':
            floor = LOCK if peak >= LOCK_AT else peak - DD
            if eq + wo * qf <= floor: st = 'buy'; n['busts'] += 1; continue
            pl = x * qf; eq += pl; good += pl >= 150
            if eq <= floor: st = 'buy'; n['busts'] += 1; continue
            peak = max(peak, eq)
            if good >= 5 and eq > 0:
                a = min(0.5 * eq, 2000.0); eq -= a; cash[i] += split * a; good = 0; n['payouts'] += 1
    return cash, n
S = pd.read_csv('results/streams.csv', index_col=0, parse_dates=True)
days = S.index
def from_trades(T, col_usd='usd', col_w='worst_usd'):
    g = T.groupby('date'); return g[col_usd].sum().reindex(days).fillna(0), g[col_w].min().reindex(days).fillna(0)
E = pd.read_csv(SP + 'e_trades.csv', parse_dates=['date']); Lt = pd.read_csv(SP + 'london_trades.csv', parse_dates=['date'])
O = pd.read_csv('results/trades_orb15.csv', parse_dates=['date']); O['worst_usd'] = -O.risk_usd - 3.5
F = pd.read_csv('results/trades_eventfade.csv', parse_dates=['date']); F['worst_usd'] = -F.risk_usd - 3.24
V = pd.read_csv('results/vb_streams.csv', index_col=0, parse_dates=True)['Branch, entries to 10:30'].reindex(days).fillna(0)
M = {'London 211/205 (yours)': from_trades(Lt), 'ORB E': from_trades(E), 'ORB15': from_trades(O), 'Event fade': from_trades(F),
     'Vol breakout*': (V, V.clip(upper=0))}
per = {'2013-17': ('2013-07', '2017-12'), '2018-22': ('2018-01', '2022-12'), '2023-26': ('2023-01', '2026-11-13')}
def starts(idx): return [i for i, d in enumerate(idx) if (i == 0 or idx[i-1].month != d.month) and len(idx) - i > 250]
def score(v, w, idx, qe, qf):
    r = [flex(v[s:], w[s:], qe, qf)[0].sum() / ((len(idx) - s) / 252) for s in starts(idx)]; return np.median(r), np.min(r)
sizes = [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 2), (4, 4)]
print('Net $/yr after all fees, median [worst] monthly start. Size = eval/funded MNQ picked on 2018-22.\n')
print(f"{'method':24s}{'size':>6s}{'2013-17':>20s}{'2018-22':>20s}{'2023-26':>20s}   12-mo windows 2019-26: median, % losing | 2019-Nov 26 run: evals/payouts/net")
for m, (v, w) in M.items():
    a, b = per['2018-22']; X = slice(a, b)
    best = max(sizes, key=lambda q: score(v[X].to_numpy(), w[X].to_numpy(), v[X].index, *q)[0])
    out = []
    for p, (a, b) in per.items():
        med, lo = score(v[a:b].to_numpy(), w[a:b].to_numpy(), v[a:b].index, *best); out.append(f"{med:8,.0f} [{lo:7,.0f}]")
    vv, ww, idx = v['2019':].to_numpy(), w['2019':].to_numpy(), v['2019':].index
    r12 = np.array([flex(vv[s:s+252], ww[s:s+252], *best)[0].sum() for s in starts(idx) if s + 252 <= len(vv)])
    c, n = flex(vv, ww, *best)
    print(f"{m:24s}{'%d/%d' % best:>6s}" + ''.join(f"{o:>20s}" for o in out) + f"   {np.median(r12):7,.0f}, {np.mean(r12 < 0):4.0%}        | {n['evals']}/{n['payouts']}/${c.sum():,.0f}")
print('\n* vol breakout: no intraday data saved, breach checked on the day close only (flatters it).')
