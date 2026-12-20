"""Paper-test logger: crypto wick catcher. Rules and gates are frozen in PAPER_TEST_WICK_CATCHER.md.

  python wick_logger.py start [YYYY-MM-DD]   set the start date once (UTC, must be in the future; default tomorrow)
  python wick_logger.py update               fetch new 1-minute bars, log fills, confirm Binance fills on trade data
  python wick_logger.py status               score the log against the stop/keep rules

PAPER ONLY: reads public prices, has no keys and no order code. It replays history, so it need not run continuously:
a missed day is caught up by the next update.
Scored: ETH + SOL on Phemex prices. Logged only: Binance (both coins) and BTC."""
import argparse
import datetime as dt
import io
import os
import time
import zipfile

import common as cm

DROP, HOLD, COST_BP, THROUGH, LATENCY_S = 0.02, 60, 7.0, 1e-4, 1
VENUES, COINS, SCORED = ('phemex', 'binance'), ('ETHUSDT', 'SOLUSDT', 'BTCUSDT'), ('ETHUSDT', 'SOLUSDT')
FIELDS = ['venue', 'coin', 'fill_minute', 'prev_close', 'limit', 'low', 'exit_minute', 'exit_price', 'gross_bp', 'net_bp',
          'trade_check', 'fill_time', 'usdt_below_limit', 'logged_at']


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


def unix(s):
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())


# ------------------------------------------------------------------ data
def fetch(venue, coin, a, b):
    """Closed 1m bars with open time in [a, b): list of (ts, o, l, c, v), ascending."""
    out = {}
    t = a
    while t < b:
        e = min(t + 60_000, b)
        if venue == 'phemex':
            j = cm.get_json(f'https://api.phemex.com/exchange/public/md/v2/kline/list?symbol={coin}&resolution=60&from={t}&to={e}')
            if j.get('code') != 0:
                raise RuntimeError(f'phemex error: {j.get("code")} {j.get("msg")}')
            rows = [(int(r[0]), float(r[3]), float(r[5]), float(r[6]), float(r[7])) for r in j['data']['rows']]
        else:
            j = cm.get_json(f'https://fapi.binance.com/fapi/v1/klines?symbol={coin}&interval=1m&startTime={t * 1000}'
                            f'&endTime={e * 1000 - 1}&limit=1000')
            rows = [(r[0] // 1000, float(r[1]), float(r[3]), float(r[4]), float(r[5])) for r in j]
        out.update({r[0]: r for r in rows if t <= r[0] < e})
        t = e
        time.sleep(0.12)
    return [out[k] for k in sorted(out)]


def usable(bars, a, b):
    """Stop at a hole less than 24 h old so that it is retried on the next update; older holes are only counted.
    Returns (bars, end of the covered range, missing minutes skipped for good)."""
    want, missing = a, 0
    for i, r in enumerate(bars):
        if r[0] != want:
            if want > b - 86_400:
                return bars[:i], want, missing
            missing += (r[0] - want) // 60
        want = r[0] + 60
    if want < b:
        if want > b - 86_400:
            return bars, want, missing
        raise RuntimeError(f'no bars from {iso(want)} to {iso(b)}: not advancing')
    return bars, b, missing


# ------------------------------------------------------------------ rule (same logic as the backtest's fam_wick.run)
def replay(bars, cursor, end):
    """Evaluate minutes >= cursor. Returns (fills, new cursor, open fill or None).
    Bars without volume are dropped, as in the backtest."""
    b = [r for r in bars if r[4] > 0]
    fills = []
    i = 1
    while i < len(b):
        ts, o, l, c, _ = b[i]
        if ts < cursor:
            i += 1
            continue
        lim = b[i - 1][3] * (1 - DROP)
        if l <= lim * (1 - THROUGH):
            f = dict(ts=ts, prev_close=b[i - 1][3], limit=lim, low=l)
            if i + HOLD >= len(b):
                return fills, ts, f                       # still open: come back to this minute next time
            px = min(lim, o)
            f.update(exit_ts=b[i + HOLD][0], exit=b[i + HOLD][3], gross=(b[i + HOLD][3] / px - 1) * 1e4)
            fills.append(f)
            i += HOLD + 1
            cursor = f['exit_ts'] + 60
        else:
            i += 1
    return fills, max(cursor, end), None


# ------------------------------------------------------------------ Binance trade-by-trade confirmation (as Phase 0)
def confirm(coin, ts, limit):
    day = iso(ts)[:10]
    raw = cm.get(f'https://data.binance.vision/data/futures/um/daily/aggTrades/{coin}/{coin}-aggTrades-{day}.zip', timeout=180)
    t0, t1 = ts * 1000 + LATENCY_S * 1000, (ts + 60) * 1000
    last, first, below = None, None, 0.0
    with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open(z.namelist()[0]) as fh:
        for line in fh:
            p = line.split(b',')
            if not p[0].isdigit():
                continue                                  # header row
            t = int(p[5])
            if t >= t1:
                break
            px = float(p[1])
            if t < t0:
                last = px
                continue
            if px < limit:
                below += px * float(p[2])
                if first is None and px <= limit * (1 - THROUGH):
                    first = t
    if last is not None and last <= limit:
        return 'rejected', '', 0                          # price already below the limit: a post-only order is refused
    return ('confirmed', iso(first // 1000), round(below)) if first else ('not confirmed', '', round(below))


# ------------------------------------------------------------------ commands
def paths(d):
    return tuple(os.path.join(d, n) for n in ('config.json', 'state.json', 'fills.csv'))


def start(d, day):
    cfg = paths(d)[0]
    if os.path.exists(cfg):
        raise SystemExit(f'Already started: {cm.load_json(cfg)["start"]}. The plan is frozen; the start date cannot change.')
    today = dt.datetime.now(dt.timezone.utc).date()
    day = dt.date.fromisoformat(day) if day else today + dt.timedelta(days=1)
    if day <= today:
        raise SystemExit('The start date must be in the future (UTC): a forward test cannot include known prices.')
    cm.save_json(cfg, {'start': str(day), 'plan': 'PAPER_TEST_WICK_CATCHER.md', 'set_at_utc': iso(time.time())})
    print(f'Wick catcher paper test starts {day} 00:00 UTC. Write this date in PAPER_TEST_WICK_CATCHER.md.')


def update(d, now=None, trade_check=True):
    cfg, stp, log = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    now = int(now or time.time())
    end = now // 60 * 60 - 120                            # leave two minutes for the last bar to settle
    t0 = unix(c['start'])
    if end <= t0:
        print(f'The test starts {c["start"]} 00:00 UTC; nothing to log yet.')
        return
    state = cm.load_json(stp, {})
    rows = cm.load_csv(log)
    seen = {(r['venue'], r['coin'], r['fill_minute']) for r in rows}
    problems = []
    for venue in VENUES:
        for coin in COINS:
            key = f'{venue}:{coin}'
            s = state.get(key, {'cursor': t0, 'missing_minutes': 0})
            try:
                while s['cursor'] < end:                  # at most 10 days per step, so a long catch-up keeps its progress
                    cur = s['cursor']
                    stop = min(end, cur + 10 * 86_400)
                    a = cur - 3600
                    bars, upto, miss = usable(fetch(venue, coin, a, stop), a, stop)
                    fills, new, opened = replay(bars, cur, upto)
                    for f in fills:
                        k = (venue, coin, iso(f['ts']))
                        if k in seen:
                            continue
                        seen.add(k)
                        rows.append(dict(venue=venue, coin=coin, fill_minute=k[2], prev_close=f['prev_close'],
                                         limit=round(f['limit'], 6), low=f['low'], exit_minute=iso(f['exit_ts']),
                                         exit_price=f['exit'], gross_bp=round(f['gross'], 2),
                                         net_bp=round(f['gross'] - COST_BP, 2),
                                         trade_check='pending' if venue == 'binance' else '1m bars only', logged_at=iso(now)))
                        print(f'  new fill: {venue} {coin} {k[2]}  net {f["gross"] - COST_BP:+.0f} bp')
                    s = {'cursor': new, 'missing_minutes': s['missing_minutes'] + miss,
                         'open_since': iso(opened['ts']) if opened else None}
                    rows.sort(key=lambda r: (r['fill_minute'], r['venue'], r['coin']))
                    cm.save_csv(log, rows, FIELDS)        # log first, then the cursor: a crash can only cause a repeat
                    state[key] = s
                    cm.save_json(stp, state)
                    if new < stop:
                        break                             # open position or a fresh data hole: resume from here next time
            except (RuntimeError, cm.NotPublished) as e:
                problems.append(f'{key}: {e}')
    if trade_check:
        for r in rows:
            if r['trade_check'] == 'pending':
                try:
                    r['trade_check'], r['fill_time'], r['usdt_below_limit'] = confirm(r['coin'], unix(r['fill_minute']), float(r['limit']))
                except cm.NotPublished:
                    continue                              # the daily file appears about a day later
                except RuntimeError as e:
                    problems.append(f'trade check {r["coin"]} {r["fill_minute"]}: {e}')
        cm.save_csv(log, rows, FIELDS)
    behind = [f'{k} at {iso(s["cursor"])}' for k, s in state.items() if s['cursor'] < end and not s.get('open_since')]
    if behind:
        problems.append('not up to date (will retry next time): ' + ', '.join(behind))
    for p in problems:
        print('  WARNING', p)
    print(f'Updated to {iso(end)} UTC. {len(rows)} fills logged on all venues and coins.')
    if problems:
        raise SystemExit(1)


def gates(fills, start_day, today):
    """fills: [(date, net_bp)] in order, scored group only. Returns (verdict, alarms)."""
    net = [x for _, x in fills]
    alarms = [f'{d}: {x / 100:+.1f}% on one fill: pause and review the data' for d, x in fills if x < -1000]
    events = []                                           # (date, verdict): the earliest decisive one counts
    cum = 0
    for k, (d, x) in enumerate(fills, 1):
        cum += x / 100
        if k < 40 and cum <= -25:
            events.append((d, f'STOP: cumulative {cum:.1f}% at fill {k} (limit -25% before fill 40)'))
            break
        if k == 50 and cm.mean(net[:50]) < 10:
            events.append((d, f'STOP: average {cm.mean(net[:50]):+.1f} bp at fill 50 (needs +10)'))
            break
        if k == 60:
            m, t = cm.mean(net[:60]), cm.tstat(net[:60])
            if m >= 35 and t >= 1.65:
                events.append((d, f'KEEP: average {m:+.1f} bp, t {t:.2f} at fill 60'))
                break
            if m <= 0:
                events.append((d, f'STOP: average {m:+.1f} bp at fill 60'))
                break
        if k == 100:
            m = cm.mean(net[:100])
            events.append((d, f'{"KEEP" if m >= 35 else "STOP"}: average {m:+.1f} bp at fill 100 (needs +35)'))
            break
    day = start_day + dt.timedelta(days=365)
    while day <= today:                                   # any rolling 12 months inside the test
        n = sum(day - dt.timedelta(days=365) <= d < day for d, _ in fills)
        if n < 10:
            events.append((day, f'STOP: only {n} fills in the 12 months to {day} (needs 10)'))
            break
        day += dt.timedelta(days=1)
    return (min(events, key=lambda e: e[0])[1] if events else 'RUNNING: no stop or keep rule reached'), alarms


def status(d):
    cfg, stp, log = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    rows = cm.load_csv(log)
    state = cm.load_json(stp, {})
    start_day = dt.date.fromisoformat(c['start'])
    scored = [r for r in rows if r['venue'] == 'phemex' and r['coin'] in SCORED]
    fills = [(dt.date.fromisoformat(r['fill_minute'][:10]), float(r['net_bp'])) for r in scored]
    cur = [s['cursor'] for k, s in state.items() if k.split(':')[0] == 'phemex' and k.split(':')[1] in SCORED]
    covered = dt.datetime.fromtimestamp(min(cur), dt.timezone.utc).date() if cur else start_day
    verdict, alarms = gates(fills, start_day, covered)
    print(f'WICK CATCHER paper test, started {c["start"]}, prices to {iso(min(cur)) if cur else "-"} UTC')
    print(f'\n  {verdict}\n')
    for a in alarms:
        print('  ALARM', a)
    print(f'{"":26}fills   avg net      t   sum %   worst')
    for label, v, cs in (('SCORED Phemex ETH+SOL', 'phemex', SCORED), ('  Phemex ETH', 'phemex', ('ETHUSDT',)),
                         ('  Phemex SOL', 'phemex', ('SOLUSDT',)), ('logged Phemex BTC', 'phemex', ('BTCUSDT',)),
                         ('logged Binance ETH+SOL', 'binance', SCORED), ('logged Binance BTC', 'binance', ('BTCUSDT',))):
        x = [float(r['net_bp']) for r in rows if r['venue'] == v and r['coin'] in cs]
        if x:
            print(f'{label:26}{len(x):5} {cm.mean(x):+7.1f} bp {cm.tstat(x):6.2f} {sum(x) / 100:+7.1f} {min(x) / 100:+6.1f}%')
        else:
            print(f'{label:26}    0')
    b = [r['trade_check'] for r in rows if r['venue'] == 'binance']
    if b:
        print('Binance trade check:', ', '.join(f'{b.count(k)} {k}' for k in sorted(set(b))))
    for k, s in state.items():
        if s.get('open_since'):
            print(f'open now: {k} since {s["open_since"]}')
        if s.get('missing_minutes'):
            print(f'missing price minutes: {k} {s["missing_minutes"]}')
    print('Backtest for comparison (2023-26, Phemex): ETH +74 bp, SOL +68 bp a fill; about 30-65 fills a year.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['start', 'update', 'status'])
    p.add_argument('date', nargs='?')
    a = p.parse_args()
    D = os.path.join(cm.HERE, 'wick_log')
    if a.cmd == 'start':
        start(D, a.date)
    elif a.cmd == 'update':
        update(D)
    else:
        status(D)
