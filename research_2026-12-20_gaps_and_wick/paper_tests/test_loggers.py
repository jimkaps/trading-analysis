"""Checks of the two loggers against the backtests. Run with the research environment:
  sh ../deep/recent_regime/code/run.sh test_loggers.py
Uses temporary folders only; never touches the real logs."""
import datetime as dt
import os
import tempfile

import numpy as np
import pandas as pd

import common as cm
import event_fade_logger as ev
import wick_logger as wk

ROOT = os.path.dirname(cm.HERE)
P0 = f'{ROOT}/deep/wick_phase0'
RR = f'{ROOT}/deep/recent_regime'
ok = True


def check(name, cond, info=''):
    global ok
    ok &= bool(cond)
    print('PASS' if cond else 'FAIL', name, info, flush=True)


# 1. wick rule on the full Phemex history vs the numbers in Phase 0
d = {}
for coin, n, net in (('ETHUSDT', 96, 74.1), ('SOLUSDT', 151, 67.8)):
    x = pd.read_pickle(f'{P0}/phemex_{coin}_m1.pkl')
    ts = x.index.as_unit('s').asi8
    bars = list(zip(ts.tolist(), x.o.tolist(), x.l.tolist(), x.c.tolist(), x.v.tolist()))
    f, _, _ = wk.replay(bars, 0, bars[-1][0] + 60)
    m = np.mean([i['gross'] - 7 for i in f])
    d[coin] = {wk.iso(i['ts']): i['gross'] - 7 for i in f}
    check(f'wick rule, Phemex {coin} 2023-26', len(f) == n and abs(m - net) < 0.06, f'{len(f)} fills, {m:+.1f} bp')

# 2. whole wick logger, live downloads, stepped through time in uneven jumps
with tempfile.TemporaryDirectory() as t:
    s, e = '2026-08-01', '2026-11-29'
    cm.save_json(f'{t}/config.json', {'start': s})
    now = wk.unix(s)
    rng = np.random.default_rng(1)
    while now < wk.unix(e):
        now = min(now + int(rng.integers(3, 12) * 86400 + rng.integers(0, 86400)), wk.unix(e))
        wk.update(t, now=now, trade_check=False)
    # stop inside an open position as well: one minute after a known fill, then again two hours later
    rows = cm.load_csv(f'{t}/fills.csv')
    for coin in ('ETHUSDT', 'SOLUSDT'):
        got = {r['fill_minute']: float(r['net_bp']) for r in rows if r['venue'] == 'phemex' and r['coin'] == coin}
        want = {k: v for k, v in d[coin].items() if s <= k < e}
        check(f'wick logger stepped, Phemex {coin}', got.keys() == want.keys() and all(abs(got[k] - want[k]) < 0.02 for k in want), f'{len(got)} fills')
    p0 = pd.read_csv(f'{P0}/check_rows.csv')
    for coin in wk.COINS:
        got = {r['fill_minute']: float(r['net_bp']) for r in rows if r['venue'] == 'binance' and r['coin'] == coin}
        w = p0[(p0.coin == coin) & (p0.t >= s) & (p0.t < e)]
        want = dict(zip(w.t.str[:19], w.net_model))
        check(f'wick logger stepped, Binance {coin}', got.keys() == want.keys() and all(abs(got[k] - want[k]) < 0.02 for k in want), f'{len(got)} fills')
    r = next(r for r in rows if r['venue'] == 'binance' and r['coin'] == 'SOLUSDT')
    c = wk.confirm('SOLUSDT', wk.unix(r['fill_minute']), float(r['limit']))
    w = p0[(p0.coin == 'SOLUSDT') & (p0.t.str[:19] == r['fill_minute'])].iloc[0]
    check('Binance trade check equals Phase 0', (c[0] == 'confirmed') == bool(w.fill1) and abs(c[2] - w.thru1) <= max(5, 1e-3 * w.thru1), str(c))

with tempfile.TemporaryDirectory() as t:
    k = max(x for x in d['SOLUSDT'] if x < '2026-11-25')
    cm.save_json(f'{t}/config.json', {'start': k[:10]})
    wk.update(t, now=wk.unix(k) + 600, trade_check=False)
    st = cm.load_json(f'{t}/state.json')['phemex:SOLUSDT']
    n_open = sum(r['fill_minute'] == k for r in cm.load_csv(f'{t}/fills.csv') if r['venue'] == 'phemex' and r['coin'] == 'SOLUSDT')
    wk.update(t, now=wk.unix(k) + 7200, trade_check=False)
    n_done = sum(r['fill_minute'] == k for r in cm.load_csv(f'{t}/fills.csv') if r['venue'] == 'phemex' and r['coin'] == 'SOLUSDT')
    check('wick update during an open position', st['open_since'] == k and n_open == 0 and n_done == 1, k)

# 3. event rule on the research CFD bars vs the backtest's own trades
import glob
import sys
sys.path.insert(0, f'{RR}/code')
import lib
fs = sorted(glob.glob(f'{lib.EDGE}/idx/USATECHIDXUSD_20??_m1.pkl'))
m1 = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c']] for f in fs]).sort_index()
m1 = m1[~m1.index.duplicated()]
m1.index = m1.index.tz_convert('America/New_York')
med = m1.c.rolling(11, center=True, min_periods=3).median()
for col in 'hl':
    bad = (m1[col] / med - 1).abs() > 0.01
    m1.loc[bad, col] = m1.loc[bad, ['o', 'c']].max(axis=1) if col == 'h' else m1.loc[bad, ['o', 'c']].min(axis=1)
b5 = lib.resample(m1, '5min')
mi = b5.index.hour * 60 + b5.index.minute
b5 = b5[(b5.index.dayofweek < 5) & (mi >= 510) & (mi < 955)]
bars = {}
for t, o, h, l, c in b5.itertuples():
    bars.setdefault(str(t.date()), {})[t.hour * 60 + t.minute] = (o, h, l, c, 'CFD')
mine = {(e['day'], e['entry_time']): e['r_net'] for e in ev.run(bars) if 'r_net' in e}
t = pd.read_pickle(f'{RR}/out/locked/trades_event.pkl')['trs']['USATECHIDXUSD']
t = t[t.vid == 115]
ref = {(str(a.date()), a.strftime('%H:%M')): b for a, b in zip(t.entry, t.r)}
diff = {k for k in mine.keys() ^ ref.keys()} | {k for k in mine.keys() & ref.keys() if abs(mine[k] - ref[k]) > 1e-3}
check('event rule vs backtest trades 2013-26', not diff, f'{len(mine)} vs {len(ref)} trades, differences {sorted(diff)[:5]}')

# 4. whole event logger, live downloads, on the 60 days Yahoo still has
with tempfile.TemporaryDirectory() as tmp:
    cm.save_json(f'{tmp}/config.json', {'start': '2026-10-01'})
    ev.update(tmp)
    first = open(f'{tmp}/events.csv').read()
    ev.update(tmp)
    check('event logger repeat run changes nothing', first == open(f'{tmp}/events.csv').read())
    a = {(e['day'], e['slot']): (e['side'], e['r_net']) for e in cm.load_csv(f'{tmp}/events.csv')}
    b = {(e['day'], e['slot']): (e['side'], e['r_net']) for e in cm.load_csv(f'{tmp}/events_cfd.csv')}
    print('     MNQ events', a); print('     CFD events', b)
    cfd = ev.load_bars(f'{tmp}/cfd_5m.csv')
    gap = [abs(cfd[x][m][i] - bars[x][m][i]) for x in cfd if x in bars for m in cfd[x] if m in bars[x] for i in range(4)]
    both = [x for x in ev.load_bars(f'{tmp}/mnq_5m.csv') if x in bars]
    w0, w1 = both[ev.L], both[-1]
    res = {(e['day'], e['slot']): e['side'] for e in ev.run({x: bars[x] for x in both}) if w0 <= e['day'] <= w1}
    live = {k: v[0] for k, v in a.items() if w0 <= k[0] <= w1}
    print('     research CFD file', res, 'MNQ', live, w0, w1)
    # Not a pass/fail check: the CFD misses the first jump of some 08:30 news bars (2026-11-06 and 11-10), so the two can
    # differ. ../deep/event_fade_futures/ev_fut.py compares them over 2022-25 on real futures bars.
    check('live CFD bars equal the research CFD bars', gap and max(gap) < 0.01, f'{len(gap)} prices, max difference {max(gap) if gap else None}')
    ev.status(tmp)

# 5. stop/keep rules
D0 = dt.date(2027, 1, 1)
F = lambda xs, step=3: [(D0 + dt.timedelta(days=i * step), x) for i, x in enumerate(xs)]
g = lambda xs, day=dt.date(2027, 6, 1), step=1: wk.gates(F(xs, step), D0, day)[0]
check('wick -25% before fill 40', g([-500] * 5).startswith('STOP: cumulative') and g([-499] * 5).startswith('RUNNING'))
check('wick -25% not applied from fill 40', g([0] * 39 + [-2600]).startswith('RUNNING'))
check('wick fill 50', g([9] * 50).startswith('STOP') and g([10] * 50).startswith('RUNNING'))
alt = lambda m, s, n: [m + s, m - s] * (n // 2)
check('wick fill 60 keep', g(alt(60, 200, 60)).startswith('KEEP'))
check('wick fill 60 in between', g(alt(36, 250, 60)).startswith('RUNNING') and g(alt(30, 10, 60)).startswith('RUNNING'))
check('wick fill 60 negative', g([20] * 50 + [-150] * 10).startswith('STOP'))
check('wick fill 100', g(alt(36, 400, 100)).startswith('KEEP') and g(alt(34, 400, 100)).startswith('STOP'))
check('wick too rare', g([50] * 9, dt.date(2028, 1, 1)).startswith('STOP: only') and g([50] * 9, dt.date(2027, 12, 31)).startswith('RUNNING'))
check('wick 10% alarm', len(wk.gates(F([-1001, -1000]), D0, D0)[1]) == 1)
check('event -6R before trade 30', ev.gates([-1] * 6)[0].startswith('STOP: cum') and ev.gates([0] * 29 + [-6])[0].startswith('RUNNING'))
check('event -10R drawdown', ev.gates([1] * 12 + [-1] * 10)[0].startswith('STOP: draw') and ev.gates([1] * 12 + [-1] * 9)[0].startswith('RUNNING'))
check('event trade 50', ev.gates([-.01] * 50)[0].startswith('STOP') and ev.gates([.05] * 50) == ('RUNNING: no stop or keep rule reached', '')
      and 'candidate' in ev.gates([.2] * 50)[1])
check('event trade 75', ev.gates([.11] * 75)[0].startswith('KEEP') and ev.gates([.09] * 75)[0].startswith('STOP'))
with tempfile.TemporaryDirectory() as tmp:
    for mod in (wk, ev):
        x = f'{tmp}/{mod.__name__}'
        for day in ('2026-12-01', None, None):
            try:
                mod.start(x, day); res = 'set'
            except SystemExit as err:
                res = str(err)[:30]
            print('    ', mod.__name__, day, '->', res)
print('\nALL PASS' if ok else '\nSOME CHECKS FAILED')
