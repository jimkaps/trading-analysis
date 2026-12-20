"""Fetch all free data for G6. Usage: python -P -E fetch.py <base_dir> [step...]"""
import sys, os, json, time, io, zipfile, re
import requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor

BASE = sys.argv[1]; STEPS = sys.argv[2:] or ["btc", "oi", "llama", "alts", "liqcm"]
D = lambda *p: os.path.join(BASE, "data", *p)
S = requests.Session(); S.headers["User-Agent"] = "research-script/1.0"
FAPI = "https://fapi.binance.com/fapi/v1/klines"


def klines(sym, interval, start_ms, end_ms=None):
    out = []; t = start_ms
    while True:
        p = dict(symbol=sym, interval=interval, startTime=t, limit=1500)
        r = S.get(FAPI, params=p, timeout=30)
        if r.status_code != 200: return None if not out else out
        k = r.json()
        if not k: break
        out += k; t = k[-1][0] + 1
        if len(k) < 1500: break
        time.sleep(0.15)
    return out


def kl_df(k):
    df = pd.DataFrame(k).iloc[:, :6]; df.columns = ["t", "o", "h", "l", "c", "v"]
    df["t"] = pd.to_datetime(df.t, unit="ms"); return df.set_index("t").astype(float)


if "btc" in STEPS:
    k = klines("BTCUSDT", "1h", int(pd.Timestamp("2019-09-01").value // 1e6))
    kl_df(k).to_csv(D("binance", "BTCUSDT_1h.csv")); print("btc 1h", len(k))
    k = klines("BTCUSDT", "1d", int(pd.Timestamp("2019-09-01").value // 1e6))
    kl_df(k).to_csv(D("binance", "BTCUSDT_1d.csv"))

if "oi" in STEPS:
    days = pd.date_range("2020-09-01", "2026-12-06")
    def get(d):
        f = D("oi", f"{d:%Y-%m-%d}.csv")
        if os.path.exists(f): return True
        u = f"https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{d:%Y-%m-%d}.zip"
        for _ in range(3):
            try:
                r = S.get(u, timeout=30)
                if r.status_code == 404: return False
                z = zipfile.ZipFile(io.BytesIO(r.content)); open(f, "wb").write(z.read(z.namelist()[0])); return True
            except Exception: time.sleep(1)
        return None
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(get, days))
    print("oi days", len(days), "missing", sum(1 for x in res if x is not True))

if "liqcm" in STEPS:
    lst = S.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/cm/daily/liquidationSnapshot/BTCUSD_PERP/").text
    keys = re.findall(r"<Key>([^<]*\.zip)</Key>", lst)
    def getl(k):
        f = D("liqcm", os.path.basename(k)[-14:].replace(".zip", ".csv"))
        if os.path.exists(f): return
        r = S.get("https://data.binance.vision/" + k, timeout=30)
        z = zipfile.ZipFile(io.BytesIO(r.content)); open(f, "wb").write(z.read(z.namelist()[0]))
    with ThreadPoolExecutor(8) as ex: list(ex.map(getl, keys))
    print("liq cm files", len(keys))

if "llama" in STEPS:
    names = S.get("https://defillama-datasets.llama.fi/emissionsProtocolsList", timeout=30).json()
    print("protocols", len(names))
    def getp(n):
        f = D("llama", f"{n}.json")
        if os.path.exists(f): return
        r = S.get(f"https://defillama-datasets.llama.fi/emissions/{n}", timeout=60)
        if r.status_code == 200: open(f, "wb").write(r.content)
    with ThreadPoolExecutor(4) as ex: list(ex.map(getp, names))
    # symbols
    toks = {}
    for n in names:
        f = D("llama", f"{n}.json")
        if not os.path.exists(f): continue
        try: j = json.load(open(f, encoding="utf8"))
        except Exception: continue
        t = (j.get("metadata") or {}).get("token")
        if not t and j.get("gecko_id"): t = "coingecko:" + j["gecko_id"]
        if t: toks[n] = t
    sym = {}
    ids = list(set(toks.values()))
    for i in range(0, len(ids), 60):
        r = S.get("https://coins.llama.fi/prices/current/" + ",".join(ids[i:i + 60]), timeout=60)
        if r.status_code == 200:
            for k, v in r.json().get("coins", {}).items(): sym[k] = v.get("symbol")
        time.sleep(0.3)
    json.dump({n: dict(token=t, symbol=sym.get(t)) for n, t in toks.items()}, open(D("llama", "_symbols.json"), "w"), indent=0)
    print("symbols", sum(1 for t in toks.values() if sym.get(t)))

if "alts" in STEPS:
    m = json.load(open(D("llama", "_symbols.json")))
    # all USD-M symbols ever (archive listing, paginated)
    allsym, marker = set(), ""
    while True:
        x = S.get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", params=dict(delimiter="/", prefix="data/futures/um/monthly/klines/", marker=marker), timeout=30).text
        ps = re.findall(r"<Prefix>data/futures/um/monthly/klines/([^<]+)/</Prefix>", x)
        allsym |= set(ps)
        if "<IsTruncated>true" not in x or not ps: break
        marker = "data/futures/um/monthly/klines/" + ps[-1] + "/"
    print("um symbols ever", len(allsym))
    want = {}
    for n, v in m.items():
        s = (v.get("symbol") or "").upper()
        for cand in (s + "USDT", "1000" + s + "USDT"):
            if cand in allsym: want[n] = cand; break
    json.dump(want, open(D("binance", "_proto2perp.json"), "w"), indent=0)
    print("matched", len(want))
    def geta(sym):
        f = D("binance", f"{sym}_1d.csv")
        if os.path.exists(f): return
        k = klines(sym, "1d", int(pd.Timestamp("2019-09-01").value // 1e6))
        if k: kl_df(k).to_csv(f); return
        # archive fallback (delisted)
        rows = []
        for mth in pd.period_range("2019-09", "2026-11", freq="M"):
            u = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/1d/{sym}-1d-{mth}.zip"
            r = S.get(u, timeout=30)
            if r.status_code != 200: continue
            z = zipfile.ZipFile(io.BytesIO(r.content)); txt = z.read(z.namelist()[0]).decode()
            for line in txt.splitlines():
                if line[:1].isdigit(): rows.append(line.split(",")[:6])
        if rows:
            df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v"]).astype(float)
            df["t"] = pd.to_datetime(df.t.astype("int64"), unit="ms"); df.set_index("t").to_csv(f)
    with ThreadPoolExecutor(4) as ex: list(ex.map(geta, sorted(set(want.values()))))
    print("alt files", len([x for x in os.listdir(D("binance")) if x.endswith("_1d.csv")]))
