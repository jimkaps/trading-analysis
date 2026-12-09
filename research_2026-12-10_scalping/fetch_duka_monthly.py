"""Resumable Dukascopy 1-minute download: one parquet per month in data/<name>/, then joined.
Usage: DUKA_INSTR=USATECHIDXUSD python fetch_duka_monthly.py NAME START END [workers]"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import pandas as pd
sys.path.insert(0, "/home/user/trading-analysis")
import fetch_data  # noqa: E402  (reads DUKA_INSTR / DUKA_SCALE)

name, start, end = sys.argv[1], date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3])
W = int(sys.argv[4]) if len(sys.argv) > 4 else 12
root = f"/home/user/trading-analysis/data/{name}"
os.makedirs(root, exist_ok=True)
months = []
m = date(start.year, start.month, 1)
while m <= end:
    nxt = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    if not os.path.exists(f"{root}/{m:%Y-%m}.parquet"):
        months.append((m, [m + timedelta(i) for i in range((nxt - m).days) if (m + timedelta(i)).weekday() != 5]))
    m = nxt
alldays = [dd for _, ds in months for dd in ds]
it = ThreadPoolExecutor(W).map(fetch_data.fetch_day, alldays)  # all days in flight, results in order
for m, ds in months:
    frames = [x for x in (next(it) for _ in ds) if x is not None and len(x)]
    if frames:
        pd.concat(frames).sort_index().to_parquet(f"{root}/{m:%Y-%m}.parquet")
    print(f"{m:%Y-%m} {sum(len(x) for x in frames)} rows", flush=True)
parts = sorted(os.listdir(root))
d = pd.concat([pd.read_parquet(f"{root}/{p}") for p in parts]).sort_index()
d = d[~d.index.duplicated()]
d.to_parquet(f"/home/user/trading-analysis/data/{name}.parquet")
print("saved", len(d), d.index[0], d.index[-1])
