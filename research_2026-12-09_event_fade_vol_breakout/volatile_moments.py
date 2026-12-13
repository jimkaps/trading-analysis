"""Does the v2 event fade work at other volatile moments, and does volume help?

Same rule as live v2 everywhere: spike bar = 5m bar with range >= k x mean range of the same slot over the previous
L days (k 3, L 10); fade the first close beyond the bar within W 60 min; skip if that close is < 0.05 x range
beyond; stop = target = 1 x range; time exit = slot + 150 min (capped at 15:55 for slots up to 14:00, 16:55 for later ones, 23:55 for evening);
one position at a time per family. Costs 1.12 pts (1 MNQ) or 0.75 pts (1 MES).

Part A: families of slots (pre-market, open, midday, after-hours earnings, overnight ...), plus an intraday
        'spike vs recent bars' definition that catches unscheduled headline moves.
Part B: volume (Dukascopy tick volume, a proxy for real volume) on the live v2 trades: event-bar relative volume,
        trigger-bar volume vs event bar. Cut points picked on 2019-22 only, checked on the other periods.
"""
import glob
import math

import numpy as np
import pandas as pd
from numba import njit

DATA = 'C:/Users/jimka/work/nq-es-edge-search/data/idx'
COST = 1.12      # NQ points per MNQ round trip (2 ticks + $1.24)
PV = 2.0         # $ per point
SPX_COST, SPX_PV = 0.75, 5.0     # MES: 2 ticks (0.5) + $1.24 / $5
PERIODS = {'2013-18': ('2013-01-01', '2019-01-01'), '2019-22': ('2019-01-01', '2023-01-01'),
           '2023-Mar24': ('2023-01-01', '2024-04-01'), 'Apr24+': ('2024-04-01', '2027-01-01')}


def load(sym='USATECHIDXUSD'):
    fs = sorted(glob.glob(f'{DATA}/{sym}_20??_m1.pkl'))
    d = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c', 'v']] for f in fs]).sort_index()
    d = d[~d.index.duplicated()]
    d.index = d.index.tz_convert('America/New_York')
    med = d.c.rolling(11, center=True, min_periods=3).median()
    for col in ('h', 'l'):
        bad = (d[col] / med - 1).abs() > 0.01
        d.loc[bad, col] = d.loc[bad, ['o', 'c']].max(axis=1) if col == 'h' else d.loc[bad, ['o', 'c']].min(axis=1)
    b = d.resample('5min', label='left', closed='left').agg(
        {'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last', 'v': 'sum'}).dropna()
    return b[b.index.dayofweek < 5]


@njit(cache=True)
def sim(H, L, C, MIN, DAY, ev_i, ev_exit, W, minext):
    k = len(ev_i)
    side = np.zeros(k, np.int64); ei = np.full(k, -1, np.int64); xi = np.full(k, -1, np.int64)
    pin = np.full(k, np.nan); pout = np.full(k, np.nan)
    n = len(C); last_x = -1
    for a in range(k):
        i0 = ev_i[a]
        if i0 <= last_x:
            continue
        slot = MIN[i0]; d = DAY[i0]; hi = H[i0]; lo = L[i0]; rg = hi - lo
        j = i0 + 1; s = 0
        while j < n and DAY[j] == d and MIN[j] <= slot + W - 5 and MIN[j] < ev_exit[a] - 5:
            if C[j] > hi:
                s = -1; break
            if C[j] < lo:
                s = 1; break
            j += 1
        if s == 0:
            continue
        ext = C[j] - hi if s == -1 else lo - C[j]
        if ext < minext * rg:
            last_x = j
            continue
        e = C[j]; stop = e - s * rg; tgt = e + s * rg
        q = j + 1; xp = np.nan
        while q < n and DAY[q] == d and MIN[q] < ev_exit[a]:
            if (s == 1 and L[q] <= stop) or (s == -1 and H[q] >= stop):
                xp = stop; break
            if (s == 1 and H[q] >= tgt) or (s == -1 and L[q] <= tgt):
                xp = tgt; break
            q += 1
        if np.isnan(xp):
            q = q - 1
            if q <= j:
                continue
            xp = C[q]
        side[a] = s; ei[a] = j; xi[a] = q; pin[a] = e; pout[a] = xp; last_x = q
    return side, ei, xi, pin, pout


class Eng:
    def __init__(self, b):
        self.b = b
        self.MIN = (b.index.hour * 60 + b.index.minute).to_numpy(np.int64)
        self.DAY = (b.index.normalize().asi8 // 86_400_000_000_000).astype(np.int64)
        self.H, self.L, self.C, self.V = (b[c].to_numpy(float) for c in 'hlcv')
        self.rng = self.H - self.L
        # same-slot rolling mean range / volume over previous 10 days
        df = pd.DataFrame({'m': self.MIN, 'r': self.rng, 'v': self.V})
        g = df.groupby('m')
        self.slot_r = g.r.transform(lambda s: s.rolling(10, min_periods=10).mean().shift(1)).to_numpy()
        self.slot_v = g.v.transform(lambda s: s.rolling(10, min_periods=10).mean().shift(1)).to_numpy()
        # recent-bars mean range (previous 12 bars = 1 hour), for unscheduled spikes
        self.rec_r = pd.Series(self.rng).rolling(12, min_periods=12).mean().shift(1).to_numpy()

    def run(self, mask, exitfn, W=60, minext=0.05):
        ev_i = np.where(mask)[0].astype(np.int64)
        ev_x = np.array([exitfn(m) for m in self.MIN[ev_i]], np.int64)
        s, ei, xi, pin, pout = sim(self.H, self.L, self.C, self.MIN, self.DAY, ev_i, ev_x, W, minext)
        ok = s != 0
        s, ei, xi, pin, pout, evi = s[ok], ei[ok], xi[ok], pin[ok], pout[ok], ev_i[ok]
        rg = self.rng[evi]
        pts = s * (pout - pin) - COST
        idx = self.b.index
        return pd.DataFrame({'event': idx[evi], 'entry': idx[ei] + pd.Timedelta(minutes=5), 'side': s,
                             'slot': self.MIN[evi], 'rg': rg, 'pts': pts, 'usd': pts * PV, 'gross_r': (pts + COST) / rg, 'r': pts / rg,
                             'ev_rv': self.V[evi] / self.slot_v[evi],          # event-bar volume vs its slot
                             'tr_rv': self.V[ei] / self.V[evi],                # trigger-bar volume vs event bar
                             'tr_slot_rv': self.V[ei] / self.slot_v[ei],       # trigger-bar volume vs its slot
                             'ev_k': rg / self.slot_r[evi]})


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else np.nan


def per(t, a, z):
    return t[(t.entry >= pd.Timestamp(a, tz='America/New_York')) & (t.entry < pd.Timestamp(z, tz='America/New_York'))]


def line(name, t):
    out = f'{name:34s}'
    for p, (a, z) in PERIODS.items():
        x = per(t, a, z)
        out += f' | {len(x):4d} {x.r.mean() if len(x) else np.nan:+.2f}R t{tstat(x.r):5.1f}' if len(x) else f' | {0:4d}   --       '
    yrs = 2026.92 - 2019
    x = per(t, '2019-01-01', '2027-01-01')
    out += f' || 2019+ {len(x) / yrs:5.1f}/yr ${x.usd.sum() / yrs:6.0f}/yr {x.r.mean():+.2f}R t{tstat(x.r):5.1f} gross {x.gross_r.mean():+.2f}R'
    return out


HDR = f'{"":34s}' + ''.join(f' | {p:>18s}' for p in PERIODS) + ' || 2019+ (1 micro contract), gross R = before costs'


def ex_day(m):
    if m <= 840:
        return min(m + 150, 955)          # 08:30 -> 11:00, 14:00 -> 15:55 like the live script
    return min(m + 150, 1015) if m < 1020 else min(m + 150, 1435)


if __name__ == '__main__':
    import sys
    sym = sys.argv[1] if len(sys.argv) > 1 else 'USATECHIDXUSD'
    if sym.startswith('USA500'):
        COST, PV = SPX_COST, SPX_PV
    b = load(sym)
    E = Eng(b)
    M = E.MIN
    spike = (E.rng >= 3.0 * E.slot_r) & (E.rng > 0)
    out = [f'{sym}  bars {len(b)}  {b.index[0]} .. {b.index[-1]}', '', 'PART A - fade the spike bar at other times (k3 L10 W60 skip0.05, 1x stop/target)', HDR]

    fam = {
        'LIVE v2: 08:30 + 14:00': np.isin(M, [510, 840]),
        '08:30 only': M == 510,
        '14:00 only': M == 840,
        '10:00 (ISM/confidence data)': M == 600,
        '09:30 opening bar': M == 570,
        '09:45 (PMI) ': M == 585,
        '10:30 (EIA oil / other)': M == 630,
        'pre-market 07:00-08:25': (M >= 420) & (M <= 505),
        'open 09:35-09:55': (M >= 575) & (M <= 595),
        'midday 10:05-13:55 (no 10:30)': (M >= 605) & (M <= 835) & (M != 630),
        'afternoon 14:05-15:45': (M >= 845) & (M <= 945),
        'close 15:50-16:10': (M >= 950) & (M <= 970),
        'after-hours earnings 16:15-16:45': (M >= 975) & (M <= 1005),
        'evening 18:00-23:55 (Asia)': (M >= 1080),
        'overnight 00:00-03:55 (Europe)': (M < 240),
        'Europe 04:00-06:55': (M >= 240) & (M < 420),
        'ALL RTH non-event 09:30-15:45': (M >= 570) & (M <= 945) & ~np.isin(M, [600, 840]),
    }
    res = {}
    for name, sl in fam.items():
        t = E.run(spike & sl, ex_day)
        res[name] = t
        out.append(line(name, t))

    out += ['', 'Unscheduled spikes: 5m range >= k x mean of the previous 12 bars (1 h), RTH 09:35-15:45, not 10:00/14:00 slots']
    for k in (3, 4, 5, 6):
        m = (E.rng >= k * E.rec_r) & (M >= 575) & (M <= 945) & ~np.isin(M, [600, 840])
        t = E.run(m, ex_day)
        res[f'unsched k{k}'] = t
        out.append(line(f'unscheduled spike k{k}', t))
        m2 = m & spike
        t2 = E.run(m2, ex_day)
        out.append(line(f'  ...and >=3x its slot mean', t2))
    for k in (4, 6):
        m = (E.rng >= k * E.rec_r) & ((M >= 1080) | (M < 420))
        out.append(line(f'unscheduled spike k{k} overnight', E.run(m, ex_day)))

    # Part B - volume on the live v2 trades
    live = res['LIVE v2: 08:30 + 14:00'].copy()
    dev = per(live, '2019-01-01', '2023-01-01')
    out += ['', 'PART B - volume on the live v2 trades (Dukascopy tick volume as a proxy). Cut = 2019-22 median.', HDR]
    out.append(line('all v2 trades', live))
    for f, lab in [('ev_rv', 'event-bar volume vs slot'), ('tr_rv', 'trigger-bar vol / event-bar vol'),
                   ('tr_slot_rv', 'trigger-bar volume vs slot'), ('ev_k', 'event range / slot mean (k)')]:
        cut = dev[f].median()
        out.append(line(f'{lab} <= {cut:.2f}', live[live[f] <= cut]))
        out.append(line(f'{lab} >  {cut:.2f}', live[live[f] > cut]))
    # terciles of trigger/event volume on dev
    q1, q2 = dev.tr_rv.quantile([1 / 3, 2 / 3])
    for lo, hi, lab in [(-1, q1, 'low'), (q1, q2, 'mid'), (q2, 1e9, 'high')]:
        out.append(line(f'trigger/event vol tercile {lab}', live[(live.tr_rv > lo) & (live.tr_rv <= hi)]))
    txt = '\n'.join(out)
    print(txt)
    open(f'volatile_moments_{sym}.txt', 'w').write(txt)
