"""Daily Yahoo data for month_end_rebalance.py and opex.py (9 Dec 2026).
Usage: python fetch_yahoo.py OUT_DIR   (pip install yfinance)"""
import os, sys
import yfinance as yf

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for t in ["^NDX", "^GSPC", "VFINX", "VUSTX", "^IRX", "QQQ", "SPY", "TLT"]:
    d = yf.download(t, period="max", auto_adjust=False, progress=False)
    d.to_csv(f"{out}/{t.replace('^', '')}.csv")
    print(t, len(d), d.index[0].date(), d.index[-1].date())
