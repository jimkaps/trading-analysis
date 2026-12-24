"""Is the wick catcher fading? Both rules rebuilt on Binance perpetual 1-minute bars, 2020 - Nov 2026, one trade per coin at a time, no cap on open trades.
Original: ETH, SOL, buy 2% below the last close, sell at the close 60 min later. Deep: 17 coins, 4% below, sell at the price before the drop from the next minute on, else after 120 min. 7 bp costs.
Downloads each month, keeps only the trades and daily volatility. python3 wick_fade.py <out folder>"""
import io, sys, zipfile, urllib.request, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../research_2026-12-20_gaps_and_wick/deep/wick_search")); import engine   # the exact simulator of the 13 Dec study
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
ORIG = ["ETH", "SOL"]; DEEP = engine.NEW
def month(c, m):
    u = f"https://data.binance.vision/data/futures/um/monthly/klines/{c}USDT/1m/{c}USDT-1m-{m}.zip"
    for k in range(4):
        try: z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception: pass
    else: raise RuntimeError(u)
    a = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), low_memory=False)
    if isinstance(a.iloc[0, 0], str) and not a.iloc[0, 0].isdigit(): a = a.iloc[1:]
    return a.astype(float).values
def coin(c):
    with ThreadPoolExecutor(6) as ex: X = [x for x in ex.map(lambda m: month(c, str(m)), pd.period_range("2020-01", "2026-11", freq="M")) if x is not None]
    X = np.concatenate(X); X = X[np.argsort(X[:, 0], kind="stable")]; X = X[np.r_[True, np.diff(X[:, 0]) > 0]]; X = X[X[:, 5] > 0]; b = dict(t=(X[:, 0] // 1000).astype(np.int64), o=X[:, 1], h=X[:, 2], l=X[:, 3], c=X[:, 4])
    rule = engine.FROZEN if c in ORIG else (1, ("pct", 4), 120, 1.0); d = engine.trades({c: b}, [c], rule); d["rule"] = "original" if c in ORIG else "deep"
    v = pd.Series(np.diff(np.log(b["c"])), pd.to_datetime(b["t"][1:], unit="s")); return d, (v.resample("YS").std() * 1440 ** .5 * 100).rename(c)
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(coin, ORIG + DEEP))
    pd.concat([a for a, _ in R]).sort_values("t").round(2).to_csv(OUT + "/wick_trades.csv", index=False)
    pd.concat([v for _, v in R], axis=1).round(2).to_csv(OUT + "/wick_vol.csv"); print("done")
