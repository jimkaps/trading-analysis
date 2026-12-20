"""Paper-test logger: deep wick catcher (19 coins). Rules and gates are frozen in PAPER_TEST_WICK_DEEP.md.

  python wick_deep_logger.py start [YYYY-MM-DD]   set the start date once (UTC, must be in the future; default tomorrow)
  python wick_deep_logger.py update               fetch new 1-minute bars and log finished trades
  python wick_deep_logger.py status               score the log against the stop/keep rules

PAPER ONLY: reads public Phemex prices, has no keys and no order code. It replays history, so a missed week is caught up."""
import argparse
import datetime as dt
import math
import os
import time

import common as cm
from wick_logger import iso, unix

COINS = 'BTC ETH SOL BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX'.split()
DROP, HOLD, THROUGH, MAX_GAP = 0.04, 120, 1e-4, 660
COST_LIMIT, COST_TIME = 2.0, 7.0
CAP, SIZE = 5, 1000.0
PLAN = 'PAPER_TEST_WICK_DEEP.md'
FIELDS = ['coin', 'fill_minute', 'prev_close', 'limit', 'low', 'exit_minute', 'exit_price', 'reason', 'net_bp', 'worst_open_pct', 'logged_at']
PATH_F = ['coin', 'fill_minute', 'lows_pct']              # minute offset:low in % of the entry, for the open drawdown


# ------------------------------------------------------------------ data
def fetch(coin, a, b):
    """Closed 1m bars with open time in [a, b): (ts, o, h, l, c, v), ascending."""
    out, t = {}, a
    while t < b:
        e = min(t + 60_000, b)
        j = cm.get_json(f'https://api.phemex.com/exchange/public/md/v2/kline/list?symbol={coin}USDT&resolution=60&from={t}&to={e}')
        if j.get('code') != 0:
            raise RuntimeError(f'phemex error: {j.get("code")} {j.get("msg")}')
        for r in j['data']['rows']:
            if t <= int(r[0]) < e:
                out[int(r[0])] = (int(r[0]), *(float(r[k]) for k in (3, 4, 5, 6, 7)))
        t = e
        time.sleep(0.12)
    return [out[k] for k in sorted(out)]


def usable(bars, a, b):
    """Stop before a hole of 5+ minutes that is less than 24 h old, so that it is retried; older or smaller holes are only counted."""
    want, missing = a, 0
    for i, r in enumerate(bars + [(b,)]):
        hole = (r[0] - want) // 60
        if hole >= 5 and want > b - 86_400:
            return bars[:i], want, missing
        missing += max(hole, 0)
        want = r[0] + 60
    return bars, b, missing


# ------------------------------------------------------------------ rule (same logic as deep/wick_search/engine.py, pick A)
def replay(bars, cursor, end):
    """Evaluate minutes >= cursor. Returns (finished trades, new cursor, open fill or None). Bars without volume are dropped."""
    b = [r for r in bars if r[5] > 0]
    out, i = [], 1
    while i < len(b):
        ts, o, h, l, c, _ = b[i]
        ref = b[i - 1][4]
        lim = ref * (1 - DROP)
        if ts < cursor or ts - b[i - 1][0] > MAX_GAP or l > lim * (1 - THROUGH):
            i += 1
            continue
        f = dict(ts=ts, prev_close=ref, limit=lim, low=l)
        lows, done = [(0, l)], None
        for k in range(i + 1, min(i + HOLD, len(b) - 1) + 1):
            lows.append(((b[k][0] - ts) // 60, b[k][3]))
            if b[k][2] >= ref * (1 + THROUGH):
                done = (k, ref, 'bounce', COST_LIMIT)
                break
            if k == i + HOLD:
                done = (k, b[k][4], 'time', COST_TIME)
        if not done:
            return out, ts, f                             # still open: come back to this minute next time
        k, px, why, cost = done
        f.update(exit_ts=b[k][0], exit=px, reason=why, net=(px / lim - 1) * 1e4 - cost,
                 lows=[(m, (x / lim - 1) * 100) for m, x in lows])
        out.append(f)
        cursor = b[k][0] + 60
        i = k + 1
    return out, max(cursor, end), None


# ------------------------------------------------------------------ commands
def paths(d):
    return tuple(os.path.join(d, n) for n in ('config.json', 'state.json', 'trades.csv', 'paths.csv'))


def start(d, day):
    cfg = paths(d)[0]
    if os.path.exists(cfg):
        raise SystemExit(f'Already started: {cm.load_json(cfg)["start"]}. The plan is frozen; the start date cannot change.')
    today = dt.datetime.now(dt.timezone.utc).date()
    day = dt.date.fromisoformat(day) if day else today + dt.timedelta(days=1)
    if day <= today:
        raise SystemExit('The start date must be in the future (UTC): a forward test cannot include known prices.')
    cm.save_json(cfg, {'start': str(day), 'plan': PLAN, 'set_at_utc': iso(time.time())})
    print(f'Deep wick paper test starts {day} 00:00 UTC. Write this date in {PLAN}.')


def update(d, now=None, coins=COINS):
    cfg, stp, log, pth = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    now = int(now or time.time())
    end, t0 = now // 60 * 60 - 120, unix(c['start'])      # two minutes for the last bar to settle
    if end <= t0:
        print(f'The test starts {c["start"]} 00:00 UTC; nothing to log yet.')
        return
    state, rows, prow, problems = cm.load_json(stp, {}), cm.load_csv(log), cm.load_csv(pth), []
    seen = {(r['coin'], r['fill_minute']) for r in rows}
    for coin in coins:
        s = state.get(coin, {'cursor': t0, 'missing_minutes': 0})
        try:
            while s['cursor'] < end:                      # at most 10 days per step, so a long catch-up keeps its progress
                cur = s['cursor']
                stop = min(end, cur + 10 * 86_400)
                got = fetch(coin, cur - 3600, stop)
                if not got:
                    raise RuntimeError(f'no prices from {iso(cur)} (delisted or renamed?)')
                bars, upto, miss = usable(got, cur - 3600, stop)
                done, new, opened = replay(bars, cur, upto)
                for f in done:
                    key = (coin, iso(f['ts']))
                    if key in seen:
                        continue
                    seen.add(key)
                    prow.append(dict(coin=coin, fill_minute=key[1], lows_pct=' '.join(f'{m}:{x:.2f}' for m, x in f['lows'])))
                    rows.append(dict(coin=coin, fill_minute=key[1], prev_close=f['prev_close'], limit=round(f['limit'], 8), low=f['low'],
                                     exit_minute=iso(f['exit_ts']), exit_price=f['exit'], reason=f['reason'], net_bp=round(f['net'], 2),
                                     worst_open_pct=round(min(x for _, x in f['lows']), 2), logged_at=iso(now)))
                    print(f'  new trade: {coin} {key[1]}  {f["reason"]}  net {f["net"]:+.0f} bp')
                s = {'cursor': new, 'missing_minutes': s['missing_minutes'] + miss, 'open_since': iso(opened['ts']) if opened else None}
                order = lambda r: (r['fill_minute'], COINS.index(r['coin']))
                cm.save_csv(pth, sorted(prow, key=order), PATH_F)
                rows.sort(key=order)
                cm.save_csv(log, rows, FIELDS)            # logs first, then the cursor: a crash can only cause a repeat
                state[coin] = s
                cm.save_json(stp, state)
                if new < stop:
                    break                                 # open position or a fresh hole: resume from here next time
        except (RuntimeError, cm.NotPublished) as e:
            problems.append(f'{coin}: {e}')
    behind = [f'{k} at {iso(s["cursor"])}' for k, s in state.items() if s['cursor'] < end and not s.get('open_since')]
    if behind:
        problems.append('not up to date (will retry next time): ' + ', '.join(behind))
    for p in problems:
        print('  WARNING', p)
    print(f'Updated to {iso(end)} UTC. {len(rows)} finished trades logged.')
    if problems:
        raise SystemExit(1)


# ------------------------------------------------------------------ scoring
def day_t(net, days):
    """t-statistic of the average, clustered by day."""
    m, u = cm.mean(net), {}
    for x, d in zip(net, days):
        u[d] = u.get(d, 0) + x - m
    se = math.sqrt(sum(v * v for v in u.values())) / len(net)
    return m / se if se and len(u) > 2 else float('nan')


def portfolio(rows, lows=None):
    """At most CAP open, first fill first. Returns (taken, total $, closed DD %, open DD % or None, day the closed DD first reached -25%)."""
    taken, opened = [], []
    for r in sorted(rows, key=lambda r: (r['fill_minute'], COINS.index(r['coin']))):
        opened = [x for x in opened if x >= r['fill_minute']]
        if len(opened) < CAP:
            opened.append(r['exit_minute'])
            taken.append(r)
    cap, ev = CAP * SIZE, {}
    for r in taken:
        ev.setdefault(unix(r['exit_minute']), [0.0, 0.0])[0] += float(r['net_bp']) / 1e4 * SIZE
        x = unix(r['exit_minute'])
        for m, v in (lows or {}).get((r['coin'], r['fill_minute']), []):
            if unix(r['fill_minute']) + m * 60 < x:
                ev.setdefault(unix(r['fill_minute']) + m * 60, [0.0, 0.0])[1] += v / 100 * SIZE
    tot = peak = dd = odd = 0.0
    hit = None
    for t in sorted(ev):
        tot += ev[t][0]
        peak = max(peak, tot)
        dd, odd = min(dd, tot - peak), min(odd, tot + ev[t][1] - peak)
        if hit is None and (tot - peak) / cap <= -0.25:
            hit = dt.date.fromisoformat(iso(t)[:10])
    return taken, tot, dd / cap * 100, (odd / cap * 100 if lows is not None else None), hit


def gates(rows, start_day, today):
    """rows in fill order. The earliest decisive event counts."""
    net = [float(r['net_bp']) for r in rows]
    days = [dt.date.fromisoformat(r['fill_minute'][:10]) for r in rows]
    ev = []
    hit = portfolio(rows)[4]
    if hit:
        ev.append((hit, 'STOP: portfolio closed drawdown reached -25%'))
    for n in (100, 200, 400):
        if len(net) < n:
            break
        m, t = cm.mean(net[:n]), day_t(net[:n], days[:n])
        txt = f'average {m:+.1f} bp, t {t:.2f} at trade {n}'
        if (n == 100 and m < 0) or (n == 200 and m < 30):
            ev.append((days[n - 1], 'STOP: ' + txt))
            break
        if n >= 200 and m >= 90 and t >= 1.65:
            ev.append((days[n - 1], 'KEEP: ' + txt))
            break
        if n == 400:
            ev.append((days[n - 1], 'STOP: ' + txt))
    day = start_day + dt.timedelta(days=365)
    while day <= today:
        n = sum(day - dt.timedelta(days=365) <= x < day for x in days)
        if n < 25:
            ev.append((day, f'STOP: only {n} trades in the 12 months to {day} (needs 25)'))
            break
        day += dt.timedelta(days=1)
    return min(ev, key=lambda e: e[0])[1] if ev else 'RUNNING: no stop or keep rule reached'


def status(d):
    cfg, stp, log, pth = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    state = cm.load_json(stp, {})
    cur = min((s['cursor'] for s in state.values()), default=None)
    upto = iso(cur) if cur else None
    late = [k for k, s in state.items() if cur and s['cursor'] > cur + 86_400 * 8]
    rows = cm.load_csv(log)
    lows = {(r['coin'], r['fill_minute']): [(int(a), float(b)) for a, b in (x.split(':') for x in r['lows_pct'].split())] for r in cm.load_csv(pth)}
    start_day = dt.date.fromisoformat(c['start'])
    print(f'DEEP WICK CATCHER paper test (19 coins, Phemex), started {c["start"]}, prices to {upto or "-"} UTC')
    print(f'\n  {gates(rows, start_day, dt.date.fromisoformat(upto[:10]) if upto else start_day)}\n')
    for r in rows:
        if float(r['net_bp']) < -2000 or float(r['worst_open_pct']) < -50:
            print(f'  ALARM {r["coin"]} {r["fill_minute"]}: closed {float(r["net_bp"]) / 100:+.1f}%, worst while open {r["worst_open_pct"]}%: review the data')
    if rows:
        net = [float(r['net_bp']) for r in rows]
        taken, tot, dd, odd, _ = portfolio(rows, lows)
        print(f'Every fill:   {len(net)} trades on {len({r["fill_minute"][:10] for r in rows})} days, average {cm.mean(net):+.1f} bp, '
              f't {day_t(net, [r["fill_minute"][:10] for r in rows]):.2f}, win rate {sum(x > 0 for x in net) / len(net):.0%}, worst {min(net) / 100:+.1f}%')
        print(f'Portfolio:    {len(taken)} trades (max {CAP} open, ${SIZE:.0f} each), total ${tot:+.0f} on ${CAP * SIZE:.0f}, '
              f'closed drawdown {dd:.1f}%, open drawdown {odd:.1f}%')
        by = {}
        for r in rows:
            by.setdefault(r['coin'], []).append(float(r['net_bp']))
        print('By coin:      ' + ', '.join(f'{k} {len(v)} ({cm.mean(v):+.0f} bp)' for k, v in sorted(by.items(), key=lambda z: -len(z[1]))))
    else:
        print('No finished trades yet.')
    op = [f'{k} since {s["open_since"]}' for k, s in state.items() if s.get('open_since')]
    if op:
        print('Open now:     ' + ', '.join(op))
    miss = {k: s['missing_minutes'] for k, s in state.items() if s.get('missing_minutes', 0) > 60}
    if miss:
        print('Missing price minutes:', miss)
    if late:
        print('  WARNING some coins are more than a week behind the others: the oldest date above is used for scoring')
    print('Backtest for comparison (2023-26, Phemex): +176 bp a trade, 80% wins, 137 trades a year (about 60 in 2026).')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['start', 'update', 'status'])
    p.add_argument('date', nargs='?')
    a = p.parse_args()
    D = os.path.join(cm.HERE, 'wick_deep_log')
    start(D, a.date) if a.cmd == 'start' else update(D) if a.cmd == 'update' else status(D)
