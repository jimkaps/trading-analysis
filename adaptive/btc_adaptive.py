"""Adaptive-parameter study 1: BTC 1h Bollinger breakout (a real edge that has decayed 2017 -> 2026).

Grid: BB length {15,20,30} x std {2.5,3.0,3.5} x stop {1.0,1.5,2.0} ATR x time stop {25,50,100} bars = 81 sets.
Fee 0.10% round trip (taker, per backtest standards). Hourly bars, spot (no funding). Approximation of the
repo's 1-minute rule: see report.
Usage: python btc_adaptive.py
"""
import numpy as np
import pandas as pd
import adaptive_lib as A

pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
df = pd.read_parquet("data/btc_1h.parquet")
FEE = 0.10
T, P = A.bb_family(df, [15, 20, 30], [2.5, 3.0, 3.5], [1.0, 1.5, 2.0], [25, 50, 100], FEE)
K = len(P)
print(f"{K} parameter sets, {len(T):,} trades, data {df.index[0]} -> {df.index[-1]}")

# ---- regime tags known at the signal bar close (ei-1)
c = df.c.to_numpy()
ret = np.diff(np.log(c), prepend=np.nan)
rv = pd.Series(ret).rolling(720).std()
vol_hi = (rv > rv.rolling(8760, min_periods=4000).median()).to_numpy()
path = pd.Series(np.abs(np.diff(c, prepend=np.nan))).rolling(720).sum()
er = (pd.Series(c).diff(720).abs() / path)
trend_hi = (er > er.rolling(8760, min_periods=4000).median()).to_numpy()
sig = T.ei.to_numpy() - 1
T["vol"] = np.where(vol_hi[sig], "hi", "lo"); T["trend"] = np.where(trend_hi[sig], "hi", "lo")
T.loc[np.isnan(rv.to_numpy()[sig]) | np.isnan(er.to_numpy()[sig]), ["vol", "trend"]] = "na"

START = pd.Timestamp("2019-10-01"); END = pd.Timestamp("2026-11-01")   # test period; 2017-08..2019-09 is warm-up
dates = A.decision_dates(START, END, 3)
print("decisions every 3 months, test", START.date(), "->", END.date(), f"({len(dates)-1} periods)\n")

# ---- 1. is the rule itself decaying? canonical set by year
canon = P.index((20, 3.0, 1.5, 50))
t = T[T.combo == canon]
y = t.groupby(t.entry.dt.year).net.agg(["size", "mean", "sum"]).round(2)
print("Canonical set (20, 3.0, 1.5, 50) by year at 0.10% fee:\n", y.T.to_string(), "\n")
allm = T.groupby([T.entry.dt.year, "combo"]).net.mean().unstack()
print("Share of the 81 sets profitable, by year:", (allm > 0).mean(axis=1).round(2).to_dict(), "\n")

res = []
def add(label, tr): res.append(A.score(tr, START, END, label))

# ---- 2. baselines
add("static canonical (20,3,1.5,50)", T[T.combo == canon])
first = T[(T.exit < START)]
g = first.groupby("combo").net.mean(); best0 = g.idxmax()
print("Best set on 2017-19 warm-up:", P[best0], f"({g.max():.2f}%/trade)")
add("static: best on 2017-19, never changed", T[T.combo == best0])
add("ensemble: all 81 sets, 1/81 each", A.ensemble(T, K, START, END))
rng = np.random.default_rng(1)

# ---- 3. adaptive: walk-forward re-optimisation
variants = 0
for W in [12, 24, 36, None]:
    for metric in ["mean", "t"]:
        wf, ch = A.walk_forward(T, dates, W, metric); variants += 1
        add(f"WF re-optimise, window {W or "expanding"}{"m" if W else ""}, by {metric}", wf)

# ---- 4. adaptive: regime-conditioned parameter switching
for reg in ["vol", "trend"]:
    for W in [24, None]:
        r = A.regime_walk_forward(T[T[reg] != "na"], dates, W, reg); variants += 1
        add(f"regime-switch params by {reg}, window {W or "expanding"}{"m" if W else ""}", r)

# ---- 5. gate: trade only while the set's own recent trades are profitable (equity-curve filter)
Tn = T.reset_index(drop=True)
for N in [10, 20, 40]:
    k = A.gate_perf(Tn, N); variants += 1
    add(f"ensemble + equity-curve gate (last {N} trades >0)", A.ensemble(Tn[k], K, START, END))
add("canonical + equity-curve gate (last 20)", Tn[(Tn.combo == canon) & A.gate_perf(Tn, 20)])

# ---- 6. gate: market regime on/off (both directions reported)
for reg in ["vol", "trend"]:
    for side in ["hi", "lo"]:
        variants += 1
        add(f"ensemble, trade only when {reg}={side}", A.ensemble(T[T[reg] == side], K, START, END))

R = pd.DataFrame(res).set_index("label")
print(R.round(3).to_string())

# ---- 7. luck band for the selection methods
print("\nLuck band: random set each quarter, 2,000 draws (same schedule)")
rb = A.random_select(T, dates, K, rng)
q = rb[["per_trade", "pct_per_yr", "sharpe", "maxdd"]].quantile([.05, .5, .95]).round(3)
print(q.to_string())
for lab in R.index:
    if lab.startswith("WF") or lab.startswith("regime"):
        s = R.loc[lab, "sharpe"]
        print(f"  {lab:60s} sharpe {s:5.2f}  beats {np.mean(rb.sharpe < s):.0%} of random-selection draws")

# ---- 8. hindsight ceiling and by-year view of the main contenders
tt = T[(T.entry >= START) & (T.entry < END)]
hs = tt.groupby("combo").net.mean()
print(f"\nHindsight best single set in test period: {P[hs.idxmax()]} {hs.max():.3f}%/trade "
      f"(not achievable; ceiling). Median set {hs.median():.3f}%/trade; {int((hs>0).sum())}/{K} sets profitable")
def yr(trs): return trs.groupby(trs.exit.dt.year).net.sum().round(1)
wf24, _ = A.walk_forward(T, dates, 24, "mean")
yy = pd.DataFrame({"static canonical": yr(T[(T.combo == canon) & (T.entry >= START)]),
                   "WF 24m mean": yr(wf24),
                   "ensemble": yr(A.ensemble(T, K, START, END)) })
print("\nSum of net %/year (unit notional per trade):\n", yy.round(1).T.to_string())
print(f"\nVariants of adaptive methods tried: {variants}")
R.to_csv("btc_adaptive_results.csv")


# ================= extra checks =================
print("\n===== Extra 1: are the 'low vol' / 'low trend' gates luck? =====")
ens = T.copy(); ens["w"] = 1.0 / K
def sc(x, a, b, lab=""): 
    x = x.copy(); x["net"] = x.net * x.w
    return A.score(x, a, b, lab)
rng2 = np.random.default_rng(5)
for reg in ["vol", "trend"]:
    base = ens[ens[reg] != "na"]
    sel = base[base[reg] == "lo"]
    frac = len(sel) / len(base)
    # random gate with same on-fraction, switching in ~month blocks like a regime would
    blocks = base.entry.dt.to_period("M").astype(str)
    months = blocks.unique()
    sh = []
    for _ in range(1000):
        on = set(rng2.choice(months, int(round(frac * len(months))), replace=False))
        sh.append(sc(base[blocks.isin(on)], START, END)["sharpe"])
    sh = np.array(sh)
    print(f"{reg}=lo : on {frac:.0%} of trades; sharpe {sc(sel, START, END)['sharpe']:.2f} vs random-month gate median {np.median(sh):.2f}, "
          f"95th pct {np.percentile(sh,95):.2f}; beats {np.mean(sh < sc(sel, START, END)['sharpe']):.0%} of random gates")
print("\nBy period (sharpe): 2018-19 warm-up | 2019-22 | 2023-26")
for lab, f in [("ensemble all", lambda x: x), ("vol=lo", lambda x: x[x.vol == "lo"]), ("trend=lo", lambda x: x[x.trend == "lo"]),
               ("vol=hi", lambda x: x[x.vol == "hi"]), ("trend=hi", lambda x: x[x.trend == "hi"])]:
    z = f(ens[(ens.vol != "na")])
    out = [sc(z, pd.Timestamp(a), pd.Timestamp(b)) for a, b in [("2018-06-01", "2019-10-01"), ("2019-10-01", "2023-01-01"), ("2023-01-01", "2026-11-01")]]
    print(f"  {lab:14s}", "  ".join(f"{o.get('sharpe', float('nan')):5.2f} (ret {o.get('pct_per_yr', float('nan')):5.1f}%/yr)" for o in out))

print("\n===== Extra 2: volatility-scaled position size (the classic adaptive method) =====")
rvn = rv.to_numpy()[sig]
med = pd.Series(rv.to_numpy()).expanding(min_periods=2000).median().to_numpy()[sig]
mult = np.clip(med / rvn, 0.25, 2.0)
ok = ~np.isnan(mult)
for lab, w in [("ensemble, fixed size", 1.0 / K), ("ensemble, vol-scaled (target = expanding median vol, cap 0.25-2x)", mult / K)]:
    x = T[ok].copy(); x["w"] = (w[ok] if not np.isscalar(w) else w); 
    print(f"  {lab:70s}", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sc(x, START, END).items() if k in ("pct_per_yr", "maxdd", "sharpe")})
x = T[ok & (T.combo == canon).to_numpy()].copy()
for lab, w in [("canonical, fixed size", 1.0), ("canonical, vol-scaled", mult[ok & (T.combo == canon).to_numpy()])]:
    x["w"] = w
    print(f"  {lab:70s}", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in sc(x, START, END).items() if k in ("pct_per_yr", "maxdd", "sharpe")})

print("\n===== Extra 3: vol-scaling and low-vol gate, by period (sharpe) =====")
x = T[ok].copy(); x["w_fixed"] = 1.0 / K; x["w_vs"] = mult[ok] / K
def shp(z, w, a, b):
    z = z.copy(); z["w"] = z[w]; return sc(z, pd.Timestamp(a), pd.Timestamp(b))["sharpe"]
per = [("2018-06-01", "2019-10-01"), ("2019-10-01", "2023-01-01"), ("2023-01-01", "2026-11-01")]
print("                          2018-19  2019-22  2023-26")
print("ensemble fixed        ", "  ".join(f"{shp(x,'w_fixed',a,b):7.2f}" for a, b in per))
print("ensemble vol-scaled   ", "  ".join(f"{shp(x,'w_vs',a,b):7.2f}" for a, b in per))
xl = x[x.vol == "lo"]
print("vol=lo gate, fixed    ", "  ".join(f"{shp(xl,'w_fixed',a,b):7.2f}" for a, b in per))
print("vol=lo gate + vol-scaled", "  ".join(f"{shp(xl,'w_vs',a,b):7.2f}" for a, b in per))

print("\n===== family-level on/off gate =====")
for M in [3, 6, 12]:
    g = A.family_gate(T, M, START, END)
    for lab, x in [("ensemble", A.ensemble(T[g], K, START, END)), ("canonical", T[g & (T.combo == canon).to_numpy()])]:
        s = A.score(x, START, END); print(f"  gate {M:2d}m trailing, {lab:9s}: sharpe {s['sharpe']:.2f}  %/yr {s['pct_per_yr']:.1f}  maxdd {s['maxdd']:.1f}  on-share {g[(T.entry>=START).to_numpy()].mean():.0%}")
