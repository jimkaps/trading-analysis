"""HistData.com free M1 (the site's own download form; same method as nq-prop-strategy/commodities/fetch_histdata.py).
Writes data/histraw/{PAIR}_{period}.zip and data/{PAIR}_hd_m1.pkl (index = New York local time, tz-aware).
Locked markets (metals) only to 2024-03.  usage: python fetch_hist.py PAIR FIRST_YEAR LAST_YEAR [LAST_MONTH_OF_LAST_YEAR]
"""
import io
import os
import re
import sys
import time
import zipfile

import pandas as pd
import requests

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, 'data', 'histraw')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def fetch(pair, year, month=None):
    fn = os.path.join(RAW, f'{pair}_{year}{month or 0:02d}.zip')
    if os.path.exists(fn):
        return fn
    s = requests.Session(); s.headers['User-Agent'] = UA
    path = f'/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}/{year}' + (f'/{month}' if month else '')
    page = s.get('https://www.histdata.com' + path, timeout=30).text
    tk = re.search(r'name="tk" id="tk" value="([0-9a-f]+)"', page)
    if not tk:
        raise RuntimeError('no token / file not offered')
    dm = re.search(r'name="datemonth" id="datemonth" value="(\d+)"', page).group(1)
    data = dict(tk=tk.group(1), date=str(year), datemonth=dm, platform='ASCII', timeframe='M1', fxpair=pair.upper())
    r = s.post('https://www.histdata.com/get.php', data=data, headers={'Referer': 'https://www.histdata.com' + path}, timeout=180)
    if r.content[:2] != b'PK':
        raise RuntimeError(f'not a zip ({len(r.content)} bytes)')
    open(fn, 'wb').write(r.content)
    time.sleep(2)
    return fn


def parse(fn):
    z = zipfile.ZipFile(fn)
    name = [n for n in z.namelist() if n.lower().endswith('.csv')][0]
    df = pd.read_csv(z.open(name), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'])
    df.index = pd.to_datetime(df.t, format='%Y%m%d %H%M%S')
    return df[['o', 'h', 'l', 'c']].astype(float)


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    pair, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    lastm = int(sys.argv[4]) if len(sys.argv) > 4 else None
    parts = []
    for y in range(y0, y1 + 1):
        periods = [None] if (y < y1 or lastm is None) else list(range(1, lastm + 1))
        for mth in periods:
            try:
                f = fetch(pair, y, mth)
            except Exception as e:  # noqa: BLE001
                if mth is None:     # current year is only offered month by month
                    for mm in range(1, 13):
                        try:
                            parts.append(parse(fetch(pair, y, mm)))
                        except Exception as e2:  # noqa: BLE001
                            print('skip', pair, y, mm, e2, flush=True)
                    continue
                print('skip', pair, y, mth, e, flush=True); continue
            parts.append(parse(f))
            print(pair, y, mth, len(parts[-1]), flush=True)
    d = pd.concat(parts).sort_index()
    d = d[~d.index.duplicated()]
    d.index = d.index.tz_localize('America/New_York', ambiguous='NaT', nonexistent='NaT')
    d = d[d.index.notna()]
    d.to_pickle(os.path.join(HERE, 'data', f'{pair}_hd_m1.pkl'))
    print(pair, 'DONE', len(d), d.index[0], d.index[-1], d.c.median(), flush=True)
