"""Binance public spot 1h klines (data.binance.vision monthly zips) -> data/bn1h_{SYM}.pkl (UTC, o h l c v).
Usage: python fetch_binance_1h.py SYM [SYM ...]
"""
import io
import os
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data')
URL = 'https://data.binance.vision/data/spot/monthly/klines/{s}/1h/{s}-1h-{y}-{m:02d}.zip'
S = requests.Session()


def month(args):
    s, y, m = args
    for _ in range(4):
        try:
            r = S.get(URL.format(s=s, y=y, m=m), timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            df = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6))
            df.columns = ['t', 'o', 'h', 'l', 'c', 'v']
            if df.t.iloc[0] > 1e14:          # 2025+ files are in microseconds
                df['t'] = df.t // 1000
            df.index = pd.to_datetime(df.t, unit='ms', utc=True)
            return df[['o', 'h', 'l', 'c', 'v']].astype(float)
        except Exception as e:  # noqa: BLE001
            err = e
    print('FAIL', s, y, m, err, flush=True)
    return None


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for s in sys.argv[1:]:
        f = os.path.join(OUT, f'bn1h_{s}.pkl')
        if os.path.exists(f):
            continue
        jobs = [(s, y, m) for y in range(2017, 2027) for m in range(1, 13) if (y, m) >= (2017, 8) and (y, m) <= (2026, 11)]
        with ThreadPoolExecutor(8) as ex:
            got = [g for g in ex.map(month, jobs) if g is not None]
        d = pd.concat(got).sort_index()
        d = d[~d.index.duplicated()]
        d.to_pickle(f)
        print(s, len(d), d.index[0], d.index[-1], flush=True)
