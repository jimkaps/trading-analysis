"""E: US spot BTC ETF flows (Farside). Run from the g6 folder: python -P -E code/etf.py"""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

h = open("data/farside/all.html", encoding="utf8").read()
rows = []
for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", h, flags=re.S):
    cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
    if not cells: continue
    try: d = pd.to_datetime(cells[0], format="%d %b %Y")
    except Exception: continue
    tot = cells[-1].replace(",", "")
    if tot in ("-", ""): v = np.nan
    else:
        neg = tot.startswith("("); v = float(tot.strip("()")) * (-1 if neg else 1)
    rows.append((d, v))
F = pd.Series(dict(rows)).sort_index().dropna()
F = F[~F.index.duplicated()]
print("flow days", len(F), F.index[0].date(), F.index[-1].date(), "abs mean $m", round(F.abs().mean(), 1))
F.to_csv("out/etf_flows.csv")

sd60 = F.rolling(60, min_periods=40).std().shift(1)
z = (F / sd60).dropna()
B = btc1h()
def ret_at(t0, hrs):
    try: return B.o.loc[t0 + pd.Timedelta(hours=hrs)] / B.o.loc[t0] - 1
    except KeyError: return np.nan
df = pd.DataFrame({"F": F, "z": z}).dropna()
df["t0"] = df.index + pd.Timedelta(days=1, hours=12)
df["r24"] = [ret_at(t, 24) for t in df.t0]
df["prev24"] = [B.o.loc[t] / B.o.loc[t - pd.Timedelta(hours=24)] - 1 if t in B.index else np.nan for t in df.t0]
df = df.dropna()
df["sig"] = np.where(df.z >= 1, 1, np.where(df.z <= -1, -1, 0))
df["tr"] = df.sig * df.r24

periods = {"design": ("2024-01-11", "2025-03-31"), "validation": ("2025-04-01", "2026-12-31")}
res = {}
for p, (a, b) in periods.items():
    d = df.loc[a:b]; s = d[d.sig != 0]
    out = summ(s.tr, 2, f"E1 {p}")
    out["n_long"] = int((s.sig == 1).sum()); out["n_short"] = int((s.sig == -1).sum())
    out["long_gross_bp"] = round(1e4 * s.tr[s.sig == 1].mean(), 1); out["short_gross_bp"] = round(1e4 * s.tr[s.sig == -1].mean(), 1)
    ctrl = rand_ctrl(d.r24, out["n_long"], out["n_short"])
    out["ctrl_pct"] = round((ctrl < s.tr.mean()).mean(), 3)
    b1, t1 = ols_hc1(d.r24, d[["z"]]); b2, t2 = ols_hc1(d.r24, d[["z", "prev24"]])
    out["slope_z_bp"] = round(1e4 * b1.z, 1); out["t_slope"] = round(t1.z, 2)
    out["slope_z_ctrl_prev_bp"] = round(1e4 * b2.z, 1); out["t_slope_ctrl"] = round(t2.z, 2)
    out["corr_z_prev24"] = round(np.corrcoef(d.z, d.prev24)[0, 1], 3)
    out["days"] = len(d)
    # power: minimum detectable mean (t=2) given this SE
    out["mde_bp_t2"] = round(2 * out["se_bp"], 0)
    res[p] = out; print(out)
tr = df[df.sig != 0].assign(t1=lambda x: x.t0 + pd.Timedelta(hours=24), r=lambda x: x.tr - 2 * COST)
res["corr_live"] = corr_live(tr.loc[:"2026-11-10"], "E1"); print(res["corr_live"])
# also: does the PRIOR 24h return predict flow (flows chase price)?
res["same_day_corr_F_vs_BTC_ret_D"] = round(np.corrcoef(df.z, df.prev24)[0, 1], 3)
json.dump(res, open("out/etf.json", "w"), indent=1, default=str)
