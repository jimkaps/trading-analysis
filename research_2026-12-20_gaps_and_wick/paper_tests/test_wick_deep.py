"""Checks wick_deep_logger.py against the research engine. Run from paper_tests/: sh ../deep/recent_regime/code/run.sh test_wick_deep.py"""
import contextlib, datetime as dt, io, json, os, sys, tempfile
import numpy as np, pandas as pd
sys.path.insert(0, '../deep/wick_search'); sys.path.insert(0, os.getcwd())
import engine as E, common as cm, wick_deep_logger as w
ok = True
def check(n, c, x=''):
    global ok; ok &= bool(c); print('PASS' if c else 'FAIL', n, x, flush=True)
A = E.GRID[json.load(open('../deep/wick_search/picks.json'))['A']]
check('plan rule = pick A', A == (1, ('pct', 4), 120, 1.0) and (w.DROP, w.HOLD, w.THROUGH) == (.04, 120, 1e-4))
check('coins = research coins without MATIC', set(w.COINS) == set(E.OLD + E.NEW) - {'MATIC'} and len(w.COINS) == 19)
# 1. full replay on Phemex prices
B = {c: E.load(c, 'phemex') for c in E.NEW}; T = E.trades(B, E.NEW, A, t0=E.T23); n = bad = 0; rows = []; lows = {}; worst = 0.
for c in E.NEW:
    b = B[c]; bars = list(zip(b['t'].tolist(), *(b[k].tolist() for k in 'ohlc'), [1.0] * len(b['t'])))
    f, _, o = w.replay(bars, E.T23, bars[-1][0] + 60); r = T[T.coin == c]
    n += len(f); same = [x['ts'] for x in f] == r.t.tolist() and [x['exit_ts'] for x in f] == r.x.tolist(); bad += not same
    if same: worst = max([worst] + [abs(x['net'] - y) for x, y in zip(f, r.net)] + [abs(min(v for _, v in x['lows']) - y) for x, y in zip(f, r.mae) if x['reason'] == 'time'])
    for x in f:
        k = (c, w.iso(x['ts'])); lows[k] = x['lows']; rows.append(dict(coin=c, fill_minute=k[1], exit_minute=w.iso(x['exit_ts']), net_bp=x['net'], worst_open_pct=0))
check('replay = research on 17 coins, 2023-26', bad == 0 and worst < 1e-6, f'{n} trades, coins different {bad}, max difference {worst:.1e} bp')
w.COINS.append('MATIC')
d = T.sort_values('t'); m1, t1 = E.ct(d.net, d.day); t2 = w.day_t([r['net_bp'] for r in rows], [r['fill_minute'][:10] for r in rows])
check('day-clustered t = research', abs(t1 - t2) < 1e-9, f'{t2:.3f}')
tk, tot, dd, odd, hit = w.portfolio(rows, lows)
# the research code (cap.py) with the logger's fixed coin order for trades that fill in the same minute
src = open('../deep/wick_search/cap.py').read(); ns = {**vars(E), 'B': B, 'H_': E.H_}; exec(src[src.index('def prep'):src.index('for nm,p in')], ns)
T26 = w.unix('2026-12-01'); D_, L_ = ns['prep'](E.NEW, A, E.T23, T26); rank = D_.coin.map(w.COINS.index).to_numpy(float)
class Fixed:
    def random(self, n): return rank
q = ns['run'](D_, L_, 5, E.T23, T26, Fixed())
check('portfolio (max 5 open) = research with the same tie order', len(tk) == q[0] and abs(tot - q[2]) < .01 and abs(dd - q[3] / 50) < .01 and abs(odd - q[4] / 50) < .01,
      f'logger {len(tk)} trades ${tot:.2f} {dd:.2f}% {odd:.2f}% | research {q[0]} ${q[2]:.2f} {q[3]/50:.2f}% {q[4]/50:.2f}%')
w.COINS.remove('MATIC')
# 2. live downloads, in steps and at once, around 2025-10-10
def live(steps):
    with tempfile.TemporaryDirectory() as t:
        cm.save_json(t + '/config.json', {'start': '2025-10-06'})
        with contextlib.redirect_stdout(io.StringIO()):
            for s in steps:
                try: w.update(t, now=w.unix(s), coins=CS)
                except SystemExit: pass
            z = io.StringIO()
            with contextlib.redirect_stdout(z): w.status(t)
        return [{k: r[k] for k in r if k != 'logged_at'} for r in cm.load_csv(t + '/trades.csv')], z.getvalue(), cm.load_json(t + '/state.json')
CS = ['ETH', 'SOL', 'DOGE', 'ATOM', 'FIL']
a, sa, st = live(['2025-10-08 09:00:00', '2025-10-10 21:30:00', '2025-10-10 22:05:00', '2025-10-14 12:00:00', '2025-10-20 00:00:00']); b, _, _ = live(['2025-10-20 00:00:00'])
check('weekly steps (two stops mid-trade) = one long update', a == b and len(a) > 0, f'{len(a)} trades')
r = T[(T.t >= w.unix('2025-10-06')) & (T.t < w.unix('2025-10-19 20:00:00')) & T.coin.isin(CS)]; got = {(x['coin'], x['fill_minute']): float(x['net_bp']) for x in a}
want = {(c, w.iso(t)): x for c, t, x in zip(r.coin, r.t, r.net)}
check('live trades contain the research trades', all(k in got and abs(got[k] - v) < .01 for k, v in want.items()) and len(want) > 0, f'{len(want)} research, {len(got)} logged (logger also sees days without a Binance signal, and ETH/SOL)')
check('all coins up to date', all(w.iso(s['cursor']) >= '2025-10-19 23' for s in st.values()), {k: (w.iso(s['cursor']), s['missing_minutes']) for k, s in st.items()}); print(sa)
# 3. gates
S = dt.date(2027, 1, 1)
def g(net, every=1, today=None):
    q = [dict(coin='BTC', fill_minute=f'{S + dt.timedelta(days=i // every)} 0{i % every}:00:00', exit_minute=f'{S + dt.timedelta(days=i // every)} 0{i % every}:30:00', net_bp=x) for i, x in enumerate(net)]
    return w.gates(q, S, today or S + dt.timedelta(days=len(net) // every))
al = lambda m, n: [m + (60 if i % 2 else -60) for i in range(n)]
for nm, v, exp in (('99 losing: running', g(al(-5, 99)), 'RUN'), ('100 below 0: stop', g(al(-5, 100)), 'STOP'), ('100 at 0: running', g(al(0, 100)), 'RUN'), ('200 at 29: stop', g(al(29, 200)), 'STOP'),
                   ('200 at 30: running', g(al(30, 200)), 'RUN'), ('200 at 90: keep', g(al(90, 200)), 'KEEP'), ('200 at 89: running', g(al(89, 200)), 'RUN'), ('400 at 89: stop', g(al(89, 400)), 'STOP'),
                   ('drawdown -24.9%: running', g([-1245.] * 10), 'RUN'), ('drawdown -25%: stop', g([-1250.] * 10), 'STOP'), ('24 trades in a year: stop', g(al(90, 24), today=S + dt.timedelta(days=365)), 'STOP'),
                   ('25 trades in a year: running', g(al(90, 25), today=S + dt.timedelta(days=365)), 'RUN')): check('gate: ' + nm, v.startswith(exp), '-> ' + v)
with tempfile.TemporaryDirectory() as t:
    def refuses(x):
        try: w.start(t, x); return False
        except SystemExit: return True
    check('start refuses today, accepts tomorrow once', refuses(str(dt.datetime.now(dt.timezone.utc).date())) and not refuses(None) and refuses(None))
print('ALL PASS' if ok else 'SOME CHECKS FAILED')
