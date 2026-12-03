"""Download Binance USDT-M perpetual 15-minute klines and funding rates (data.binance.vision, public).

Saves data/alts/<SYM>_15m.parquet and data/alts/<SYM>_funding.parquet (git-ignored).
Usage: python altcoins/fetch_alts.py [SYM ...]
"""
import io, sys, zipfile, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import requests

COINS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "LTCUSDT",
         "AVAXUSDT", "LINKUSDT", "TRXUSDT", "DOTUSDT", "BCHUSDT", "ATOMUSDT", "NEARUSDT", "FILUSDT",
         "AAVEUSDT", "UNIUSDT", "ETCUSDT", "XLMUSDT", "APTUSDT", "ARBUSDT", "OPUSDT", "INJUSDT",
         "SUIUSDT", "1000PEPEUSDT", "WIFUSDT", "TIAUSDT", "SEIUSDT", "HYPEUSDT", "TONUSDT"]
BASE = "https://data.binance.vision/data/futures/um/monthly"
OUT = Path(__file__).resolve().parent.parent / "data" / "alts"
S = requests.Session()


def months():
    d = dt.date(2019, 9, 1)
    end = dt.date(2026, 11, 1)
    while d < end:
        yield f"{d.year}-{d.month:02d}"
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def get(url):
    for _ in range(4):
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            return z.read(z.namelist()[0])
        except requests.RequestException:
            continue
    return None


def kl(sym, m):
    raw = get(f"{BASE}/klines/{sym}/15m/{sym}-15m-{m}.zip")
    if raw is None:
        return None
    df = pd.read_csv(io.BytesIO(raw), header=None, usecols=range(6))
    if not str(df.iloc[0, 0]).isdigit():
        df = df.iloc[1:]
    df.columns = ["t", "open", "high", "low", "close", "volume"]
    return df.astype(float)


def fr(sym, m):
    raw = get(f"{BASE}/fundingRate/{sym}/{sym}-fundingRate-{m}.zip")
    if raw is None:
        return None
    df = pd.read_csv(io.BytesIO(raw))
    return df.iloc[:, [0, 2]].set_axis(["t", "rate"], axis=1).astype(float)


def fetch(sym):
    OUT.mkdir(parents=True, exist_ok=True)
    ms = list(months())
    with ThreadPoolExecutor(12) as ex:
        k = [x for x in ex.map(lambda m: kl(sym, m), ms) if x is not None]
        f = [x for x in ex.map(lambda m: fr(sym, m), ms) if x is not None]
    if not k:
        print(sym, "no data"); return
    k = pd.concat(k)
    k.index = pd.to_datetime(k.pop("t").astype("int64"), unit="ms")
    k = k[~k.index.duplicated()].sort_index()
    k.to_parquet(OUT / f"{sym}_15m.parquet")
    if f:
        f = pd.concat(f)
        f.index = pd.to_datetime(f.pop("t").astype("int64"), unit="ms")
        f.sort_index().to_parquet(OUT / f"{sym}_funding.parquet")
    print(sym, k.index[0].date(), k.index[-1].date(), len(k), "funding rows", len(f) if len(f) else 0, flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:] or COINS:
        fetch(s)
