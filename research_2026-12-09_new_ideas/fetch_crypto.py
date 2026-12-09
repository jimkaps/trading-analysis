"""Download Binance public klines for the new-ideas tests (9 Dec 2026).

  python fetch_crypto.py universe OUT_DIR   every spot *USDT pair ever listed (delisted included), 1d bars
  python fetch_crypto.py pairs OUT_DIR      ETHBTC, BNBBTC, XRPBTC, LTCBTC, ADABTC, ... spot 4h bars
  python fetch_crypto.py btc1h OUT_DIR      BTCUSDT spot 1h bars Aug 2017 - now

Source: data.binance.vision monthly zips (the bucket listing gives the delisted coins too, so the
momentum test has no survivor bias). Leveraged tokens (UP/DOWN/BULL/BEAR) and stablecoins are skipped.
"""
import io, os, re, sys, zipfile, concurrent.futures as cf
import urllib.request, xml.etree.ElementTree as ET
import pandas as pd

BUCKET = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision/"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
STABLE = {"USDC", "BUSD", "TUSD", "PAX", "USDP", "DAI", "FDUSD", "USDS", "USDSB", "EUR", "GBP", "AUD",
          "SUSD", "UST", "USTC", "AEUR", "EURI", "PAXG", "XUSD", "RLUSD", "USD1", "BFUSD", "TRY", "BRL"}
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades",
        "tb_base", "tb_quote", "ignore"]


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:
            if getattr(e, "code", None) == 404:
                return None
            if i == tries - 1:
                raise
    return None


def listing(prefix):
    out, marker = [], ""
    while True:
        x = ET.fromstring(get(f"{BUCKET}?prefix={prefix}&delimiter=/&marker={marker}"))
        cps = [c.find(NS + "Prefix").text for c in x.findall(NS + "CommonPrefixes")]
        keys = [c.find(NS + "Key").text for c in x.findall(NS + "Contents")]
        out += cps or keys
        if x.find(NS + "IsTruncated").text != "true":
            return out
        marker = x.find(NS + "NextMarker").text if x.find(NS + "NextMarker") is not None else out[-1]


def read_zip(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    df = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(df.iloc[0, 0]).isdigit():
        df = df.iloc[1:]
    df = df.iloc[:, :12]
    df.columns = COLS
    t = df.open_time.astype("int64")
    t = t.where(t < 1e14, t // 1000)          # 2025+ files are in microseconds
    df.index = pd.to_datetime(t, unit="ms", utc=True)
    return df[["open", "high", "low", "close", "volume", "quote_volume"]].astype(float)


def symbol(sym, interval, out):
    path = os.path.join(out, f"{sym}_{interval}.csv")
    if os.path.exists(path):
        return sym, "cached"
    keys = [k for k in listing(f"data/spot/monthly/klines/{sym}/{interval}/") if k.endswith(".zip")]
    parts = [read_zip(r) for r in (get(FILES + k) for k in keys) if r]
    if not parts:
        return sym, "empty"
    df = pd.concat(parts).sort_index()
    df = df[~df.index.duplicated()]
    df.to_csv(path)
    return sym, len(df)


def run(syms, interval, out, workers=24):
    os.makedirs(out, exist_ok=True)
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, f in enumerate(cf.as_completed([ex.submit(symbol, s, interval, out) for s in syms])):
            try:
                s, n = f.result()
            except Exception as e:
                s, n = "?", f"ERR {e}"
            if i % 50 == 0 or str(n).startswith("ERR"):
                print(i, s, n, flush=True)


if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    if mode == "universe":
        syms = [p.rstrip("/").split("/")[-1] for p in listing("data/spot/monthly/klines/")]
        syms = [s for s in syms if s.endswith("USDT") and s[:-4] not in STABLE
                and not re.search(r"(UP|DOWN|BULL|BEAR)USDT$", s)]
        print(len(syms), "USDT pairs")
        run(syms, "1d", out)
    elif mode == "pairs":
        run(["ETHBTC", "BNBBTC", "XRPBTC", "LTCBTC", "ADABTC", "LINKBTC", "XLMBTC", "TRXBTC", "EOSBTC",
             "BCHBTC", "ETCBTC", "DOGEBTC", "SOLBTC", "DOTBTC", "AVAXBTC"], "4h", out, 8)
    elif mode == "btc1h":
        run(["BTCUSDT"], "1h", out, 1)
