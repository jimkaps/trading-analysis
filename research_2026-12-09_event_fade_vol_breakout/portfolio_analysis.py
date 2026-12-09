"""Correlation, overlap, portfolio and prop-account simulation for the event fade vs ORB15, method E, IBS-both."""
import numpy as np
import pandas as pd

S = pd.read_pickle('streams.pkl')
K = ['EventFade', 'ORB15', 'MethodE', 'IBSboth']
out = []
P = lambda s='': (print(s), out.append(str(s)))


def stats(x, label):
    c = x.cumsum(); dd = (c.cummax() - c).max()
    m = x.resample('ME').sum()
    sh = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
    return f"{label:28s} ${c.iloc[-1]:>8,.0f}  maxDD ${dd:>6,.0f}  Sharpe {sh:4.2f}  pos months {(m > 0).mean():.0%}  worst month ${m.min():,.0f}"


for era, a, z in (('2013-2018', '2013', '2018-12-31'), ('2019-Nov 2026', '2019', '2026-12-31'), ('2022-Nov 2026', '2022', '2026-12-31')):
    X = S.loc[a:z, K]
    P(f'\n=== Correlation of daily / weekly / monthly $ P&L, {era} ===')
    for lab, Y in (('daily', X), ('weekly', X.resample('W-FRI').sum()), ('monthly', X.resample('ME').sum())):
        c = Y.corr()['EventFade'].drop('EventFade')
        P(f"  {lab:8s} " + '  '.join(f'{k} {v:+.2f}' for k, v in c.items()))
    # on days both trade
    for k in K[1:]:
        both = X[(X.EventFade != 0) & (X[k] != 0)]
        P(f"  days both trade with {k:8s}: {len(both):4d} of {int((X.EventFade != 0).sum())} event-fade days; corr on those days {both.EventFade.corr(both[k]):+.2f}")

# event fade on IBS-held days vs other days
P('\n=== Event fade on IBS-both held days vs other days ===')
for era, a, z in (('2013-18', '2013', '2018-12-31'), ('2019+', '2019', '2026-12-31')):
    X = S.loc[a:z]; t = X[X.EventFade != 0]
    P(f"  {era}: on IBS days n {int(t.IBS_held.sum())} ${t[t.IBS_held].EventFade.sum():+,.0f} | other days n {int((~t.IBS_held).sum())} ${t[~t.IBS_held].EventFade.sum():+,.0f}")

# same-day overlap in time and direction (matters in ONE futures account: opposite positions net out)
ef = pd.read_csv('trades_eventfade.csv', parse_dates=['entry', 'exit', 'date'])
orb = pd.read_csv('trades_orb15.csv', parse_dates=['entry', 'exit', 'date'])
me = pd.read_csv('trades_methode.csv', parse_dates=['date'])
ef['entry'] = pd.to_datetime(ef.entry, utc=True).dt.tz_convert('America/New_York'); ef['exit'] = pd.to_datetime(ef.exit, utc=True).dt.tz_convert('America/New_York')
orb['entry'] = pd.to_datetime(orb.entry, utc=True).dt.tz_convert('America/New_York'); orb['exit'] = pd.to_datetime(orb.exit, utc=True).dt.tz_convert('America/New_York')
P('\n=== Same-day overlap (2019+) ===')
e19 = ef[ef.date >= '2019-01-01']
m = e19.merge(orb, on='date', suffixes=('', '_o'))
ov = m[(m.entry < m.exit_o) & (m.entry_o < m.exit)]
P(f"  ORB15: same day {len(m)}, open at the same time {len(ov)}, of which opposite side {(ov.side != ov.side_o).sum()}")
m = e19.merge(me, on='date', suffixes=('', '_e'))
P(f"  Method E (holds to 15:55): same day {len(m)}, opposite side {(m.side != m.side_e).sum()} (all overlap in time)")
ib = S.loc['2019':, 'IBS_held']
on = e19[e19.date.isin(ib[ib].index)]
P(f"  IBS-both (long overnight): event-fade trades on held days {len(on)}, of which short (nets against the long) {(on.side == -1).sum()}")

P('\n=== P&L, 1 MNQ each ===')
for era, a, z in (('2013-2018', '2013', '2018-12-31'), ('2019-Nov 2026', '2019', '2026-12-31')):
    X = S.loc[a:z]
    P(f'-- {era}')
    for k in K:
        P('  ' + stats(X[k], k))
    for combo in (['EventFade', 'IBSboth'], ['EventFade', 'ORB15'], ['EventFade', 'MethodE'], ['ORB15', 'MethodE', 'IBSboth'], K):
        P('  ' + stats(X[combo].sum(axis=1), '+'.join(c[:5] for c in combo)))

P('\n=== Event fade by year (1 MNQ, Python/CFD) ===')
y = S.EventFade.groupby(S.index.year).agg(['sum', lambda v: (v != 0).sum()])
P('  ' + '  '.join(f"{i}: ${r['sum']:+.0f} ({int(r.iloc[1])})" for i, r in y.iterrows()))


# ---------------------------------------------------------------- prop simulation
def prop_sim(daily, start_days, target=3000, dd=2000, max_sessions=None, lock_at=None):
    """EOD trailing drawdown (trail stops at the starting balance once peak >= start + dd + 100 if lock_at).
    Returns per start: outcome (pass / bust / open), sessions used."""
    v = daily.to_numpy(); res = []
    pos = {d: i for i, d in enumerate(daily.index)}
    for d in start_days:
        i0 = pos[d]; eq = 0.0; peak = 0.0; floor = -dd; out = 'open'; n = 0
        for i in range(i0, len(v)):
            n += 1; eq += v[i]
            if eq <= floor:
                out = 'bust'; break
            if target is not None and eq >= target:
                out = 'pass'; break
            peak = max(peak, eq)
            floor = min(0.0, peak - dd) if lock_at else peak - dd
            if max_sessions and n >= max_sessions:
                break
        res.append((out, n, eq))
    return pd.DataFrame(res, columns=['out', 'n', 'end'])


P('\n=== Prop eval sim: $50k, target $3,000, EOD trailing drawdown $2,000 (locks at start), starts every trading day ===')
P('    sessions = trading days, incl. days with no trade; "open" = neither passed nor busted in 120 sessions')
days = S.loc['2019-01-01':'2025-12-31'].index
starts = days[::3]
for lab, base in (('EventFade', S.EventFade), ('EventFade+ORB15+MethodE', S[['EventFade', 'ORB15', 'MethodE']].sum(axis=1)),
                  ('ORB15+MethodE (no fade)', S[['ORB15', 'MethodE']].sum(axis=1))):
    for q in (1, 2, 3, 4, 6):
        r = prop_sim(base * q, starts, max_sessions=120, lock_at=True)
        ps = r[r.out == 'pass']
        P(f"  {lab:26s} {q} MNQ: pass {(r.out == 'pass').mean():4.0%}  bust {(r.out == 'bust').mean():4.0%}  open {(r.out == 'open').mean():4.0%}"
          f"  median sessions to pass {ps.n.median() if len(ps) else float('nan'):.0f}")

P('\n=== Funded phase: same $2,000 EOD trailing drawdown, no target; equity after 6 / 12 months (126 / 252 sessions) ===')
for lab, base in (('EventFade', S.EventFade), ('EventFade+ORB15+MethodE', S[['EventFade', 'ORB15', 'MethodE']].sum(axis=1))):
    for q in (1, 2, 3):
        for L in (126, 252):
            st = S.loc['2019-01-01':S.index[-L - 1]].index[::3]
            r = prop_sim(base * q, st, target=None, max_sessions=L, lock_at=True)
            P(f"  {lab:26s} {q} MNQ, {L // 21:2d} mo: bust {(r.out == 'bust').mean():4.0%}  median end ${r.end.median():+,.0f}  "
              f"P25 ${r.end.quantile(.25):+,.0f}  P75 ${r.end.quantile(.75):+,.0f}")

open('portfolio_report.txt', 'w', encoding='utf-8').write('\n'.join(out))
