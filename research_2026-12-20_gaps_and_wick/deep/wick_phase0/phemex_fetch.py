"""Download Phemex USDT-perp 1m klines (public API, no key) for ETH and SOL, 2023-01-01 to 2026-12-01."""
import json, os, time, urllib.request
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
S, E = int(pd.Timestamp('2023-01-01', tz='UTC').timestamp()), int(pd.Timestamp('2026-12-01', tz='UTC').timestamp())
for sym in [s for s in ('ETHUSDT', 'SOLUSDT') if not os.path.exists(f'{HERE}/phemex_{s}_m1.pkl')]:
    rows = []
    t = S
    while t < E:
        url = f'https://api.phemex.com/exchange/public/md/v2/kline/list?symbol={sym}&resolution=60&from={t}&to={t + 60000}'
        for k in range(6):
            try:
                r = json.load(urllib.request.urlopen(url, timeout=30))['data']['rows']; break
            except Exception as e:
                print('retry', t, e, flush=True); time.sleep(3 * (k + 1))
        else:
            raise SystemExit('failed at ' + str(t))
        rows += r
        t += 60000
        time.sleep(0.12)
    d = pd.DataFrame(rows, columns=['ts', 'iv', 'lastc', 'o', 'h', 'l', 'c', 'v', 'turn', 'sym'])
    d = d.drop_duplicates('ts').sort_values('ts')
    d.index = pd.to_datetime(d.ts, unit='s', utc=True)
    d = d[['o', 'h', 'l', 'c', 'v', 'turn']].astype(float)
    d.to_pickle(f'{HERE}/phemex_{sym}_m1.pkl')
    print(sym, len(d), d.index[0], d.index[-1], flush=True)
print('DONE')
