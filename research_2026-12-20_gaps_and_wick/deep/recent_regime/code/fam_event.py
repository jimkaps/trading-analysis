"""F1 event-bar fade (08:30 / 14:00 ET 5m bars) on NQ and ES (Dukascopy CFDs). RTY dropped: Dukascopy blocked."""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

MKTS = ['USATECHIDXUSD', 'USA500IDXUSD']
SLOTS = {510: 660, 840: 955}     # 08:30 -> exit 11:00 ; 14:00 -> exit 15:55 (minutes after midnight NY)


@njit(cache=True)
def sim(O, H, L, C, MIN, DAY, ev_i, ev_hi, ev_lo, ev_r, ev_exit, W, m):
    k = len(ev_i)
    side = np.zeros(k, np.int64); ei = np.full(k, -1, np.int64); xi = np.full(k, -1, np.int64)
    pin = np.full(k, np.nan); pout = np.full(k, np.nan)
    n = len(C)
    for a in range(k):
        i0 = ev_i[a]; slot = MIN[i0]; d = DAY[i0]
        j = i0 + 1; s = 0
        while j < n and DAY[j] == d and MIN[j] <= slot + W - 5 and MIN[j] < ev_exit[a] - 5:
            if C[j] > ev_hi[a]:
                s = -1; break
            if C[j] < ev_lo[a]:
                s = 1; break
            j += 1
        if s == 0 or j >= n or DAY[j] != d or MIN[j] > slot + W - 5:
            continue
        e = C[j]; R = m * ev_r[a]
        stop = e - s * R; tgt = e + s * R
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
        side[a] = s; ei[a] = j; xi[a] = q; pin[a] = e; pout[a] = xp
    return side, ei, xi, pin, pout


def main():
    grid = list(itertools.product([1.5, 2.0, 2.5, 3.0], [10, 20, 40], [0.5, 0.75, 1.0, 1.5], [30, 90, 150]))
    params = pd.DataFrame(grid, columns=['k', 'L', 'm', 'W']); params.index.name = 'vid'
    trs = {}; px = {}; ends = {}; start = {}
    for mk in MKTS:
        d = lib.load_m1(mk)
        b = lib.resample(d, '5min')
        b = b[b.index.dayofweek < 5]
        MIN = (b.index.hour * 60 + b.index.minute).to_numpy(np.int64)
        DAY = (b.index.normalize().asi8 // 86_400_000_000_000).astype(np.int64)
        rng = (b.h - b.l).to_numpy()
        rows = []
        for (k, L), sub in params.groupby(['k', 'L']):
            ev = []
            for slot, ex in SLOTS.items():
                ii = np.where(MIN == slot)[0]
                r = pd.Series(rng[ii])
                avg = r.rolling(L, min_periods=L).mean().shift(1).to_numpy()
                ok = np.where(r.to_numpy() >= k * avg)[0]
                for o in ok:
                    ev.append((ii[o], ex))
            ev.sort()
            ev_i = np.array([e[0] for e in ev], np.int64); ev_x = np.array([e[1] for e in ev], np.int64)
            O, H, Lw, C = (b[c].to_numpy(float) for c in 'ohlc')
            for vid, (_, _, m, W) in sub.iterrows():
                s, ei, xi, pin, pout = sim(O, H, Lw, C, MIN, DAY, ev_i, H[ev_i], Lw[ev_i], rng[ev_i], ev_x, int(W), float(m))
                ok = s != 0
                if not ok.any():
                    continue
                s, ei, xi, pin, pout = s[ok], ei[ok], xi[ok], pin[ok], pout[ok]
                Rr = m * rng[ev_i[ok]]
                cost = lib.COST[mk]
                et = b.index[ei] + pd.Timedelta(minutes=5); xt = b.index[xi] + pd.Timedelta(minutes=5)
                gross = s * (pout / pin - 1) * 1e4
                cb = cost / pin * 1e4
                rows.append(pd.DataFrame({'vid': vid, 'entry': et, 'side': s, 'hold': xt - et, 'gross': gross, 'cost_bp': cb,
                                          'net': gross - cb, 'r': (s * (pout - pin) - cost) / Rr}))
        tr = pd.concat(rows, ignore_index=True); tr['year'] = tr.entry.dt.year
        trs[mk] = tr; px[mk] = d.c; ends[mk] = d.index[-1]; start[mk] = d.index[0].year
        print(mk, len(tr), d.index[0], d.index[-1], flush=True)
    pd.to_pickle({'trs': trs, 'params': params}, f'{lib.OUT}/trades_event.pkl')
    g = lib.Grid(params, ['k', 'L', 'm', 'W'])
    rows, picks = lib.evaluate('F1_event_fade', trs, g, px, 'tod', 30, start, ends)
    R = pd.DataFrame(rows)
    # the original rule (k2, L20, m1) for reference, W=150
    orig = params[(params.k == 2.0) & (params.L == 20) & (params.m == 1.0) & (params.W == 150)].index[0]
    for mk, tr in trs.items():
        t = tr[tr.vid == orig]
        R = pd.concat([R, pd.DataFrame([{'family': 'F1_event_fade', 'market': mk, 'pick': 'original_rule', 'vid': orig,
                                          'des_bp': t[(t.year >= 2019) & (t.year <= 2022)].net.mean(),
                                          'des_R': t[(t.year >= 2019) & (t.year <= 2022)].r.mean(),
                                          'test_n': (t.year >= 2023).sum(), 'test_bp': t[t.year >= 2023].net.mean(),
                                          'test_R': t[t.year >= 2023].r.mean(), 'test_t': lib.tstat(t[t.year >= 2023].net),
                                          'by_year': ' '.join(f"{y}:{g_.r.mean():+.2f}R({len(g_)})" for y, g_ in t.groupby('year'))}])])
    R.to_csv(f'{lib.OUT}/res_event.csv', index=False)
    json.dump(picks, open(f'{lib.OUT}/picks_event.json', 'w'), default=str, indent=1)
    print(R[['market', 'pick', 'vid', 'k', 'L', 'm', 'W', 'des_n', 'des_bp', 'des_R', 'des_t', 'test_n', 'test_bp', 'test_R', 'test_t',
             'test_bp_2x', 'rand_p', 'DSR', 'r12_2019on_bp', 'by_year']].to_string())


if __name__ == '__main__':
    main()
