"""X: BTC on-chain exchange net flows (Coin Metrics community). python -P -E code/xflow.py"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

j = json.load(open("data/cm/btc_flows.json"))["data"]
cm = pd.DataFrame(j); cm["t"] = pd.to_datetime(cm.time.str[:10])
cm = cm.set_index("t")[["FlowInExNtv", "FlowOutExNtv"]].astype(float)
N = cm.FlowInExNtv - cm.FlowOutExNtv
z = ((N - N.rolling(90, min_periods=60).mean().shift(1)) / N.rolling(90, min_periods=60).std().shift(1)).rename("z")

# daily BTC opens at 00:00 UTC: spot daily (BTCUSDT.csv, 'date' = UTC day, open = 00:00 open) before perp start, perp after
sp = pd.read_csv(os.path.join(HOME, "work/nq-es-edge-search/data/crypto/BTCUSDT.csv"), parse_dates=["date"]).set_index("date").open
pp = pd.read_csv("data/binance/BTCUSDT_1d.csv", index_col=0, parse_dates=True).o
O = pd.concat([sp[sp.index < pp.index[0]], pp]).sort_index(); O = O[~O.index.duplicated()]
df = pd.DataFrame({"z": z, "N": N})
df["e0"] = df.index + pd.Timedelta(days=2)
df["r24"] = [O.get(t + pd.Timedelta(days=1), np.nan) / O.get(t, np.nan) - 1 for t in df.e0]
df["r72"] = [O.get(t + pd.Timedelta(days=3), np.nan) / O.get(t, np.nan) - 1 for t in df.e0]
df = df.dropna(subset=["z", "r24"])
df["sig"] = np.where(df.z >= 2, -1, np.where(df.z <= -2, 1, 0))

periods = {"design": ("2017-09-01", "2021-12-31"), "validation": ("2022-01-01", "2026-11-30")}
res = {}
for hz in ("r24", "r72"):
    for p, (a, b) in periods.items():
        d = df.loc[a:b].dropna(subset=[hz]); s = d[d.sig != 0]; x = s.sig * s[hz]
        out = summ(x, 2, f"X {'1' if hz=='r24' else '2'} {hz} {p}")
        out["n_long"] = int((s.sig == 1).sum()); out["n_short"] = int((s.sig == -1).sum())
        out["long_gross_bp"] = round(1e4 * x[s.sig == 1].mean(), 1); out["short_gross_bp"] = round(1e4 * x[s.sig == -1].mean(), 1)
        ctrl = rand_ctrl(d[hz], out["n_long"], out["n_short"]); out["ctrl_pct"] = round((ctrl < x.mean()).mean(), 3)
        bb, tt = ols_hc1(d[hz], d[["z"]]); out["slope_z_bp"] = round(1e4 * bb.z, 1); out["t_slope"] = round(tt.z, 2)
        out["mde_bp_t2"] = round(2 * out["se_bp"], 0); out["days"] = len(d)
        res[out["name"]] = out; print(out)
s = df[df.sig != 0].copy(); s["t1"] = s.e0 + pd.Timedelta(days=1); s["r"] = s.sig * s.r24 - 2 * COST
res["corr_live"] = corr_live(s, "X1"); print(res["corr_live"])
res["coverage"] = dict(first=str(cm.index[0].date()), last=str(cm.index[-1].date()))
json.dump(res, open("out/xflow.json", "w"), indent=1, default=str)
