"""Binance USD-M BTCUSDT perpetual: 1-minute klines and funding-rate history -> parquet.

Usage: python fetch_perp_1m.py 2022-06 2026-10
Output: $EXEC_DATA/perp_1m.parquet (UTC index; open high low close volume taker_buy)
        $EXEC_DATA/funding.parquet (UTC index; rate)
"""
import io
import os
import subprocess
import sys
import zipfile

import pandas as pd

from fetch_perp_1s import DATA, months

BASE = "https://data.binance.vision/data/futures/um/monthly"


def get(url):
    r = subprocess.run(["curl", "-sf", "--retry", "4", url], capture_output=True)
    if r.returncode:
        return None
    z = zipfile.ZipFile(io.BytesIO(r.stdout))
    raw = z.read(z.namelist()[0]).decode()
    first = raw.split("\n", 1)[0]
    return pd.read_csv(io.StringIO(raw), header=0 if first[:1].isalpha() else None)


def main(a, b):
    k, f = [], []
    for ym in months(a, b):
        d = get(f"{BASE}/klines/BTCUSDT/1m/BTCUSDT-1m-{ym}.zip")
        d = d.iloc[:, [0, 1, 2, 3, 4, 5, 9]]
        d.columns = ["t", "open", "high", "low", "close", "volume", "taker_buy"]
        k.append(d)
        r = get(f"{BASE}/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{ym}.zip")
        if r is not None:
            r = r.iloc[:, [0, 2]]
            r.columns = ["t", "rate"]
            f.append(r)
        print(ym, len(d), 0 if r is None else len(r), flush=True)
    k = pd.concat(k)
    k.index = pd.to_datetime(k.pop("t").astype("int64"), unit="ms")
    k = k[~k.index.duplicated()].sort_index().astype(float)
    k.to_parquet(f"{DATA}/perp_1m.parquet")
    f = pd.concat(f)
    f.index = pd.to_datetime(f.pop("t").astype("int64"), unit="ms")
    f.sort_index().astype(float).to_parquet(f"{DATA}/funding.parquet")


if __name__ == "__main__":
    main(*sys.argv[1:3])
