"""NQ event-bar fade: backtester + full grid search.

Rule (same as deep/recent_regime F1, extended):
  Event bar = a 5m bar opening at one of the chosen slots (08:30 / 10:00 / 14:00 NY) whose range >= k x the mean
  range of the same slot over the previous L trading days.
  Entry = first later 5m close beyond the event bar within W minutes: close > high -> short, close < low -> long
  (mode 'fade'); mode 'follow' takes the opposite side.
  Stop = sm x event range, target = tm x event range from entry. Time exit at the slot's exit time.
  Costs: 2 ticks slippage + $1.24 commission per MNQ round trip = 1.12 index points.

Data: Dukascopy USATECHIDXUSD 1m (NY time), 2013 - Nov 2026.
"""
import glob
import itertools
import math
import sys
import time

import numpy as np
import pandas as pd
from numba import njit

DATA = 'C:/Users/jimka/work/nq-es-edge-search/data/idx'
COST = 1.12                          # index points per round trip (1 MNQ: 2 ticks + $1.24 / $2 per point)
EXIT = {510: 660, 600: 720, 840: 955}  # 08:30 -> 11:00, 10:00 -> 12:00, 14:00 -> 15:55
SLOTSETS = {'0830': (510,), '1400': (840,), '0830+1400': (510, 840), '0830+1000+1400': (510, 600, 840)}


def load():
    fs = sorted(glob.glob(f'{DATA}/USATECHIDXUSD_20??_m1.pkl'))
    d = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c']] for f in fs]).sort_index()
    d = d[~d.index.duplicated()]
    d.index = d.index.tz_convert('America/New_York')
    med = d.c.rolling(11, center=True, min_periods=3).median()   # same spike clean-up as lib.load_m1
    for col in ('h', 'l'):
        bad = (d[col] / med - 1).abs() > 0.01
        d.loc[bad, col] = d.loc[bad, ['o', 'c']].max(axis=1) if col == 'h' else d.loc[bad, ['o', 'c']].min(axis=1)
    b = d.resample('5min', label='left', closed='left').agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    return b[b.index.dayofweek < 5]


@njit(cache=True)
def sim(H, L, C, MIN, DAY, ev_i, ev_exit, W, sm, tm, follow):
    k = len(ev_i)
    side = np.zeros(k, np.int64); ei = np.full(k, -1, np.int64); xi = np.full(k, -1, np.int64)
    pin = np.full(k, np.nan); pout = np.full(k, np.nan); why = np.zeros(k, np.int64)
    n = len(C)
    last_x = -1                        # one position at a time, like TradingView's net position
    for a in range(k):
        i0 = ev_i[a]; slot = MIN[i0]; d = DAY[i0]
        hi = H[i0]; lo = L[i0]; rg = hi - lo
        j = max(i0 + 1, last_x + 1); s = 0
        while j < n and DAY[j] == d and MIN[j] <= slot + W - 5 and MIN[j] < ev_exit[a] - 5:
            if C[j] > hi:
                s = -1; break
            if C[j] < lo:
                s = 1; break
            j += 1
        if s == 0:
            continue
        if follow:
            s = -s
        e = C[j]
        stop = e - s * sm * rg; tgt = e + s * tm * rg
        q = j + 1; xp = np.nan; r = 3
        while q < n and DAY[q] == d and MIN[q] < ev_exit[a]:
            if (s == 1 and L[q] <= stop) or (s == -1 and H[q] >= stop):
                xp = stop; r = 1; break
            if (s == 1 and H[q] >= tgt) or (s == -1 and L[q] <= tgt):
                xp = tgt; r = 2; break
            q += 1
        if np.isnan(xp):
            q = q - 1
            if q <= j:
                continue
            xp = C[q]
        side[a] = s; ei[a] = j; xi[a] = q; pin[a] = e; pout[a] = xp; why[a] = r
        last_x = q
    return side, ei, xi, pin, pout, why


class Engine:
    def __init__(self, b):
        self.b = b
        self.MIN = (b.index.hour * 60 + b.index.minute).to_numpy(np.int64)
        self.DAY = (b.index.normalize().asi8 // 86_400_000_000_000).astype(np.int64)
        self.H, self.L, self.C = (b[c].to_numpy(float) for c in 'hlc')
        self.rng = self.H - self.L
        self._ev = {}

    def events(self, slots, k, L):
        key = (slots, k, L)
        if key not in self._ev:
            ev = []
            for slot in slots:
                ii = np.where(self.MIN == slot)[0]
                r = pd.Series(self.rng[ii])
                avg = r.rolling(L, min_periods=L).mean().shift(1).to_numpy()
                ok = np.where(r.to_numpy() >= k * avg)[0]
                ev += [(ii[o], EXIT[slot]) for o in ok]
            ev.sort()
            self._ev[key] = (np.array([e[0] for e in ev], np.int64), np.array([e[1] for e in ev], np.int64))
        return self._ev[key]

    def trades(self, slots, k, L, W, sm, tm, follow=False):
        ev_i, ev_x = self.events(slots, k, L)
        s, ei, xi, pin, pout, why = sim(self.H, self.L, self.C, self.MIN, self.DAY, ev_i, ev_x, W, sm, tm, follow)
        ok = s != 0
        s, ei, xi, pin, pout, why, evi = s[ok], ei[ok], xi[ok], pin[ok], pout[ok], why[ok], ev_i[ok]
        risk = sm * self.rng[evi]
        pts = s * (pout - pin) - COST
        idx = self.b.index
        return pd.DataFrame({'event': idx[evi], 'entry': idx[ei] + pd.Timedelta(minutes=5),
                             'exit': idx[xi] + pd.Timedelta(minutes=5), 'side': s, 'pin': pin, 'pout': pout,
                             'risk_pts': risk, 'pts': pts, 'usd': pts * 2.0, 'r': pts / risk,
                             'bp': pts / pin * 1e4, 'why': pd.Categorical.from_codes(why - 1, ['stop', 'target', 'time'])})


PERIODS = {'2013-18': ('2013-01-01', '2019-01-01'), '2019-22': ('2019-01-01', '2023-01-01'),
           '2023-Mar24': ('2023-01-01', '2024-04-01'), 'Apr24+': ('2024-04-01', '2027-01-01'),
           '2019+': ('2019-01-01', '2027-01-01'), '2023+': ('2023-01-01', '2027-01-01'), 'all': ('2013-01-01', '2027-01-01')}


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else np.nan


def maxdd(x):
    c = np.cumsum(x)
    return float((c - np.maximum.accumulate(np.concatenate([[0], c]))[1:]).min()) if len(c) else 0.0


def period_stats(tr):
    out = {}
    for p, (a, z) in PERIODS.items():
        t = tr[(tr.entry >= pd.Timestamp(a, tz='America/New_York')) & (tr.entry < pd.Timestamp(z, tz='America/New_York'))]
        out[f'{p}_n'] = len(t)
        out[f'{p}_R'] = t.r.mean() if len(t) else np.nan
        out[f'{p}_t'] = tstat(t.bp)
        out[f'{p}_usd'] = t.usd.sum()
        out[f'{p}_ddR'] = maxdd(t.r.to_numpy())
        out[f'{p}_win'] = (t.pts > 0).mean() if len(t) else np.nan
    return out


GRID = dict(slots=list(SLOTSETS), k=[1.5, 2.0, 2.5, 3.0, 3.5, 4.0], L=[5, 10, 20, 40], W=[30, 60, 90, 150],
            sm=[0.5, 0.75, 1.0, 1.25, 1.5, 2.0], tm=[0.5, 0.75, 1.0, 1.25, 1.5, 2.0], mode=['fade', 'follow'])


def run_grid(eng):
    keys = list(GRID)
    combos = list(itertools.product(*GRID.values()))
    rows = []
    t0 = time.time()
    for n, c in enumerate(combos):
        p = dict(zip(keys, c))
        tr = eng.trades(SLOTSETS[p['slots']], p['k'], p['L'], p['W'], p['sm'], p['tm'], p['mode'] == 'follow')
        rows.append({**p, **period_stats(tr)})
        if n % 2000 == 0:
            print(n, len(combos), f'{time.time() - t0:.0f}s', flush=True)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    b = load()
    print('bars', len(b), b.index[0], b.index[-1])
    eng = Engine(b)
    tr = eng.trades((510, 840), 3.0, 10, 90, 1.0, 1.0)
    tr.to_csv('trades_frozen_pick.csv', index=False)
    st = period_stats(tr)
    for p in PERIODS:
        print(f"{p:11s} n {st[p + '_n']:4d}  R {st[p + '_R']:+.3f}  t {st[p + '_t']:.2f}  win {st[p + '_win']:.2f}  "
              f"${st[p + '_usd']:8.0f}  ddR {st[p + '_ddR']:.1f}")
    if len(sys.argv) > 1 and sys.argv[1] == 'grid':
        G = run_grid(eng)
        G.to_pickle('grid_results.pkl')
        G.to_csv('grid_results.csv', index=False)
