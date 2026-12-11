"""Download HistData.com free 1-minute ASCII bars (index CFDs / gold), 2017 -> now.
HistData time stamps are EST without daylight saving (fixed UTC-5); converted to UTC here.
Usage: python fetch_histdata.py NSXUSD out.parquet [first_year]"""
import io, re, sys, zipfile, requests, pandas as pd
from datetime import date

pair, out = sys.argv[1], sys.argv[2]
y0 = int(sys.argv[3]) if len(sys.argv) > 3 else 2017
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
BASE = "https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{p}/{y}"

def get(y, m=None):
    url = BASE.format(p=pair.lower(), y=y) + (f"/{m}" if m else "")
    page = S.get(url, timeout=60).text
    tk = re.search(r'id="tk" value="([0-9a-f]+)"', page)
    if not tk: return None
    data = {"tk": tk.group(1), "date": str(y), "datemonth": f"{y}{m:02d}" if m else str(y), "platform": "ASCII",
            "timeframe": "M1", "fxpair": pair.upper()}
    r = S.post("https://www.histdata.com/get.php", data=data, headers={"Referer": url}, timeout=300)
    if r.status_code != 200 or r.content[:2] != b"PK": return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = [n for n in z.namelist() if n.endswith(".csv")][0]
    d = pd.read_csv(z.open(name), sep=";", header=None, names=["t", "open", "high", "low", "close", "volume"])
    d.index = (pd.to_datetime(d.t, format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)).dt.tz_localize("UTC")
    return d.drop(columns="t")

parts = []
today = date.today()
for y in range(y0, today.year + 1):
    d = get(y) if y < today.year else None
    if d is None:
        for m in range(1, 13):
            if (y, m) > (today.year, today.month): break
            dm = get(y, m)
            if dm is not None: parts.append(dm); print(pair, y, m, len(dm), flush=True)
    else:
        parts.append(d); print(pair, y, len(d), flush=True)
df = pd.concat(parts).sort_index(); df = df[~df.index.duplicated()]
df.to_parquet(out); print("saved", out, len(df), df.index[0], df.index[-1])
