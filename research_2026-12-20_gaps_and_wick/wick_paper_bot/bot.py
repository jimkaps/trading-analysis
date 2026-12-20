"""Live PAPER bot for the wick catcher mix: original on ETH+SOL, deep on 16 coins with at most 2 open. Public Phemex data only: no keys, no account, no order code.

  python bot.py            run (normally as the systemd user service wick-paper)
  python bot.py --status   results so far

Files in data/: trades.csv (finished trades), events.log, equity.csv (every 10 minutes), state.json."""
import asyncio, csv, datetime as dt, json, os, sys, time, urllib.request
from engine import Engine, SIZE, CAP, ORIGINAL, DEEP

ORIG_COINS = ['ETH', 'SOL']
DEEP_COINS = 'BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX'.split()
COINS = ORIG_COINS + DEEP_COINS
RULES = {c: ORIGINAL if c in ORIG_COINS else DEEP for c in COINS}
START = (len(ORIG_COINS) + CAP) * SIZE
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('WICK_DATA', os.path.join(HERE, 'data'))
WS, REST = 'wss://ws.phemex.com', 'https://api.phemex.com'
F = ['rule', 'coin', 'fill_ts', 'exit_ts', 'ref', 'limit', 'exit', 'reason', 'net_bp', 'usd', 'worst_open_pct', 'usdt_below_60s', 'after_gap']


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


def path(n):
    return os.path.join(DATA, n)


def append(n, line, header=None):
    new = not os.path.exists(path(n))
    with open(path(n), 'a', encoding='utf-8') as f:
        f.write((header + '\n' if new and header else '') + line + '\n')


def save(n, obj):
    with open(path(n) + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(path(n) + '.tmp', path(n))


def load_trades():
    if not os.path.exists(path('trades.csv')):
        return []
    out = []
    for r in csv.DictReader(open(path('trades.csv'), encoding='utf-8')):
        out.append({k: (v if k in ('rule', 'coin', 'reason') else v == 'True' if k == 'after_gap' else float(v)) for k, v in r.items()})
    return out


def rest(u):
    q = urllib.request.Request(REST + u, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(q, timeout=10).read())


def sell_price(coin):
    """Average price of selling SIZE into the live order book."""
    bids = rest(f'/md/v2/orderbook?symbol={coin}USDT')['result']['orderbook_p']['bids']
    left, qty = SIZE, 0.0
    for p, q in bids:
        p, q = float(p), float(q)
        take = min(left, p * q)
        left, qty = left - take, qty + take / p
        if left <= 0:
            return SIZE / qty
    raise RuntimeError('order book too thin')


def klines(coin, a, b):
    out = []
    while a < b:
        e = min(a + 60_000, b)
        j = rest(f'/exchange/public/md/v2/kline/list?symbol={coin}USDT&resolution=60&from={a}&to={e}')
        if j.get('code') != 0:
            raise RuntimeError(f'kline error {j.get("code")}')
        out += [(int(r[0]), *(float(r[k]) for k in (3, 4, 5, 6, 7))) for r in j['data']['rows'] if a <= int(r[0]) < e]
        a = e
    return sorted(out)


class Bot:
    def __init__(self):
        os.makedirs(DATA, exist_ok=True)
        self.e = Engine(COINS, self.log, RULES)
        self.meta = dict(started=time.time(), low_dd=0.0, peak=0.0, offline_s=0.0, last_ok=None)
        self.offset, self.last_msg, self.dirty, self.need = 0.0, 0.0, True, {}      # need: coin -> [reconnect time, trades held back]
        if os.path.exists(path('state.json')):
            d = json.load(open(path('state.json'), encoding='utf-8'))
            self.meta.update(d['meta'])
            self.e.restore(d['engine'], load_trades())
            # a trade written just before a crash may still be in the saved positions
            done = {(t['coin'], round(t['fill_ts'], 3)) for t in self.e.trades}
            self.e.pos = {c: p for c, p in self.e.pos.items() if (c, round(p['ts'], 3)) not in done}
            if self.e.n_deep() < CAP:
                self.e.full_since = None
        self.saved = len(self.e.trades)

    def now(self):
        return time.time() + self.offset                   # exchange time

    def log(self, kind, coin, ts, txt):
        line = f'{iso(ts)} {kind} {coin} {txt}'
        append('events.log', line)
        print(line, flush=True)
        self.dirty = True

    def flush(self):
        for t in self.e.trades[self.saved:]:
            append('trades.csv', ','.join(str(t[k]) for k in F), ','.join(F))
        self.saved = len(self.e.trades)
        self.meta['watching'] = sum(s['ref'] is not None for s in self.e.s.values())
        save('state.json', dict(meta=self.meta, engine=self.e.state()))
        self.dirty = False

    def message(self, m):
        if 'dts' in m:
            self.offset = m['dts'] / 1e9 - time.time()
        if 'trades_p' not in m:
            return
        c, snap = m['symbol'][:-4], m['type'] == 'snapshot'
        tr = sorted(((int(t[0]) / 1e9, float(t[2]), float(t[3])) for t in m['trades_p']), key=lambda t: t[0])
        self.last_msg = time.time()
        if c in self.need:                                 # wait for the catch-up, then play these
            if snap:
                self.need[c][0] = self.now()
                self.need[c][1].clear()
            else:
                self.need[c][1] += tr
            return
        if not snap:
            for t in tr:
                self.e.on_trade(c, *t)
            return
        s, last = self.e.s[c], self.e.s[c]['ts']
        gap = self.now() - last
        if s['m'] is not None and tr and tr[0][0] <= last and gap < 60:
            for t in tr:                                   # short break, nothing lost: replay the missed trades
                if t[0] > last:
                    self.e.on_trade(c, *t)
            return
        self.e.reset_feed(c)                               # longer break: new orders start with the next minute
        if c in self.e.pos:
            self.need[c] = [self.now(), []]                # exits are caught up from 1-minute bars
        if tr and c not in self.e.pos:
            self.e.on_trade(c, *tr[-1], entries=False)

    async def catch_up(self):
        for c, (since, held) in list(self.need.items()):
            p = self.e.pos.get(c)
            if not p:
                self.need.pop(c)
                continue
            if self.now() < (since // 60 + 1) * 60 + 5:
                continue                                   # wait until the reconnect minute is a finished bar
            b = await asyncio.to_thread(klines, c, (p['n_min']) * 60, int(since // 60 + 1) * 60)
            if self.need.get(c, [0])[0] != since:
                continue                                   # another break meanwhile: start again
            self.e.catch_up(c, b)
            self.need.pop(c)
            for t in held:
                if t[0] >= int(since // 60 + 1) * 60:
                    self.e.on_trade(c, *t)
            self.dirty = True
            self.log('NOTE', c, self.now(), f'caught up {len(b)} minutes after a break')

    async def exits(self):
        for c in self.e.due(self.now()):
            if c in self.need:
                continue
            px = await asyncio.to_thread(sell_price, c)
            if c in self.e.pos:
                self.e.close(c, self.now(), px, 'time')

    async def timer(self):
        t_save = t_eq = 0
        while True:
            await asyncio.sleep(1)
            try:
                ok = time.time() - self.last_msg < 90
                if ok:
                    await self.catch_up()
                    await self.exits()
                    if self.meta['last_ok'] and time.time() - self.meta['last_ok'] > 90:
                        self.meta['offline_s'] += time.time() - self.meta['last_ok']
                        self.log('NOTE', '-', self.now(), f'was offline for {(time.time() - self.meta["last_ok"]) / 60:.1f} minutes')
                    self.meta['last_ok'] = time.time()
                r = self.e.realised()
                self.meta['peak'] = max(self.meta['peak'], r)
                self.meta['low_dd'] = min(self.meta['low_dd'], r + self.e.open_usd() - self.meta['peak'])
                if self.dirty or time.time() - t_save > 60:
                    self.flush()
                    t_save = time.time()
                if time.time() - t_eq > 600:
                    append('equity.csv', f'{iso(self.now())},{START + r:.2f},{START + r + self.e.open_usd():.2f},{len(self.e.pos)}', 'time_utc,closed,with_open,open_positions')
                    t_eq = time.time()
            except Exception as x:
                print('timer problem:', repr(x)[:200], flush=True)
                await asyncio.sleep(3)

    async def feed(self):
        import websockets
        wait = 1
        while True:
            try:
                async with websockets.connect(WS, max_size=None, ping_interval=None, open_timeout=20) as w:
                    for i, c in enumerate(COINS):
                        await w.send(json.dumps(dict(id=i + 1, method='trade_p.subscribe', params=[c + 'USDT'])))
                    print(iso(self.now()), 'connected', flush=True)
                    t_ping = self.last_msg = time.time()
                    while True:
                        if time.time() - self.last_msg > 60:
                            raise ConnectionError('no trades for 60 seconds')
                        if time.time() - t_ping > 10:
                            await w.send(json.dumps(dict(id=0, method='server.ping', params=[])))
                            t_ping = time.time()
                        try:
                            m = json.loads(await asyncio.wait_for(w.recv(), 10))
                        except asyncio.TimeoutError:
                            continue
                        if m.get('error'):
                            raise ConnectionError(f'feed error {m["error"]}')
                        self.message(m)
                        wait = 1
            except Exception as x:
                print(iso(self.now()), 'feed lost:', repr(x)[:200], f'; retry in {wait}s', flush=True)
                await asyncio.sleep(wait)
                wait = min(wait * 2, 60)

    async def run(self):
        print(f'PAPER bot: original on {len(ORIG_COINS)} coins, deep on {len(DEEP_COINS)} coins (max {CAP} open), ${SIZE:.0f} a trade.' 
          ' No orders are sent anywhere.', flush=True)
        await asyncio.gather(self.feed(), self.timer())


def status():
    if not os.path.exists(path('state.json')):
        raise SystemExit('The bot has not run yet.')
    d, T = json.load(open(path('state.json'), encoding='utf-8')), load_trades()
    m, pos = d['meta'], d['engine']['pos']
    age = time.time() - os.path.getmtime(path('state.json'))
    r = sum(t['usd'] for t in T)
    o = sum((p['last'] / p['lim'] - 1) * SIZE for p in pos.values())
    up = time.time() - (m['last_ok'] or 0) < 120 and age < 120
    print(f'WICK MIX PAPER BOT (original + deep max {CAP})   {"RUNNING" if up else "NOT RUNNING OR OFFLINE"}, since {iso(m["started"])} UTC, offline in total {m["offline_s"] / 3600:.1f} h')
    print(f'Buy orders waiting (pretend) on {m.get("watching", 0)} of {len(COINS)} coins')
    print(f'Paper account ${START + r + o:,.2f} (started with ${START:,.0f}): closed {r:+.2f}, open {o:+.2f}, worst drawdown with open trades {m["low_dd"]:.2f}')
    if T:
        for k in ('original', 'deep'):
            q = [t['net_bp'] for t in T if t['rule'] == k]
            if q:
                print(f'  {k:8}: {len(q)} trades, average {sum(q) / len(q) / 100:+.2f}%, ${sum(q) / 1e4 * SIZE:+.2f}')
        n = [t['net_bp'] for t in T]
        print(f'{len(T)} trades on {len({iso(t["fill_ts"])[:10] for t in T})} days, average {sum(n) / len(n) / 100:+.2f}%, win rate {sum(x > 0 for x in n) / len(n):.0%}')
        for t in T[-10:]:
            print(f'  {iso(t["fill_ts"])} {t["rule"]:8} {t["coin"]:5} {t["reason"]:7} {t["net_bp"] / 100:+6.2f}%  worst while open {t["worst_open_pct"]:.1f}%' + ('  (after a break)' if t['after_gap'] else ''))
    else:
        print('No finished trades yet. Original: a few days a month; deep: crash days only.')
    for c, p in pos.items():
        print(f'  OPEN {p["rule"]} {c} since {iso(p["ts"])}, {(p["last"] / p["lim"] - 1) * 100:+.1f}%, minute {p["n"]} of {p["hold"]}')


if __name__ == '__main__':
    status() if '--status' in sys.argv else asyncio.run(Bot().run())
