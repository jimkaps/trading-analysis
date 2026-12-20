"""F2 Asia-range breakout. Usage: python fam_asia.py MKT [MKT ...]  (writes out/trades_asia_{MKT}.pkl)
          python fam_asia.py --eval MKT [MKT ...]   (evaluates the family over the given markets)"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

GRID = list(itertools.product([18 * 60, 20 * 60], [0, 120, 180], [360, 480, 600], [0, 1], [0.25, 0.5, 1.0]))
PARAMS = pd.DataFrame(GRID, columns=['S', 'E', 'X', 'sma', 'T']); PARAMS.index.name = 'vid'


@njit(cache=True)
def sim(O, H, L, C, a_rs, a_re, a_xe, a_fl, trend, atr, use_sma, T):
    k = len(a_rs)
    side = np.zeros(k, np.int64); ei = np.full(k, -1, np.int64); xi = np.full(k, -1, np.int64)
    pin = np.full(k, np.nan); pout = np.full(k, np.nan); risk = np.full(k, np.nan)
    for a in range(k):
        rs, re, xe, fl = a_rs[a], a_re[a], a_xe[a], a_fl[a]
        if re - rs < 6 or xe <= re or fl <= xe or not np.isfinite(atr[a]):
            continue
        hi = H[rs:re].max(); lo = L[rs:re].min()
        s = 0; j = re
        while j < xe:
            if C[j] > hi and (use_sma == 0 or trend[a] > 0):
                s = 1; break
            if C[j] < lo and (use_sma == 0 or trend[a] < 0):
                s = -1; break
            j += 1
        if s == 0:
            continue
        e = C[j]; stop = lo if s == 1 else hi; best = e
        q = j + 1; xp = np.nan
        while q < fl:
            if s == 1 and L[q] <= stop:
                xp = min(stop, O[q]); break
            if s == -1 and H[q] >= stop:
                xp = max(stop, O[q]); break
            if s == 1:
                best = max(best, C[q]); stop = max(stop, best - T * atr[a])
            else:
                best = min(best, C[q]); stop = min(stop, best + T * atr[a])
            q += 1
        if np.isnan(xp):
            q = fl - 1
            if q <= j:
                continue
            xp = C[q]
        side[a] = s; ei[a] = j; xi[a] = q; pin[a] = e; pout[a] = xp; risk[a] = abs(e - (lo if s == 1 else hi))
    return side, ei, xi, pin, pout, risk


def build(mk):
    d = lib.load_m1(mk)
    b = lib.resample(d, '5min')
    t = b.index
    dl = lib.daily_ny(d)
    sma = dl.c.rolling(20).mean()
    tr = pd.concat([dl.h - dl.l, (dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    trend = np.sign(dl.c - sma)
    days = pd.DatetimeIndex(sorted(set(t.tz_localize(None).normalize()))).to_series()
    days = days[days.dt.dayofweek < 5].index
    # previous completed daily bar (17:00 roll) before the breakout day's morning
    prev = dl.index.searchsorted(days) - 1
    ok = prev >= 0
    days = days[ok]; prev = prev[ok]
    tz = 'America/New_York'
    O, H, L, C = (b[c].to_numpy(float) for c in 'ohlc')
    rows = []
    for (S, E, X), sub in PARAMS.groupby(['S', 'E', 'X']):
        rs_t = (days - pd.Timedelta(days=1) + pd.to_timedelta(S, unit='m')).tz_localize(tz, ambiguous='NaT', nonexistent='NaT')
        # Monday: range starts on Sunday evening (calendar day before) - fine for FX/metals (Sunday open 17/18:00)
        re_t = (days + pd.to_timedelta(E, unit='m')).tz_localize(tz, ambiguous='NaT', nonexistent='NaT')
        xe_t = (days + pd.to_timedelta(X, unit='m')).tz_localize(tz, ambiguous='NaT', nonexistent='NaT')
        fl_t = (days + pd.Timedelta(hours=16)).tz_localize(tz, ambiguous='NaT', nonexistent='NaT')
        good = ~(rs_t.isna() | re_t.isna() | xe_t.isna() | fl_t.isna())
        rs = t.searchsorted(rs_t[good]); re = t.searchsorted(re_t[good]); xe = t.searchsorted(xe_t[good]); fl = t.searchsorted(fl_t[good])
        pv = prev[good]
        tr_a = trend.to_numpy()[pv]; atr_a = atr.to_numpy()[pv]
        for vid, (_, _, _, use_sma, T) in sub.iterrows():
            s, ei, xi, pin, pout, rk = sim(O, H, L, C, rs, re, xe, fl, tr_a, atr_a, int(use_sma), float(T))
            m = s != 0
            if not m.any():
                continue
            s, ei, xi, pin, pout, rk = s[m], ei[m], xi[m], pin[m], pout[m], rk[m]
            cost = lib.COST[mk]
            et = t[ei] + pd.Timedelta(minutes=5); xt = t[xi] + pd.Timedelta(minutes=5)
            gross = s * (pout / pin - 1) * 1e4; cb = cost / pin * 1e4
            rows.append(pd.DataFrame({'vid': vid, 'entry': et, 'side': s, 'hold': xt - et, 'gross': gross, 'cost_bp': cb,
                                      'net': gross - cb, 'r': (s * (pout - pin) - cost) / np.maximum(rk, 1e-9)}))
    trd = pd.concat(rows, ignore_index=True); trd['year'] = trd.entry.dt.year
    pd.to_pickle({'tr': trd, 'px': d.c, 'end': d.index[-1], 'start': d.index[0].year}, f'{lib.OUT}/trades_asia_{mk}.pkl')
    print(mk, len(trd), d.index[0], d.index[-1], flush=True)


def evaluate(mkts, tag):
    trs, px, ends, start = {}, {}, {}, {}
    for mk in mkts:
        z = pd.read_pickle(f'{lib.OUT}/trades_asia_{mk}.pkl')
        trs[mk] = z['tr']; px[mk] = z['px']; ends[mk] = z['end']; start[mk] = z['start']
    g = lib.Grid(PARAMS, ['S', 'E', 'X', 'T'])
    rows, picks = lib.evaluate(f'F2_asia_{tag}', trs, g, px, 'tod', 30, start, ends)
    R = pd.DataFrame(rows)
    orig = PARAMS[(PARAMS.S == 1200) & (PARAMS.E == 120) & (PARAMS.X == 480) & (PARAMS.sma == 1) & (PARAMS['T'] == 0.5)].index[0]
    for mk, tr in trs.items():
        t = tr[tr.vid == orig]
        R = pd.concat([R, pd.DataFrame([{'family': f'F2_asia_{tag}', 'market': mk, 'pick': 'original_rule', 'vid': orig,
                                          'des_bp': t[(t.year >= 2019) & (t.year <= 2022)].net.mean(),
                                          'test_n': (t.year >= 2023).sum(), 'test_bp': t[t.year >= 2023].net.mean(),
                                          'test_t': lib.tstat(t[t.year >= 2023].net),
                                          'by_year': ' '.join(f"{y}:{g_.net.mean():+.0f}({len(g_)})" for y, g_ in t.groupby('year'))}])])
    R.to_csv(f'{lib.OUT}/res_asia_{tag}.csv', index=False)
    json.dump(picks, open(f'{lib.OUT}/picks_asia_{tag}.json', 'w'), default=str, indent=1)
    print(R[['market', 'pick', 'vid', 'S', 'E', 'X', 'sma', 'T', 'des_n', 'des_bp', 'des_t', 'test_n', 'test_bp', 'test_t',
             'test_bp_2x', 'rand_p', 'DSR', 'r12_2019on_bp', 'by_year']].to_string())


if __name__ == '__main__':
    if sys.argv[1] == '--eval':
        evaluate(sys.argv[3:], sys.argv[2])
    else:
        for mk in sys.argv[1:]:
            build(mk)
