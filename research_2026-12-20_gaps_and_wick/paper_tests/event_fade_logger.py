"""Paper-test logger: NQ event-bar fade on 1 MNQ. Rules and gates are frozen in PAPER_TEST_EVENT_FADE.md.

  python event_fade_logger.py start [YYYY-MM-DD]   set the start date once (New York, must be in the future; default tomorrow)
  python event_fade_logger.py update               fetch new 5-minute bars, log event bars and trades
  python event_fade_logger.py status               score the log against the stop/keep rules

PAPER ONLY: reads public prices, has no keys, no order code and no alerts.
RUN UPDATE AT LEAST ONCE A MONTH: Yahoo only keeps the last 60 days of 5-minute futures bars.
Bars: MNQ=F (Yahoo front month). Holes are filled from NQ=F, which has the same price, and flagged.
The Dukascopy CFD used in the research is logged alongside for comparison and never scored."""
import argparse
import datetime as dt
import lzma
import os
import struct
import time
from zoneinfo import ZoneInfo

import common as cm

NY = ZoneInfo('America/New_York')
K, L, M, W = 3.0, 10, 1.0, 90
SLOTS = {510: 660, 840: 955}                              # 08:30 -> out 11:00; 14:00 -> out 15:55 (minutes after midnight)
COST_PTS, USD_PER_PT = 1.12, 2.0                          # 2 ticks + $1.24 on one MNQ
DAY_OPEN, DAY_END = 510, 955
BAR_F = ['day', 'minute', 'o', 'h', 'l', 'c', 'src']
LOG_F = ['day', 'slot', 'bar_range', 'avg_range_10d', 'ratio', 'event_high', 'event_low', 'side', 'entry_time', 'entry', 'stop',
         'target', 'exit_time', 'exit', 'reason', 'r_net', 'usd_net', 'data_flag']


def hm(m):
    return f'{m // 60:02d}:{m % 60:02d}'


# ------------------------------------------------------------------ rule (same logic as the backtest's fam_event.sim)
def run(bars):
    """bars: {day: {minute: (o, h, l, c, src)}}. Returns every event bar, with its trade if there was one."""
    out = []
    hist = {s: [] for s in SLOTS}
    for day in sorted(bars):
        b = bars[day]
        for slot, out_at in SLOTS.items():
            if slot not in b:
                continue
            hi, lo = b[slot][1], b[slot][2]
            rng, prev = hi - lo, hist[slot][-L:]
            hist[slot].append(rng)
            if len(prev) < L or rng < K * cm.mean(prev):
                continue
            avg = cm.mean(prev)
            e = dict(day=day, slot=hm(slot), bar_range=round(rng, 2), avg_range_10d=round(avg, 2),
                     ratio=round(rng / avg, 2) if avg else '', event_high=hi, event_low=lo, side='none', reason='no trade')
            mins = sorted(m for m in b if m > slot)
            side = 0
            for j in mins:
                if j > slot + W - 5 or j >= out_at - 5:
                    break
                if b[j][3] > hi:
                    side = -1
                elif b[j][3] < lo:
                    side = 1
                if side:
                    break
            last_needed = slot + W - 5
            if side:
                entry, risk = b[j][3], M * rng
                stop, tgt = entry - side * risk, entry + side * risk
                x = why = None
                q = j
                for q2 in (m for m in mins if j < m < out_at):
                    q = q2
                    _, h, l, c, _ = b[q]
                    if (side == 1 and l <= stop) or (side == -1 and h >= stop):      # stop first if both are in one bar
                        x, why = stop, 'stop'
                        break
                    if (side == 1 and h >= tgt) or (side == -1 and l <= tgt):
                        x, why = tgt, 'target'
                        break
                if q > j:
                    if x is None:
                        x, why = b[q][3], 'time'
                    pts = side * (x - entry) - COST_PTS
                    e.update(side='long' if side == 1 else 'short', entry_time=hm(j + 5), entry=entry, stop=round(stop, 2),
                             target=round(tgt, 2), exit_time=hm(q + 5), exit=round(x, 2), reason=why, r_net=round(pts / risk, 4),
                             usd_net=round(pts * USD_PER_PT, 2))
                    last_needed = out_at - 5 if why == 'time' else q
            need = range(slot, last_needed + 1, 5)
            flags = []
            if any(m not in b for m in need):
                flags.append(f'{sum(m not in b for m in need)} bars missing')
            if any(m in b and b[m][4] == 'NQ' for m in need):
                flags.append('NQ used for missing MNQ bars')
            e['data_flag'] = '; '.join(flags)
            out.append(e)
    return out


# ------------------------------------------------------------------ data
def yahoo(sym):
    """{day: {minute: (o, h, l, c)}} for finished New York sessions in the last 60 days."""
    j = cm.get_json(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=5m&range=60d')['chart']['result'][0]
    q = j['indicators']['quote'][0]
    now = dt.datetime.now(NY)
    done = now.date() if now.hour * 60 + now.minute >= 980 else now.date() - dt.timedelta(days=1)
    out = {}
    for t, o, h, l, c in zip(j['timestamp'], q['open'], q['high'], q['low'], q['close']):
        d = dt.datetime.fromtimestamp(t, NY)
        m = d.hour * 60 + d.minute
        if None in (o, h, l, c) or d.second or m % 5 or d.weekday() > 4 or not DAY_OPEN <= m < DAY_END or d.date() > done:
            continue
        out.setdefault(str(d.date()), {})[m] = (o, h, l, c)
    if not out:
        raise RuntimeError(f'Yahoo returned no usable {sym} bars')
    return out


def dukascopy(day):
    """One day of the research CFD as 5-minute bars; {} if there is no data that day."""
    d = dt.date.fromisoformat(day)
    raw = cm.get(f'https://datafeed.dukascopy.com/datafeed/USATECHIDXUSD/{d.year:04d}/{d.month - 1:02d}/{d.day:02d}/BID_candles_min_1.bi5',
                 tries=1, timeout=15)
    if not raw:
        return {}
    out = {}
    for s, o, c, l, h, v in struct.iter_unpack('>5If', lzma.decompress(raw)):
        if v <= 0:
            continue
        t = dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=s)
        t = t.astimezone(NY)
        m = (t.hour * 60 + t.minute) // 5 * 5
        if not DAY_OPEN <= m < DAY_END:
            continue
        o, h, l, c = (x / 1000 for x in (o, h, l, c))
        p = out.get(m)
        out[m] = (o, h, l, c) if p is None else (p[0], max(p[1], h), min(p[2], l), c)
    return out


def load_bars(path):
    b = {}
    for r in cm.load_csv(path):
        b.setdefault(r['day'], {})[int(r['minute'])] = (float(r['o']), float(r['h']), float(r['l']), float(r['c']), r['src'])
    return b


def save_bars(path, bars):
    cm.save_csv(path, [dict(day=d, minute=m, o=b[0], h=b[1], l=b[2], c=b[3], src=b[4])
                       for d in sorted(bars) for m, b in sorted(bars[d].items())], BAR_F)


# ------------------------------------------------------------------ commands
def paths(d):
    return tuple(os.path.join(d, n) for n in ('config.json', 'mnq_5m.csv', 'events.csv', 'cfd_5m.csv', 'events_cfd.csv'))


def start(d, day):
    cfg = paths(d)[0]
    if os.path.exists(cfg):
        raise SystemExit(f'Already started: {cm.load_json(cfg)["start"]}. The plan is frozen; the start date cannot change.')
    today = dt.datetime.now(NY).date()
    day = dt.date.fromisoformat(day) if day else today + dt.timedelta(days=1)
    if day <= today:
        raise SystemExit('The start date must be in the future (New York): a forward test cannot include known prices.')
    cm.save_json(cfg, {'start': str(day), 'plan': 'PAPER_TEST_EVENT_FADE.md',
                       'set_at': dt.datetime.now(NY).isoformat(timespec='seconds')})
    print(f'NQ event fade paper test starts {day} (New York). Write this date in PAPER_TEST_EVENT_FADE.md.')


def update(d):
    cfg, bp, log, cp, clog = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    problems = []
    bars = load_bars(bp)
    mnq = yahoo('MNQ=F')
    if bars and (dt.date.fromisoformat(min(mnq)) - dt.date.fromisoformat(max(bars))).days > 4:
        problems.append(f'bars between {max(bars)} and {min(mnq)} are LOST: more than 60 days since the last update')
    for day, new in mnq.items():                          # MNQ bars already stored are never changed
        have = bars.setdefault(day, {})
        for m, b in new.items():
            if m not in have or have[m][4] == 'NQ':
                have[m] = (*b, 'MNQ')
    if any(m not in bars[day] for day in mnq for m in range(DAY_OPEN, DAY_END, 5)):
        try:
            for day, new in yahoo('NQ=F').items():
                have = bars.setdefault(day, {})
                for m, b in new.items():
                    have.setdefault(m, (*b, 'NQ'))
        except RuntimeError as e:
            problems.append(f'NQ bars for filling holes: {e}')
    save_bars(bp, bars)
    ev = [e for e in run(bars) if e['day'] >= c['start']]
    old = {(r['day'], r['slot']) for r in cm.load_csv(log)}
    cm.save_csv(log, ev, LOG_F)
    for e in ev:
        if (e['day'], e['slot']) not in old:
            print(f'  new event: {e["day"]} {e["slot"]} ratio {e["ratio"]}  {e["side"]} {e["reason"]}'
                  + (f' {e["r_net"]:+.2f}R' if 'r_net' in e else ''))
    cfd = load_bars(cp)                                   # comparison only: a failure here never blocks the test
    failed = 0
    for day in sorted((x for x in bars if x not in cfd), reverse=True):
        try:
            got = dukascopy(day)
        except cm.NotPublished:
            continue
        except (RuntimeError, lzma.LZMAError, struct.error):
            failed += 1
            if failed == 3:                               # the server blocks at times: give up until the next update
                print('  note: CFD comparison data is incomplete right now; will retry next time')
                break
            continue
        if got:
            cfd[day] = {m: (*b, 'CFD') for m, b in got.items()}
        time.sleep(0.3)
    save_bars(cp, cfd)
    cm.save_csv(clog, [e for e in run(cfd) if e['day'] >= c['start']], LOG_F)
    for p in problems:
        print('  WARNING', p)
    print(f'Updated to {max(bars)}. {len(ev)} event bars, {sum("r_net" in e for e in ev)} trades since {c["start"]}.')
    if problems:
        raise SystemExit(1)


def gates(r):
    """r: net R per trade, in order. Returns (verdict, candidate note)."""
    cum = peak = 0.0
    note = ''
    for k, x in enumerate(r, 1):
        cum += x
        peak = max(peak, cum)
        if k < 30 and cum <= -6:
            return f'STOP: cumulative {cum:.1f}R at trade {k} (limit -6R before trade 30)', note
        if peak - cum >= 10:
            return f'STOP: drawdown {cum - peak:.1f}R at trade {k} (limit -10R)', note
        if k == 50:
            if cum / 50 < 0:
                return f'STOP: average {cum / 50:+.3f}R at trade 50', note
            if cum / 50 >= 0.10:
                note = f'Trade 50 average {cum / 50:+.3f}R: candidate for 1 MNQ real size (your decision)'
        if k == 75:
            return f'{"KEEP" if cum / 75 >= 0.10 else "STOP"}: average {cum / 75:+.3f}R at trade 75 (needs +0.10R)', note
    return 'RUNNING: no stop or keep rule reached', note


def status(d):
    cfg, bp, log, cp, clog = paths(d)
    c = cm.load_json(cfg)
    if not c:
        raise SystemExit('Not started yet: run "start" first.')
    ev, bars = cm.load_csv(log), load_bars(bp)
    tr = [e for e in ev if e['r_net']]
    r = [float(e['r_net']) for e in tr]
    verdict, note = gates(r)
    print(f'NQ EVENT FADE paper test (1 MNQ), started {c["start"]}, bars to {max(bars) if bars else "-"}')
    print(f'\n  {verdict}\n')
    if note:
        print(' ', note)
    print(f'event bars {len(ev)}, trades {len(r)}')
    if r:
        cum = peak = dd = 0.0
        for x in r:
            cum += x
            peak = max(peak, cum)
            dd = min(dd, cum - peak)
        print(f'average {cm.mean(r):+.3f}R (t {cm.tstat(r):.2f}), total {cum:+.1f}R, worst drawdown {dd:.1f}R, '
              f'win rate {sum(x > 0 for x in r) / len(r):.0%}, net ${sum(float(e["usd_net"]) for e in tr):+,.0f}')
    for e in ev:
        if e['data_flag']:
            print(f'CHECK DATA {e["day"]} {e["slot"]}: {e["data_flag"]}')
    if bars:
        d1 = dt.date.fromisoformat(max(bars))
        days, x = [], dt.date.fromisoformat(max(c['start'], min(bars)))
        while x <= d1:
            days.append(x)
            x += dt.timedelta(days=1)
        for label, bad in (('no bars at all (holiday or data hole)', [str(x) for x in days if x.weekday() < 5 and str(x) not in bars]),
                           ('08:30 bar missing, so no signal possible', [str(x) for x in days if str(x) in bars and 510 not in bars[str(x)]]),
                           ('14:00 bar missing (half day or data hole)', [str(x) for x in days if str(x) in bars and 840 not in bars[str(x)]])):
            if bad:
                print(f'{label}: {", ".join(bad)}')
        left = 60 - (dt.datetime.now(NY).date() - d1).days
        if left < 35:
            print(f'RUN UPDATE: Yahoo drops unsaved bars in about {left} days')
    cfd_days = set(load_bars(cp))
    a, b = ({(e['day'], e['slot']): e['side'] for e in rows if e['day'] in cfd_days} for rows in (ev, cm.load_csv(clog)))
    if a or b:
        print(f'CFD comparison (not scored): {sum(b.get(k) == v for k, v in a.items())} of {len(a.keys() | b.keys())} '
              'event bars give the same signal on both')
    print('Backtest for comparison (2023-26): +0.24R a trade, 59% wins, about 24-30 trades a year.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['start', 'update', 'status'])
    p.add_argument('date', nargs='?')
    a = p.parse_args()
    D = os.path.join(cm.HERE, 'event_fade_log')
    if a.cmd == 'start':
        start(D, a.date)
    elif a.cmd == 'update':
        update(D)
    else:
        status(D)
