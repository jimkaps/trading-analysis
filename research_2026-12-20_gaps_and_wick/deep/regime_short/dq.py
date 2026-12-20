"""Data-quality scan (no performance numbers): per market/year share of bad bars.
zero  = High == Low (IBS undefined)
hl_oc = High == max(Open,Close) and Low == min(Open,Close) (H/L likely synthetic)
o_pc  = Open == previous Close (fake open, gap trigger unusable)
"""
import os, pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'data')
MK = ['NDX', 'GSPC', 'RUT', 'DJI', 'GDAXI', 'FTSE', 'N225', 'STOXX50E', 'HSI', 'BTC', 'ETH']
out = []
for m in MK:
    x = pd.read_csv(os.path.join(DATA, m + '.csv'), index_col=0, parse_dates=True)
    x = x[~x.index.duplicated()].sort_index().dropna(subset=['Close'])
    pc = x.Close.shift(1)
    f = pd.DataFrame({'zero': (x.High - x.Low).abs() < 1e-9,
                      'hl_oc': (np.isclose(x.High, np.maximum(x.Open, x.Close)) &
                                np.isclose(x.Low, np.minimum(x.Open, x.Close))),
                      'o_pc': np.isclose(x.Open, pc, rtol=1e-6)})
    g = f.groupby(x.index.year).mean()
    g['market'] = m
    out.append(g)
D = pd.concat(out)
D.index.name = 'year'
D.to_csv(os.path.join(HERE, 'out', 'data_quality.csv'))
for m in MK:
    g = D[D.market == m]
    print(m, ' '.join(f"{y}:{r.zero:.2f}/{r.hl_oc:.2f}/{r.o_pc:.2f}" for y, r in g.iterrows() if y <= 2012 or y % 5 == 0))
