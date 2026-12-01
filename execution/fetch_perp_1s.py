"""Download Binance USD-M BTCUSDT perpetual aggTrades month by month and reduce them to 1-second bars.

Output: $EXEC_DATA/perp_1s_YYYY-MM.parquet with columns
  ts (int64, unix second), low, high, close (trade prices), vol (BTC), buy_vol (taker-buy BTC)
Seconds with no trades are absent. The raw zip/csv is deleted after each month (~0.7 GB zipped).

Usage: python fetch_perp_1s.py 2023-01 2026-10
"""
import os
import subprocess
import sys

import polars as pl

DATA = os.environ.get("EXEC_DATA", "/home/user/data/binance")
URL = "https://data.binance.vision/data/futures/um/monthly/aggTrades/BTCUSDT/BTCUSDT-aggTrades-{}.zip"


def months(a, b):
    y, m = map(int, a.split("-"))
    y2, m2 = map(int, b.split("-"))
    while (y, m) <= (y2, m2):
        yield f"{y}-{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def one(ym):
    out = f"{DATA}/perp_1s_{ym}.parquet"
    if os.path.exists(out):
        return
    lock = f"{DATA}/agg_{ym}.lock"
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))   # another worker has this month
    except FileExistsError:
        return
    z, csv = f"{DATA}/agg_{ym}.zip", f"{DATA}/agg_{ym}.csv"
    if not os.path.exists(z):
        subprocess.run(["curl", "-sf", "--retry", "4", "-o", z, URL.format(ym)], check=True)
    subprocess.run(f"unzip -p {z} > {csv}", shell=True, check=True)
    os.remove(z)
    with open(csv) as f:
        has_header = f.readline().startswith("agg")
    cols = ["id", "price", "qty", "f", "l", "t", "maker"]
    lf = pl.scan_csv(csv, has_header=has_header, new_columns=cols,
                     schema_overrides={"price": pl.Float64, "qty": pl.Float64, "t": pl.Int64,
                                       "maker": pl.Utf8})
    df = (lf.select((pl.col("t") // 1000).alias("ts"), "price", "qty",
                    pl.col("maker").str.to_lowercase().eq("true").alias("mk"))
            .group_by("ts")
            .agg(pl.col("price").min().alias("low"), pl.col("price").max().alias("high"),
                 pl.col("price").last().alias("close"), pl.col("qty").sum().alias("vol"),
                 pl.col("qty").filter(~pl.col("mk")).sum().alias("buy_vol"))
            .sort("ts").collect(engine="streaming"))
    df.write_parquet(out)
    os.remove(csv)
    os.remove(lock)
    print(ym, len(df), flush=True)


if __name__ == "__main__":
    ms = list(months(sys.argv[1], sys.argv[2]))
    if len(sys.argv) > 3:                       # worker k of n: python fetch_perp_1s.py A B k n
        k, n = int(sys.argv[3]), int(sys.argv[4])
        ms = ms[k::n]
    for ym in ms:
        one(ym)
