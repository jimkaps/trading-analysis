"""Phemex BTCUSDT perpetual 1-minute klines from the public API -> $EXEC_DATA/phemex_1m.parquet.

Usage: python fetch_phemex_1m.py 2023-01-01 2026-11-01
"""
import json
import subprocess
import sys
import time

import pandas as pd

from fetch_perp_1s import DATA

URL = "https://api.phemex.com/exchange/public/md/v2/kline/list?symbol=BTCUSDT&resolution=60&from={}&to={}"
STEP = 1000 * 60


def main(a, b):
    t, end = int(pd.Timestamp(a).timestamp()), int(pd.Timestamp(b).timestamp())
    rows = []
    while t < end:
        for k in range(5):
            r = subprocess.run(["curl", "-s", "-m", "30", URL.format(t, t + STEP)], capture_output=True, text=True)
            try:
                d = json.loads(r.stdout)
                if d["code"] == 0:
                    break
            except (ValueError, KeyError):
                pass
            time.sleep(2 * (k + 1))
        rows += d["data"]["rows"]
        t += STEP
        time.sleep(0.15)
        if len(rows) and t % (STEP * 200) < STEP:
            print(pd.Timestamp(t, unit="s"), len(rows), flush=True)
    k = pd.DataFrame(rows, columns=["t", "res", "last", "open", "high", "low", "close", "volume", "turnover", "sym"])
    k.index = pd.to_datetime(k.t.astype("int64"), unit="s")
    k = k[["open", "high", "low", "close", "volume"]].astype(float)
    k = k[~k.index.duplicated()].sort_index()
    k.to_parquet(f"{DATA}/phemex_1m.parquet")
    print("done", len(k), k.index[0], k.index[-1])


if __name__ == "__main__":
    main(*sys.argv[1:3])
