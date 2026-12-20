"""Run the full pre-registered grid for one universe; save yearly aggregates of every variant.
Usage: python grid.py <UNIVERSE> [...]"""
import sys
import time
import warnings
import numpy as np
import pandas as pd
import carrylib as cl

warnings.filterwarnings('ignore')
OUT = '../out'


def run_universe(u):
    t0 = time.time()
    data = cl.load_universe(u)
    P = cl.make_panel(u, data)
    G = cl.grid(u)
    A = np.zeros((len(G), 6, P.year.max() - 1986 + 1))
    for i, p in enumerate(G):
        g, c = P.run(p)
        A[i] = P.yearly(g, c)
    # live-market count per day at L=63 (coverage, not performance): defines when the universe is active
    S = P.sig[(63, 'SMA', 'raw')]
    nlive = (~np.isnan(S) & P.live & ~np.isnan(P.vol)).sum(1)
    cov = pd.Series(nlive, index=P.cal)
    first = cov[cov >= P.min_n].index.min()
    np.savez_compressed(f'{OUT}/grid_{u}.npz', A=A, keys=np.array([cl.vkey(p) for p in G]),
                        names=np.array(P.names), first_active=str(first.date()) if first is not pd.NaT else '',
                        costs=P.cost)
    cov.resample('YE').median().to_csv(f'{OUT}/coverage_{u}.csv')
    print(u, len(G), 'variants', f'{time.time() - t0:.0f}s', 'first active', first, 'markets', len(P.names),
          'median cost bp', round(np.median(P.cost) * 1e4, 1), flush=True)


if __name__ == '__main__':
    for u in sys.argv[1:]:
        run_universe(u)
