"""Dukascopy public 1-minute BID candles -> data/{INS}_m1.pkl (UTC index, o h l c v).
Same endpoint/approach as nq-es-edge-search/code/fx_fetch.py.
Locked markets (metals) are fetched only to 2024-03-31: the Apr 2024+ window stays closed.
Usage: python fetch_duka.py INS START_YEAR END_DATE(YYYY-MM-DD)
"""
import lzma
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import numpy as np
import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data')
URL = 'http://datafeed.dukascopy.com/datafeed/{i}/{y:04d}/{m:02d}/{d:02d}/BID_candles_min_1.bi5'
S = requests.Session()
S.headers['User-Agent'] = 'Mozilla/5.0 (data-fetch)'


def day(args):
    ins, d = args
    err = None
    for k in range(10):
        try:
            r = S.get(URL.format(i=ins, y=d.year, m=d.month - 1, d=d.day), timeout=30)
            if r.status_code == 404 or not r.content:
                return None
            if r.status_code in (429, 503):
                err = r.status_code; time.sleep(5 * (k + 1)); continue
            r.raise_for_status()
            a = np.frombuffer(lzma.decompress(r.content), dtype='>u4').reshape(-1, 6)
            v = np.frombuffer(a.tobytes(), dtype='>f4').reshape(-1, 6)[:, 5]
            keep = v > 0
            a = a[keep]; v = v[keep]
            if not len(a):
                return None
            t = pd.Timestamp(d, tz='UTC') + pd.to_timedelta(a[:, 0].astype(np.int64), unit='s')
            o, c, l, h = (a[:, j].astype(float) for j in (1, 2, 3, 4))   # raw integer points; scaled later
            return pd.DataFrame({'o': o, 'h': h, 'l': l, 'c': c, 'v': v.astype(float)}, index=t)
        except Exception as e:  # noqa: BLE001
            err = e; time.sleep(1 + 2 * k)
    print('MISSING', ins, d, err, file=sys.stderr, flush=True)
    return 'missing'


if __name__ == '__main__':
    ins, y0, end = sys.argv[1], int(sys.argv[2]), date.fromisoformat(sys.argv[3])
    scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1e3
    os.makedirs(OUT, exist_ok=True)
    f = os.path.join(OUT, f'{ins}_m1.pkl')
    parts = []
    for y in range(y0, end.year + 1):
        fy = os.path.join(OUT, f'{ins}_{y}_raw.pkl')
        if os.path.exists(fy):
            parts.append(pd.read_pickle(fy)); continue
        days = [date(y, 1, 1) + timedelta(i) for i in range(366)]
        days = [d for d in days if d.year == y and d <= end and d.weekday() != 5]
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(day, [(ins, d) for d in days]))
        miss = sum(isinstance(g, str) for g in got)
        dfs = [g for g in got if isinstance(g, pd.DataFrame)]
        if not dfs:
            print(ins, y, 'no data', flush=True); continue
        py = pd.concat(dfs)
        py.to_pickle(fy); parts.append(py)
        print(ins, y, len(py), 'missing days', miss, flush=True)
    m1 = pd.concat(parts).sort_index()
    m1 = m1[~m1.index.duplicated()]
    for c in 'ohlc':
        m1[c] = m1[c] / scale
    m1.to_pickle(f)
    print(ins, 'DONE', len(m1), m1.index[0], m1.index[-1], 'median close', m1.c.median(), flush=True)
