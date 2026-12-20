"""F4 wick catcher on Binance USD-M perp 1m (BTC, ETH, SOL)."""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

COINS = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']
COST = 7.0   # 1 bp maker in + 6 bp taker out


@njit(cache=True)
def run(O, L, C, X, h):
    n = len(C)
    ent = []; ret = []
    i = 1
    while i < n - h - 1:
        x = X[i]
        if not (x > 0):
            i += 1; continue
        lim = C[i - 1] * (1 - x)
        if L[i] <= lim * (1 - 1e-4):
            f = min(lim, O[i])
            ent.append(i); ret.append((C[i + h] / f - 1) * 1e4)
            i += h + 1
        else:
            i += 1
    return np.array(ent), np.array(ret)


def main():
    specs = [('pct', v) for v in (0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0)] + [('sd', v) for v in (8, 12, 16, 24)]
    grid = [(k, v, h) for (k, v) in specs for h in (5, 15, 30, 60)]
    params = pd.DataFrame(grid, columns=['kind', 'd', 'h']); params.index.name = 'vid'
    trs = {}; px = {}; ends = {}; start = {}
    for m in COINS:
        d = pd.read_pickle(f'{lib.EDGE}/cryptok/{m}_m1.pkl')
        d = d[d.v > 0]
        r = np.log(d.c).diff()
        sd = r.rolling(1440, min_periods=600).std().shift(1).to_numpy()
        O, L, C = (d[c].to_numpy(float) for c in ('o', 'l', 'c'))
        rows = []
        for vid, kind, v, h in params.itertuples():
            X = np.full(len(C), v / 100) if kind == 'pct' else v * sd
            e, g = run(O, L, C, X, int(h))
            if len(e) == 0:
                continue
            et = d.index[e]
            rows.append(pd.DataFrame({'vid': vid, 'entry': et, 'side': 1, 'hold': pd.Timedelta(minutes=int(h)),
                                      'gross': g, 'cost_bp': COST, 'net': g - COST}))
        tr = pd.concat(rows, ignore_index=True); tr['year'] = tr.entry.dt.year
        trs[m] = tr; px[m] = d.c; ends[m] = d.index[-1]; start[m] = d.index[0].year
        print(m, len(tr), flush=True)
    pd.to_pickle({'trs': trs, 'params': params}, f'{lib.OUT}/trades_wick.pkl')
    # neighbours along d within the same kind, and along h
    g = lib.Grid(params, ['d', 'h'])
    rows, picks = lib.evaluate('F4_wick', trs, g, px, 'any', 15, start, ends)
    R = pd.DataFrame(rows)
    # lumpiness: test mean without the 3 best trades for the picks
    for i, row in R.iterrows():
        if row['pick'] in ('family', 'market') and pd.notna(row.get('vid')):
            t = trs[row['market']]; t = t[(t.vid == row['vid']) & (t.year >= 2023)].net.sort_values()
            R.loc[i, 'test_bp_ex_top3'] = t.iloc[:-3].mean() if len(t) > 5 else np.nan
    R.to_csv(f'{lib.OUT}/res_wick.csv', index=False)
    json.dump(picks, open(f'{lib.OUT}/picks_wick.json', 'w'), default=str, indent=1)
    print(R[['market', 'pick', 'vid', 'kind', 'd', 'h', 'des_n', 'des_bp', 'des_t', 'test_n', 'test_bp', 'test_t', 'test_bp_2x',
             'test_bp_ex_top3', 'rand_p', 'DSR', 'by_year']].to_string())


if __name__ == '__main__':
    main()
