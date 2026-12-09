"""Phemex BTCUSDT perpetual 4h klines from the public API -> $DATA/phemex_4h.csv (default: this folder).

Usage: python fetch_phemex_4h.py 2022-06-01 2026-12-09
"""
import json, os, sys, time, urllib.request
import pandas as pd

URL = "https://api.phemex.com/exchange/public/md/v2/kline/list?symbol=BTCUSDT&resolution=14400&from={}&to={}"
STEP = 14400 * 900
DATA = os.environ.get("DATA", os.path.dirname(os.path.abspath(__file__)))


def main(a, b):
    t, end = int(pd.Timestamp(a).timestamp()), int(pd.Timestamp(b).timestamp())
    rows = []
    while t < end:
        for k in range(5):
            try:
                d = json.load(urllib.request.urlopen(URL.format(t, min(t + STEP, end)), timeout=30))
                if d["code"] == 0:
                    break
            except Exception:
                pass
            time.sleep(2 * (k + 1))
        rows += d["data"]["rows"]
        t += STEP
        time.sleep(0.3)
    k = pd.DataFrame(rows, columns=["t", "res", "last", "open", "high", "low", "close", "volume", "turnover", "sym"])
    k.index = pd.to_datetime(k.t.astype("int64"), unit="s")
    k.index.name = "time"
    k = k[["open", "high", "low", "close", "volume"]].astype(float)
    k = k[~k.index.duplicated()].sort_index()
    k.to_csv(f"{DATA}/phemex_4h.csv")
    print(len(k), k.index[0], k.index[-1])


if __name__ == "__main__":
    main(*sys.argv[1:3])
