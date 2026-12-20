"""Download daily OHLCV (adjusted) for all event tickers + SPY/QQQ via yfinance into data/prices.pkl."""
import sys, pathlib, pickle, time
import pandas as pd, yfinance as yf

root = pathlib.Path(sys.argv[1])
ev = pd.read_csv(root / "data" / "events.csv")
tickers = sorted(set(ev.ticker)) + ["SPY", "QQQ"]
out, missing = {}, []
for i in range(0, len(tickers), 50):
    chunk = tickers[i:i + 50]
    df = yf.download(chunk, start="2006-06-01", end="2026-12-09", auto_adjust=True,
                     group_by="ticker", progress=False, threads=True)
    for t in chunk:
        try:
            x = df[t].dropna(subset=["Close"])
        except KeyError:
            x = pd.DataFrame()
        if len(x):
            out[t] = x[["Open", "High", "Low", "Close", "Volume"]]
        else:
            missing.append(t)
    time.sleep(1)
pickle.dump(out, open(root / "data" / "prices.pkl", "wb"))
pd.Series(missing, name="ticker").to_csv(root / "data" / "missing_tickers.csv", index=False)
print("got", len(out), "missing", len(missing))
