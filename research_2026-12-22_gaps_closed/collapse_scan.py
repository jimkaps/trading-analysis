"""Daily bars of every Binance USDT perp ever listed (monthly files) -> OUT.csv.   Usage: python collapse_scan.py OUT.csv"""
import io, re, sys, time, zipfile, urllib.request, urllib.error
from urllib.parse import quote
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
B, V, K = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=', 'https://data.binance.vision/', 'data/futures/um/monthly/klines/'
def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(u, timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(1 + k)
        except Exception: time.sleep(1 + k)
    raise RuntimeError(u)
def ls(p, tag):
    o, m = [], ''
    while True:
        x = get(B + quote(p) + '&marker=' + quote(m)).decode(); o += re.findall(tag, x)
        if '<IsTruncated>true' not in x: return o
        m = re.search('<NextMarker>(.*?)</NextMarker>', x)[1]
def daily(s):
    R = []
    for k in ls(f'{K}{s}/1d/', r'<Key>([^<]+\.zip)</Key>'):
        if k[-11:-4] > '2026-11': continue
        z = zipfile.ZipFile(io.BytesIO(get(V + quote(k)))); t = z.read(z.namelist()[0])
        R.append(np.loadtxt(io.StringIO(t.decode()), delimiter=',', skiprows=int(t[:1] == b'o'), usecols=range(6), ndmin=2))
    if R: d = pd.DataFrame(np.concatenate(R), columns=list('tohlcv')); d['s'] = s[:-4]; return d.sort_values('t')
def some(L):
    with ThreadPoolExecutor(16) as ex: return [d for d in ex.map(daily, L) if d is not None]
if __name__ == '__main__':
    t0 = time.time(); S = [x for x in ls(K, rf'<Prefix>{K}([^/<]+)/</Prefix>') if x.endswith('USDT')]; print(len(S), 'symbols', flush=True)
    with ProcessPoolExecutor(4) as ex:
        D = []
        for i, r in enumerate(ex.map(some, [S[i:i + 40] for i in range(0, len(S), 40)])): D += r; print(i, len(D), round(time.time() - t0), flush=True)
    pd.concat(D).to_csv(sys.argv[1], index=False)
