"""L: liquidation cascades via OI-drop proxy (Binance BTCUSDT metrics). python -P -E code/liq.py"""
import sys, os, json, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from common import *

if not os.path.exists("out/oi_1h.csv"):
    parts = []
    for f in sorted(glob.glob("data/oi/*.csv")):
        try: parts.append(pd.read_csv(f, usecols=["create_time", "sum_open_interest"]))
        except Exception: pass
    oi = pd.concat(parts); oi["t"] = pd.to_datetime(oi.create_time); oi = oi[oi.sum_open_interest > 0]
    oi = oi.sort_values("t").drop_duplicates("t")
    h = oi.set_index("t").sum_open_interest.resample("h").last()
    h.to_csv("out/oi_1h.csv")
OI = pd.read_csv("out/oi_1h.csv", index_col=0, parse_dates=True).iloc[:, 0]
B = btc1h()
d = pd.DataFrame({"oi": OI}).join(B[["o", "c"]], how="inner")
d["doi"] = np.log(d.oi).diff(); d["r"] = np.log(d.c / d.o)
# drop hours where OI snapshot is missing (ffill gaps would fake zero change)
d.loc[OI.reindex(d.index).isna(), "doi"] = np.nan
for c in ("doi", "r"):
    m = d[c].rolling(720, min_periods=500).mean().shift(1); s = d[c].rolling(720, min_periods=500).std().shift(1)
    d["z_" + c] = (d[c] - m) / s
d["o_next"] = B.o.reindex(d.index + pd.Timedelta(hours=1)).values
for hz in (24, 4):
    d[f"f{hz}"] = B.o.reindex(d.index + pd.Timedelta(hours=1 + hz)).values / d.o_next - 1   # long return from next open
cand = d[(d.z_doi <= -3) & (d.z_r.abs() >= 3)]
ev, last = [], None
for t, row in cand.iterrows():
    if last is None or t >= last + pd.Timedelta(hours=24): ev.append(t); last = t
E = d.loc[ev].copy(); E["dir"] = np.where(E.r < 0, 1, -1)   # reversion: long after down cascade
print("candidate hours", len(cand), "events", len(E))

periods = {"design": ("2020-09-01", "2023-12-31"), "validation": ("2024-01-01", "2026-11-30")}
res = {}
for hz in (24, 4):
    for p, (a, b) in periods.items():
        e = E.loc[a:b].dropna(subset=[f"f{hz}"]); x = e.dir * e[f"f{hz}"]
        out = summ(x, 2, f"L{'1' if hz==24 else '2'} {hz}h {p}")
        out["n_long"] = int((e.dir == 1).sum()); out["n_short"] = int((e.dir == -1).sum())
        out["after_down_gross_bp"] = round(1e4 * x[e.dir == 1].mean(), 1); out["after_up_gross_bp"] = round(1e4 * x[e.dir == -1].mean(), 1)
        ctrl = rand_ctrl(d.loc[a:b, f"f{hz}"], out["n_long"], out["n_short"]); out["ctrl_pct"] = round((ctrl < x.mean()).mean(), 3)
        out["mde_bp_t2"] = round(2 * out["se_bp"], 0)
        res[out["name"]] = out; print(out)
E["t1"] = E.index + pd.Timedelta(hours=25); E["r"] = E.dir * E.f24 - 2 * COST
res["corr_live"] = corr_live(E.dropna(subset=["r"]), "L1"); print(res["corr_live"])
E[["oi", "doi", "r", "z_doi", "z_r", "dir", "f24", "f4"]].to_csv("out/liq_events.csv")

# proxy sanity check vs COIN-M BTCUSD_PERP liquidation snapshots (2023-06..2024-10), descriptive only
fs = sorted(glob.glob("data/liqcm/*.csv"))
if fs:
    L = pd.concat([pd.read_csv(f) for f in fs])
    tcol = [c for c in L.columns if "time" in c][0]
    L["t"] = pd.to_datetime(L[tcol], unit="ms")
    qcol = [c for c in L.columns if "quantity" in c.lower()][0]   # contracts (100 USD each)
    L["usd"] = L[qcol].astype(float) * 100
    Lh = L.set_index("t").usd.resample("h").sum()
    span = (Lh.index[0], Lh.index[-1]); e_in = E.loc[span[0]:span[1]].index
    pct = Lh.rank(pct=True)
    res["proxy_check"] = dict(cm_liq_hours=len(Lh), span=[str(span[0]), str(span[1])], events_in_span=len(e_in),
                              median_liq_pct_rank_at_events=round(float(pct.reindex(e_in).median()), 3),
                              share_events_top5pct_liq_hour=round(float((pct.reindex(e_in) >= 0.95).mean()), 3),
                              liq_columns=list(L.columns))
    print(res["proxy_check"])
json.dump(res, open("out/liq.json", "w"), indent=1, default=str)
