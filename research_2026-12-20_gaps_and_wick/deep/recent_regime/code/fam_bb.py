"""F3 Bollinger breakout. Usage: python fam_bb.py crypto|futures"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

GROUP = sys.argv[1]
COINS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT', 'LINKUSDT', 'LTCUSDT', 'AVAXUSDT']
FUT = ['USATECHIDXUSD', 'USA500IDXUSD', 'XAUUSD', 'BCOUSD']   # RTY: Dukascopy blocked; Brent added (open market)


@njit(cache=True)
def sim(O, H, L, C, atr, mid, up, lo, ema, s, use_ema, T):
    n = len(C)
    ent = []; ext = []; sd = []; px_in = []; px_out = []; risk = []
    i = 210
    while i < n - 2:
        side = 0
        if C[i] > up[i] and (use_ema == 0 or C[i] > ema[i]):
            side = 1
        elif C[i] < lo[i] and (use_ema == 0 or C[i] < ema[i]):
            side = -1
        if side == 0 or not np.isfinite(atr[i]):
            i += 1; continue
        e = O[i + 1]; stop = e - side * s * atr[i]
        j = i + 1; xp = np.nan
        while j < n:
            if side == 1 and L[j] <= stop:
                xp = min(stop, O[j]); break
            if side == -1 and H[j] >= stop:
                xp = max(stop, O[j]); break
            if j - i >= T:
                xp = C[j]; break
            if side == 1 and mid[j] > stop:
                stop = mid[j]
            if side == -1 and mid[j] < stop:
                stop = mid[j]
            j += 1
        if j >= n:
            break
        ent.append(i + 1); ext.append(j); sd.append(side); px_in.append(e); px_out.append(xp); risk.append(s * atr[i])
        i = j + 1 if j > i else i + 1
    return np.array(ent), np.array(ext), np.array(sd), np.array(px_in), np.array(px_out), np.array(risk)


def indicators(b, n, w):
    c = b.c
    mid = c.rolling(n).mean(); sd = c.rolling(n).std(ddof=0)
    tr = pd.concat([b.h - b.l, (b.h - c.shift()).abs(), (b.l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    ema = c.ewm(span=200, adjust=False).mean()
    return atr.to_numpy(), mid.to_numpy(), (mid + w * sd).to_numpy(), (mid - w * sd).to_numpy(), ema.to_numpy()


def bars_for(m):
    if GROUP == 'crypto':
        h = pd.read_pickle(f'{lib.DATA}/bn1h_{m}.pkl')
        h = h[h.v > 0]
        h4 = lib.resample(h, '4h')
        return {60: h, 240: h4}
    d = lib.load_m1(m)
    h = lib.resample(d, '60min')
    x = d.copy(); x.index = x.index.tz_convert('UTC')
    h4 = lib.resample(x, '4h'); h4.index = h4.index.tz_convert('America/New_York')
    return {60: h, 240: h4}


def main():
    mkts = COINS if GROUP == 'crypto' else FUT
    grid = list(itertools.product([60, 240], [20, 30, 40], [2.0, 2.5, 3.0], [1.0, 1.5, 2.5], [0, 1]))
    params = pd.DataFrame(grid, columns=['tf', 'n', 'w', 's', 'ema']); params.index.name = 'vid'
    trs = {}; px = {}; ends = {}; start = {}
    for m in mkts:
        B = bars_for(m)
        px[m] = B[60].c
        ends[m] = B[60].index[-1]; start[m] = B[60].index[0].year
        rows = []
        for vid, tf, n, w, s, ema in params.itertuples():
            tf, n, ema = int(tf), int(n), int(ema)
            b = B[tf]
            atr, mid, up, lo, em = indicators(b, n, w)
            e, x, sd, pi, po, rk = sim(*(b[c].to_numpy(float) for c in 'ohlc'), atr, mid, up, lo, em, s, ema,
                                       50 if tf == 60 else 100)
            if len(e) == 0:
                continue
            idx = b.index
            et = idx[e]; xt = idx[x] + pd.Timedelta(minutes=int(tf))
            gross = sd * (po / pi - 1) * 1e4
            cost = np.full(len(e), lib.CRYPTO_RT_BP) if GROUP == 'crypto' else lib.COST[m] / pi * 1e4
            rows.append(pd.DataFrame({'vid': vid, 'entry': et, 'side': sd, 'hold': xt - et, 'gross': gross,
                                      'cost_bp': cost, 'net': gross - cost, 'r': (sd * (po - pi) - cost * pi / 1e4) / rk}))
        tr = pd.concat(rows, ignore_index=True)
        tr['year'] = tr.entry.dt.year
        trs[m] = tr
        print(m, len(tr), 'trades over all variants', ends[m], flush=True)
    pd.to_pickle({'trs': trs, 'params': params}, f'{lib.OUT}/trades_bb_{GROUP}.pkl')
    g = lib.Grid(params, ['n', 'w', 's'])
    rows, picks = lib.evaluate(f'F3_bb_{GROUP}', trs, g, px, 'any', 15, start, ends)
    pd.DataFrame(rows).to_csv(f'{lib.OUT}/res_bb_{GROUP}.csv', index=False)
    json.dump(picks, open(f'{lib.OUT}/picks_bb_{GROUP}.json', 'w'), default=str, indent=1)
    print(pd.DataFrame(rows)[['market', 'pick', 'vid', 'des_bp', 'des_t', 'test_n', 'test_bp', 'test_t', 'test_bp_2x', 'rand_p', 'DSR']].to_string())


if __name__ == '__main__':
    main()
