"""Download free Yahoo daily data for G7 into ./data (raw OHLC + adjusted close)."""
import os, yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data')
os.makedirs(OUT, exist_ok=True)
SYMS = ['^NDX', '^GSPC', 'VUSTX', 'GC=F', 'GLD', 'VIXY', 'TLT']

for s in SYMS:
    raw = yf.download(s, start='1985-01-01', auto_adjust=False, progress=False, multi_level_index=False)
    raw = raw[['Open', 'High', 'Low', 'Close', 'Adj Close']].dropna(subset=['Close'])
    fn = os.path.join(OUT, s.replace('^', '').replace('=', '_') + '.csv')
    raw.to_csv(fn)
    print(s, len(raw), raw.index[0].date(), raw.index[-1].date())
