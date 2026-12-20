"""Download free daily data into ./data.
Yahoo (yfinance, raw OHLC) for the cash indices; Binance public spot klines (no key) for BTC/ETH.
NDX and GSPC are copied from ../../gaps_check/g7_falling_markets/data (same Yahoo download, reused).
"""
import os, shutil, time, json, urllib.request
import pandas as pd, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data'); os.makedirs(OUT, exist_ok=True)
G7 = os.path.join(HERE, '..', '..', 'gaps_check', 'g7_falling_markets', 'data')

for f in ['NDX.csv', 'GSPC.csv']:
    shutil.copy(os.path.join(G7, f), os.path.join(OUT, f))

YAHOO = {'RUT': '^RUT', 'DJI': '^DJI', 'GDAXI': '^GDAXI', 'FTSE': '^FTSE', 'N225': '^N225',
         'STOXX50E': '^STOXX50E', 'HSI': '^HSI'}
for name, s in YAHOO.items():
    raw = yf.download(s, start='1985-01-01', auto_adjust=False, progress=False, multi_level_index=False)
    raw = raw[['Open', 'High', 'Low', 'Close']].dropna(subset=['Close'])
    raw.to_csv(os.path.join(OUT, name + '.csv'))
    print(name, len(raw), raw.index[0].date(), raw.index[-1].date())


def binance(sym):
    rows, start = [], 1500000000000  # 2017-07-14
    while True:
        url = f'https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&startTime={start}&limit=1000'
        req = urllib.request.Request(url, headers={'User-Agent': 'python-research-client'})
        k = json.loads(urllib.request.urlopen(req, timeout=30).read())
        if not k:
            break
        rows += k
        start = k[-1][0] + 86400000
        if len(k) < 1000:
            break
        time.sleep(0.3)
    df = pd.DataFrame(rows).iloc[:, :5]
    df.columns = ['Date', 'Open', 'High', 'Low', 'Close']
    df['Date'] = pd.to_datetime(df.Date, unit='ms').dt.normalize()
    df = df.set_index('Date').astype(float)
    return df


for name, s in {'BTC': 'BTCUSDT', 'ETH': 'ETHUSDT'}.items():
    df = binance(s)
    df.to_csv(os.path.join(OUT, name + '.csv'))
    print(name, len(df), df.index[0].date(), df.index[-1].date())
