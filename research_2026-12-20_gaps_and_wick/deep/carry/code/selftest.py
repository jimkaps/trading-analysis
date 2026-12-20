"""Checks: (1) no look-ahead for every categorical setting (results to a date unchanged when later data is removed);
(2) yearly-aggregate Sharpe equals the direct Sharpe; (3) T3 base cell reproduced on real data."""
import sys
import numpy as np
import pandas as pd
import carrylib as cl


def synth():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range('1990-01-01', periods=2600)
    data = {}
    for i, n in enumerate(cl.UNIVERSES['ALLCOM'][:12]):
        p = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.012, len(idx)))), index=idx)
        f = pd.DataFrame({'adj': p, 'PRICE': p, 'PRICE_CONTRACT': idx.year * 10000 + ((idx.month - 1) // 3 * 3 + 3) * 100})
        f['carry'] = pd.Series(rng.normal(0, 0.1, len(idx)), index=idx).rolling(20, min_periods=1).mean()
        f.attrs['cost'] = 0.0003
        data[n] = f
    return idx, data


def main():
    idx, data = synth()
    cut = idx[2000]
    groups = {'A': list(data)[:6], 'B': list(data)[6:]}
    full = cl.Panel(data, idx[0], idx[-1], groups)
    short = {}
    for k, f in data.items():
        short[k] = f.loc[:cut].copy()
        short[k].attrs = f.attrs
    trunc = cl.Panel(short, idx[0], cut, groups)
    m = len(trunc.cal)
    tried = 0
    for p in cl.grid('ALLCOM'):
        if p['q'] != cl.Q_GRID[1] and p['L'] not in (1, 63, 252):
            continue
        g1, c1 = full.run(p)
        g2, c2 = trunc.run(p)
        assert np.allclose(g1[:m], g2) and np.allclose(c1[:m], c2), cl.vkey(p)
        tried += 1
    p = cl.grid('ALLCOM')[5]
    g, c = full.run(p)
    A = full.yearly(g, c)
    y0, y1 = 1992, 1998
    sh, t, n = cl.agg_sharpe(A, y0, y1, 2.0)
    r = pd.Series(g - 2 * c, index=full.cal).loc[str(y0):str(y1)]
    direct = r.mean() / r.std(ddof=0) * np.sqrt(252)
    assert abs(sh - direct) < 1e-9, (sh, direct)
    print(f'selftest 1-2 passed: {tried} variants show no look-ahead; aggregate Sharpe matches direct ({sh:.4f})')
    if len(sys.argv) > 1 and sys.argv[1] == 'real':
        data = cl.load_universe('ALLCOM')
        P = cl.make_panel('ALLCOM', data)
        p = dict(mode='LS', L=63, smooth='SMA', norm='raw', q=1 / 3, reb='M', wt='iv', pvt='static', neutral=False)
        g, c = P.run(p)
        r = pd.Series(g - c, index=P.cal)
        for w, a, b in (('design', '1988', '2006'), ('validation', '2007', '2024-03')):
            print('T3 cell', w, {k: round(v, 3) for k, v in cl.stats(r.loc[a:b]).items()})
        print('T3 reported: design 0.751 t 3.33; validation 0.508 t 2.15')


if __name__ == '__main__':
    main()
