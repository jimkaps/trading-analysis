"""U: token unlocks (DefiLlama emissions dataset + Binance perps). python -P -E code/unlocks.py"""
import sys, os, json, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd, requests
from common import *

P2P = json.load(open("data/binance/_proto2perp.json")); SYMS = json.load(open("data/llama/_symbols.json"))
px = {}
for s in set(P2P.values()):
    f = f"data/binance/{s}_1d.csv"
    if os.path.exists(f):
        x = pd.read_csv(f, index_col=0, parse_dates=True).c; px[s] = x[~x.index.duplicated()].sort_index()
BTC = pd.read_csv("data/binance/BTCUSDT_1d.csv", index_col=0, parse_dates=True).c
BTC = BTC[~BTC.index.duplicated()]

# --- mapping sanity: current DefiLlama price vs last Binance close (only for still-trading perps)
bad = set()
try:
    toks = {n: SYMS[n]["token"] for n in P2P}
    ids = list(set(toks.values())); cur = {}
    for i in range(0, len(ids), 60):
        r = requests.get("https://coins.llama.fi/prices/current/" + ",".join(ids[i:i + 60]), timeout=60)
        cur.update({k: v.get("price") for k, v in r.json().get("coins", {}).items()})
    for n, s in P2P.items():
        if s not in px or px[s].index[-1] < pd.Timestamp("2026-11-25"): continue
        lp = cur.get(toks[n]); bp = px[s].iloc[-1] / (1000 if s.startswith("1000") else 1)
        if lp and not (0.7 < lp / bp < 1.43): bad.add(n)
except Exception as e: print("price check failed", e)
print("mapping mismatches dropped:", sorted(bad))

rows = []
for n, sym in (P2P.items() if not os.path.exists('out/unlock_raw.pkl') else []):
    if n in bad or sym not in px: continue
    try: j = json.load(open(f"data/llama/{n}.json", encoding="utf8"))
    except Exception: continue
    evs = (j.get("metadata") or {}).get("events") or []
    dd = (j.get("documentedData") or {}).get("data") or []
    if not dd: continue
    cols = {}
    for k, lab in enumerate(dd):
        s = pd.Series({pd.to_datetime(p["timestamp"], unit="s").normalize(): p.get("unlocked", 0) or 0 for p in lab["data"]})
        cols[k] = s[~s.index.duplicated()]
    if not cols: continue
    sup = pd.DataFrame(cols).sort_index().ffill().fillna(0).sum(axis=1)
    cl = {}
    for e in evs:
        if e.get("unlockType") != "cliff" or e.get("category") not in ("insiders", "privateSale"): continue
        T = pd.to_datetime(e["timestamp"], unit="s").normalize()
        cl[T] = cl.get(T, 0) + float((e.get("noOfTokens") or [0])[0] or 0)
    for T, q in cl.items():
        prev = sup.loc[:T - pd.Timedelta(days=1)]
        if prev.empty or prev.iloc[-1] <= 0: continue
        rows.append(dict(proto=n, sym=sym, T=T, tokens=q, pct=q / prev.iloc[-1]))
EV = pd.read_pickle("out/unlock_raw.pkl") if not rows else pd.DataFrame(rows).sort_values(["sym", "T"]).drop_duplicates(["sym", "T"])
EV.to_pickle("out/unlock_raw.pkl")
print("raw insider/privateSale cliffs mapped:", len(EV))
EV = EV[EV.pct >= 0.01]
keep, lastT = [], {}
for i, r in EV.iterrows():
    if r.sym in lastT and r["T"] < lastT[r.sym] + pd.Timedelta(days=10): continue
    keep.append(i); lastT[r.sym] = r["T"]
EV = EV.loc[keep]


def win(sym, a, b):   # close-to-close market-adjusted return a -> b
    p = px[sym]
    if a not in p.index or b not in p.index or a not in BTC.index or b not in BTC.index: return np.nan
    return (p[b] / p[a] - 1) - (BTC[b] / BTC[a] - 1)


rng = np.random.default_rng(7)
out_rows = []
for _, r in EV.iterrows():
    p = px[r.sym]; T = r["T"]
    if (p.index < T - pd.Timedelta(days=8)).sum() < 30: continue
    pre = win(r.sym, T - pd.Timedelta(days=8), T - pd.Timedelta(days=1))
    post = win(r.sym, T - pd.Timedelta(days=1), T + pd.Timedelta(days=6))
    if np.isnan(pre) and np.isnan(post): continue
    evd = pd.to_datetime(EV[EV.sym == r.sym]["T"]).values.astype("datetime64[D]").astype(np.int64)
    days = p.loc[str(T.year)].index
    di = days.values.astype("datetime64[D]").astype(np.int64)
    far = (np.abs(di[:, None] + 3.5 - evd[None, :]) > 3.5 + 14).all(axis=1)   # 7-day window clear of +-14 d of every event
    pset = set(p.index)
    ok = [d for d, f in zip(days, far) if f and d + pd.Timedelta(days=7) in pset]
    ctrl = [win(r.sym, d, d + pd.Timedelta(days=7)) for d in (rng.choice(ok, 20, replace=False) if len(ok) >= 20 else ok)]
    ctrl = np.nanmean(ctrl) if len(ctrl) else np.nan
    out_rows.append(dict(sym=r.sym, T=T, pct=r.pct, pre=pre, post=post, ctrl=ctrl))
R = pd.DataFrame(out_rows); R.to_csv("out/unlock_events.csv", index=False)
print("tradable events", len(R), "pct median", round(R.pct.median(), 4))

periods = {"design": ("2020-01-01", "2023-12-31"), "validation": ("2024-01-01", "2026-11-30")}
res = {}
for w, lab in (("pre", "U1 pre [T-8,T-1]"), ("post", "U2 post [T-1,T+6]")):
    for pn, (a, b) in periods.items():
        d = R[(R["T"] >= a) & (R["T"] <= b)].dropna(subset=[w])
        o = summ(-d[w], 4, f"{lab} {pn}")
        ab = (d[w] - d.ctrl).dropna()
        o["ctrl_mean_ar_bp"] = round(1e4 * d.ctrl.mean(), 1)
        o["abnormal_short_bp"] = round(-1e4 * ab.mean(), 1)
        o["t_abnormal_short"] = round(-ab.mean() / (ab.std(ddof=1) / np.sqrt(len(ab))), 2) if len(ab) > 2 else np.nan
        o["tokens"] = d.sym.nunique(); o["mde_bp_t2"] = round(2 * o.get("se_bp", np.nan), 0)
        o["median_gross_bp"] = round(-1e4 * d[w].median(), 1)
        res[o["name"]] = o; print(o)
# big unlocks only (>=5%), descriptive
for pn, (a, b) in periods.items():
    d = R[(R["T"] >= a) & (R["T"] <= b) & (R.pct >= 0.05)].dropna(subset=["pre"])
    res[f"U1 pct>=5% {pn} (descriptive)"] = summ(-d.pre, 4, f"U1 >=5% {pn}")
tr = R.dropna(subset=["pre"]).assign(t1=lambda x: x["T"] - pd.Timedelta(days=1), r=lambda x: -x.pre - 4 * COST)
res["corr_live"] = corr_live(tr, "U1"); print(res["corr_live"])
res["by_year_events"] = R.groupby(R["T"].dt.year).size().to_dict()
json.dump(res, open("out/unlocks.json", "w"), indent=1, default=str)
