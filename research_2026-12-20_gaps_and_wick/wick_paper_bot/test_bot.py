"""Plays real Binance trades from the 4 December 2026 crash (to 01:30 the next day) through the bot and compares with the 1-minute rule. Needs internet."""
import io, json, os, sys, tempfile, zipfile, urllib.request, heapq, asyncio, time
sys.path.insert(0, '../paper_tests'); os.environ['WICK_DATA'] = tempfile.mkdtemp()
import engine, bot, wick_deep_logger as w, wick_logger as wo
from engine import Engine
ok = True
def check(n, c, x=''):
    global ok; ok &= bool(c); print('PASS' if c else 'FAIL', n, x, flush=True)
COINS = ['ETH', 'SOL', 'BNB', 'XRP', 'DOGE', 'ADA', 'LINK', 'DOT', 'ATOM', 'NEAR', 'UNI', 'AAVE']
T0, T1 = w.unix('2026-12-04 21:00:00'), w.unix('2026-12-05 01:30:00')
def ticks(c, day='2026-12-04'):
    u = f'https://data.binance.vision/data/futures/um/daily/aggTrades/{c}USDT/{c}USDT-aggTrades-{day}.zip'
    if day == '2026-12-04': o0 = ticks(c, '2026-12-05')
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u, timeout=120).read())); o = []
    for l in z.open(z.namelist()[0]):
        p = l.split(b',')
        if p[0].isdigit() and T0 <= int(p[5]) / 1000 < T1: o.append((int(p[5]) / 1000, c, float(p[1]), float(p[2])))
    return o + o0 if day == '2026-12-04' else o
K = {c: ticks(c) for c in COINS}; ALL = list(heapq.merge(*K.values())); print(len(ALL), 'real trades,', len(COINS), 'coins')
def bars(c):
    b = {}
    for ts, _, p, q in K[c]:
        m = int(ts // 60) * 60; x = b.get(m); b[m] = (m, p, p, p, p, q) if x is None else (m, x[1], max(x[2], p), min(x[3], p), p, x[5] + q)
    return [b[k] for k in sorted(b)]
BARS = {c: bars(c) for c in COINS}
def play(cap, lat, coins=COINS):
    engine.CAP, engine.LAT = cap, lat; e = Engine(coins); lastpx = {}
    for ts, c, p, q in ALL:
        if c not in coins: continue
        for d in e.due(ts): e.close(d, (e.pos[d]['n_min'] + 1) * 60 - .001, e.pos[d]['last'], 'time')
        e.on_trade(c, ts, p, q)
    return e
e = play(99, 0); A = sorted((t['coin'], w.iso(t['fill_ts'])[:16], t['reason'], round(t['net_bp'], 2)) for t in e.trades)
B = sorted((c, w.iso(f['ts'])[:16], f['reason'], round(f['net'], 2)) for c in COINS for f in w.replay(BARS[c], T0, T1)[0])
check('no cap, no delay: same trades as the 1-minute rule', A == B and len(A) > 5, f'{len(A)} trades'); [print('   differs', x) for x in set(A) ^ set(B)]
e = play(5, 1.0); mx = cur = 0
for _, k in sorted([(t['fill_ts'], 1) for t in e.trades] + [(p['ts'], 1) for p in e.pos.values()] + [(t['exit_ts'], -1) for t in e.trades]): cur += k; mx = max(mx, cur)
check('cap 5 with 1 s delay', 5 <= mx <= 8, f'most open at once {mx}, {len(e.trades)} trades'); [print('  ', t['coin'], w.iso(t['fill_ts']), t['reason'], round(t['net_bp']), 'bp, could have bought $', round(t['usdt_below_60s'])) for t in e.trades]
# the whole bot: stop it in the middle of open trades for 20 minutes, restart from disk, catch up from bars
def msg(c, tr, kind='incremental'): return dict(symbol=c + 'USDT', type=kind, dts=int(tr[-1][0] * 1e9), trades_p=[[int(t * 1e9), 'Buy', str(p), str(q)] for t, _, p, q in reversed(tr)])
def whole(gaps):
    for f in os.listdir(bot.DATA): os.remove(bot.path(f))
    engine.CAP = bot.CAP = 99; engine.LAT = 0; bot.COINS[:] = COINS; b = bot.Bot(); clock = [T0]; b.now = lambda: clock[0]; b.log = lambda *a: None; b.e.log = lambda *a: None
    bot.klines = lambda c, a, z: [x for x in BARS[c] if a <= x[0] < z]; bot.sell_price = lambda c: b.e.pos[c]['last']
    async def go():
        nonlocal b
        for ts, c, p, q in ALL:
            if any(x <= ts < y for x, y in gaps): continue
            for x, y in gaps:
                if clock[0] < x and ts >= y:               # restart from the saved files
                    b.flush(); n = bot.Bot(); n.now = b.now; n.log = b.log; n.e.log = b.log; b = n
                    clock[0] = ts
                    for k in COINS:
                        s = [t for t in K[k] if t[0] < ts][-1000:]; b.message(msg(k, s, 'snapshot'))
            if int(ts) != int(clock[0]): clock[0] = ts; await b.catch_up(); await b.exits()
            clock[0] = ts; b.message(msg(c, [(ts, c, p, q)]))
        b.flush()
    asyncio.run(go()); return b
engine.CAP = 99
b = whole([]); C = sorted((t['coin'], w.iso(t['fill_ts'])[:16], t['reason']) for t in b.e.trades); ORIG = sorted((c, w.iso(f['ts'])[:16], 'time', round(f['gross'] - 7, 2)) for c in ('ETH', 'SOL') for f in wo.replay([(b[0], b[1], b[3], b[4], b[5]) for b in BARS[c]], T0, T1)[0])
def mixed(e): return sorted((t['coin'], w.iso(t['fill_ts'])[:16], t['reason'], round(t['net_bp'], 2)) for t in e.trades)
engine.CAP, engine.LAT = 99, 0; e = Engine(COINS, rules=bot.RULES); lastpx = {}
for ts, c, p, q in ALL:
    for d in e.due(ts): e.close(d, (e.pos[d]['n_min'] + 1) * 60 - .001, e.pos[d]['last'], 'time')
    e.on_trade(c, ts, p, q)
got = [x for x in mixed(e) if x[0] in ('ETH', 'SOL')]
ok_o = [a[:3] for a in got] == [b[:3] for b in ORIG] and all(abs(a[3] - b[3]) < 15 for a, b in zip(got, ORIG))
check('original rule on ETH+SOL = paper-test logger', ok_o and len(ORIG) > 0, f'{len(got)} vs {len(ORIG)} trades {got} {ORIG}')
engine.CAP, engine.LAT = 2, 1.0; e = Engine(COINS, rules=bot.RULES)
for ts, c, p, q in ALL:
    for d in e.due(ts): e.close(d, (e.pos[d]['n_min'] + 1) * 60 - .001, e.pos[d]['last'], 'time')
    e.on_trade(c, ts, p, q)
ev = sorted([(t['fill_ts'], 1) for t in e.trades if t['rule'] == 'deep'] + [(t['exit_ts'], -1) for t in e.trades if t['rule'] == 'deep'])
mx = cur = 0
for _, k in ev: cur += k; mx = max(mx, cur)
check('mix: deep max 2 with 1 s delay, original unaffected', 2 <= mx <= 4 and [x[:3] for x in mixed(e) if x[0] in ('ETH', 'SOL')] == [b[:3] for b in ORIG], f'most deep open {mx}; trades {[(t["rule"], t["coin"], round(t["net_bp"])) for t in e.trades]}')
B = sorted([x for x in B if x[0] not in ('ETH', 'SOL')] + [x for x in ORIG])
check('whole bot without a break = the rule', C == sorted(x[:3] for x in B), f'{len(C)} trades, {sum(x[2] == "time" for x in C)} of them 120-minute exits')
g = (w.unix('2026-12-04 22:55:20'), w.unix('2026-12-04 23:05:40')); b = whole([g]); got = {(t['coin'], w.iso(t['fill_ts'])[:16]): t for t in b.e.trades}
before = [x for x in B if w.unix(x[1] + ':00') < g[0] - 60]
bad = [(x, got.get(x[:2]) and (got[x[:2]]['reason'], round(got[x[:2]]['net_bp'], 1))) for x in before if x[:2] not in got or got[x[:2]]['reason'] != x[2] or abs(got[x[:2]]['net_bp'] - x[3]) > 15]
check('10-minute break and restart with open trades: same exits', not bad and len(before) > 3, f'{len(before)} trades open or done before the break, {sum(t["after_gap"] for t in b.e.trades)} crossed it {bad}')
bot.status(); print('ALL PASS' if ok else 'SOME CHECKS FAILED')
