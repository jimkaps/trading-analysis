"""Phase 0: confirm each 1m-model fill on Binance USD-M aggTrades (data.binance.vision daily files).
Per fill minute T (UTC), limit = prev 1m close x 0.98, post-only, placed at T + lat seconds:
 - rejected if the last trade before placement is already <= limit (post-only would cross);
 - filled if a trade prints <= limit x (1 - 1e-4) after placement and before T + 60 s;
 - through-notional = USDT traded strictly below the limit after placement (size that must have hit resting bids).
Exit as in the model: market at the 1m close 60 minutes later. Net = gross - 7 bp."""
import io, os, sys, zipfile, urllib.request, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
f = pd.read_csv(f'{HERE}/fills_1m.csv', parse_dates=['t', 'exit_t'])
f['day'] = f.t.dt.strftime('%Y-%m-%d')
LATS = [0, 1, 2, 5]
out = []
done = set()
part = f'{HERE}/check_rows.csv'
if os.path.exists(part):
    prev = pd.read_csv(part); out = prev.to_dict('records'); done = set(zip(prev.coin, prev.t))
for (coin, day), grp in f.groupby(['coin', 'day']):
    todo = [r for r in grp.itertuples() if (coin, str(r.t)) not in done]
    if not todo: continue
    url = f'https://data.binance.vision/data/futures/um/daily/aggTrades/{coin}/{coin}-aggTrades-{day}.zip'
    for k in range(4):
        try:
            raw = urllib.request.urlopen(url, timeout=120).read(); break
        except Exception as e:
            print('retry', url, e, flush=True); time.sleep(5 * (k + 1))
    else:
        for r in todo: out.append(dict(coin=coin, t=str(r.t), status='no_data'))
        continue
    z = zipfile.ZipFile(io.BytesIO(raw)); name = z.namelist()[0]
    first = z.open(name).readline().decode()
    hdr = 0 if first[0].isalpha() else None
    a = pd.read_csv(z.open(name), header=hdr, usecols=[1, 2, 5], names=None if hdr == 0 else ['price', 'quantity', 'transact_time'])
    a.columns = ['price', 'qty', 'ts']
    a = a.sort_values('ts', kind='stable')
    ts = a.ts.to_numpy(); px = a.price.to_numpy(float); q = a.qty.to_numpy(float)
    for r in todo:
        T = int(pd.Timestamp(r.t).timestamp() * 1000)
        lo, hi = np.searchsorted(ts, T), np.searchsorted(ts, T + 60000)
        row = dict(coin=coin, t=str(r.t), lim=r.lim, l_1m=r.l, n_trades=int(hi - lo), status='ok',
                   min_px=float(px[lo:hi].min()) if hi > lo else np.nan,
                   net=(r.exit_c / r.lim - 1) * 1e4 - 7, net_model=r.net_model)
        for lat in LATS:
            p0 = np.searchsorted(ts, T + lat * 1000)
            last = px[p0 - 1] if p0 > 0 else r.prev_c
            rej = last <= r.lim
            seg = slice(p0, hi)
            hit = px[seg] <= r.lim * (1 - 1e-4)
            fill = (not rej) and bool(hit.any())
            below = px[seg] < r.lim
            row[f'rej{lat}'] = bool(rej)
            row[f'fill{lat}'] = fill
            row[f'thru{lat}'] = float((px[seg][below] * q[seg][below]).sum()) if not rej else 0.0
            row[f'tfirst{lat}'] = float((ts[seg][hit][0] - T) / 1000) if fill else np.nan
        out.append(row)
    pd.DataFrame(out).to_csv(part, index=False)
    print(coin, day, len(raw) // 1_000_000, 'MB', flush=True)
print('DONE', flush=True)
