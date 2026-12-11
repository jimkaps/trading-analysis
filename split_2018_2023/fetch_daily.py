"""Daily bars from Yahoo for the ETF / index strategies. Run: python fetch_daily.py"""
import yfinance as yf, time
for t in ["QQQ","SPY","IWM","DIA","TLT","GLD","SLV","^VIX","^VIX3M","^NDX","EFA","EEM","HYG","XLK","XLF","XLE","XLV","XLY","XLP","XLI","XLU","XLB"]:
    for _ in range(3):
        d = yf.download(t, period="max", auto_adjust=False, progress=False)
        if len(d): break
        time.sleep(3)
    d.columns = [c[0] for c in d.columns]
    d.to_parquet(f"data/d_{t.replace('^','')}.parquet"); print(t, d.shape, d.index[0].date(), d.index[-1].date())
