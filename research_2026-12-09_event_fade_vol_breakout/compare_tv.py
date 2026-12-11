import pandas as pd, re
tok = open('tv_trades.txt').read().split()
tv = []
for t in tok:
    m = re.match(r'([LS])(\d{10})(\d{4})(-?\d+)$', t)
    s, d, x, p = m.groups()
    ent = pd.Timestamp('20' + d[:6] + ' ' + d[6:8] + ':' + d[8:]) + pd.Timedelta(minutes=5)   # TV shows bar open; fill at close
    tv.append(dict(date=ent.normalize(), entry=ent, side=1 if s == 'L' else -1, usd=float(p)))
tv = pd.DataFrame(tv)
py = pd.read_csv('trades_frozen_pick.csv', parse_dates=['entry'])
py['entry'] = pd.to_datetime(py.entry, utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None)
py['date'] = py.entry.dt.normalize()
lo, hi = tv.entry.min().normalize(), pd.Timestamp('2026-12-01')
py = py[(py.entry >= lo) & (py.entry < hi)]; tvc = tv[tv.entry < hi]
m = tvc.merge(py[['date', 'entry', 'side', 'usd', 'r']], on='date', how='outer', suffixes=('_tv', '_py'), indicator=True)
both = m[m._merge == 'both']
print(f'window {lo.date()} - 2026-11-30: TV {len(tvc)} trades, Python {len(py)} trades')
print(f'same day: {len(both)}  same side: {(both.side_tv == both.side_py).sum()}  same entry bar: {(both.entry_tv == both.entry_py).sum()}')
print(f'TV only days: {(m._merge == "left_only").sum()}  Python only days: {(m._merge == "right_only").sum()}')
print(f"TV total ${tvc.usd.sum():,.0f}  Python total ${py.usd.sum():,.0f}  (matched trades: TV ${both.usd_tv.sum():,.0f} vs Py ${both.usd_py.sum():,.0f}, corr {both.usd_tv.corr(both.usd_py):.2f})")
tvc = tvc.assign(y=tvc.entry.dt.year); py = py.assign(y=py.entry.dt.year)
print('\nby year      TV n   TV $     Py n   Py $')
for y in sorted(set(tvc.y)):
    a, b = tvc[tvc.y == y], py[py.y == y]
    print(f'{y}        {len(a):4d} {a.usd.sum():7.0f}   {len(b):4d} {b.usd.sum():7.0f}')
w = (tvc.usd > 0).mean(); print(f'\nTV win rate {w:.0%}, avg ${tvc.usd.mean():.1f}/trade')
