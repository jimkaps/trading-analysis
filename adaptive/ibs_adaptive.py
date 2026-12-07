"""Adaptive-parameter study 2: IBS-style mean reversion on QQQ daily 1999-2026 (a STABLE edge).
Question: does adapting parameters help, or hurt, when the underlying edge does not decay?
Grid: IBS threshold {.1,.15,.2,.25,.3,.35} x RSI(2) limit {10,20,30,off} x Friday {allow,skip} x exit {next close, first close > prior high}
= 96 sets. Signal and fill at the close of day i (optimistic vs the real 15:50 decision; relative comparison only).
Fee 0.05% round trip."""
import numpy as np, pandas as pd
import adaptive_lib as A
pd.set_option("display.width", 220)
df = pd.read_parquet("data/QQQ.parquet")
T, P = A.ibs_family(df, [.1, .15, .2, .25, .3, .35], [10, 20, 30, 100], ["all", "nofri"], ["next", "prevhigh"], 0.05)
K = len(P); print(K, "sets", len(T), "trades")
c = df.Close; r = np.log(c).diff()
rv = r.rolling(21).std(); volhi = (rv > rv.rolling(252, min_periods=120).median()).to_numpy()
bull = (c > c.rolling(200).mean()).to_numpy(); valid = ~(np.isnan(rv.to_numpy()) | c.rolling(200).mean().isna().to_numpy())
ei = T.ei.to_numpy()
T["vol"] = np.where(volhi[ei], "hi", "lo"); T["bull"] = np.where(bull[ei], "up", "dn")
T = T[valid[ei]].reset_index(drop=True)
START, END = pd.Timestamp("2009-01-01"), pd.Timestamp("2026-12-06")
dates = A.decision_dates(START, END, 3)
canon = P.index((.2, 10, "nofri", "prevhigh")) if (.2, 10, "nofri", "prevhigh") in P else 0
res = []; add = lambda l, t: res.append(A.score(t, START, END, l))
add("static canonical (IBS<.2, RSI2<10, no Fri, >prev high)", T[T.combo == canon])
first = T[T.exit < START]; b0 = first.groupby("combo").net.mean().idxmax(); print("best 1999-2008:", P[b0])
add("static: best on 1999-2008, never changed", T[T.combo == b0])
add("ensemble: all 96 sets", A.ensemble(T, K, START, END))
v = 0
for W in [12, 36, None]:
    for m in ["mean", "t"]:
        wf, _ = A.walk_forward(T, dates, W, m); v += 1; add(f"WF re-optimise {W or 'expanding'} {m}", wf)
for reg in ["vol", "bull"]:
    for W in [36, None]:
        v += 1; add(f"regime-switch by {reg} {W or 'expanding'}", A.regime_walk_forward(T, dates, W, reg))
for N in [10, 20]:
    k = A.gate_perf(T, N); v += 1; add(f"ensemble + equity-curve gate {N}", A.ensemble(T[k], K, START, END))
for reg, side in [("vol", "hi"), ("vol", "lo"), ("bull", "up"), ("bull", "dn")]:
    v += 1; add(f"ensemble only when {reg}={side}", A.ensemble(T[T[reg] == side], K, START, END))
R = pd.DataFrame(res).set_index("label"); print(R.round(3).to_string())
rb = A.random_select(T, dates, K, np.random.default_rng(2), 1000)
print("\nrandom-set-each-quarter luck band (sharpe 5/50/95):", rb.sharpe.quantile([.05, .5, .95]).round(2).tolist())
for l in R.index:
    if l.startswith(("WF", "regime")): print(f"  {l:45s} sharpe {R.loc[l,'sharpe']:.2f} beats {np.mean(rb.sharpe < R.loc[l,'sharpe']):.0%} of random")
tt = T[(T.entry >= START)]; hs = tt.groupby("combo").net.mean()
print(f"\nhindsight best set {P[hs.idxmax()]} {hs.max():.3f}%/trade; median set {hs.median():.3f}; {int((hs>0).sum())}/{K} profitable. Variants tried: {v}")
yr = lambda x: x.groupby(x.exit.dt.year).net.sum()
print(pd.DataFrame({"canon": yr(T[(T.combo == canon) & (T.entry >= START)]), "ensemble": yr(A.ensemble(T, K, START, END)),
      "WF36 mean": yr(A.walk_forward(T, dates, 36, "mean")[0])}).round(1).T.to_string())
# vol-scaled size
rvn = rv.to_numpy()[T.ei.to_numpy()]; med = rv.expanding(min_periods=252).median().to_numpy()[T.ei.to_numpy()]
mult = np.clip(med / rvn, 0.25, 2.0)
for lab, a, b in [("2009-2016", "2009-01-01", "2017-01-01"), ("2017-2026", "2017-01-01", "2026-12-06")]:
    z = T[(T.entry >= a) & (T.entry < b)].copy(); m = mult[z.index.values]
    z1 = z.copy(); z1["net"] *= 1 / K; z2 = z.copy(); z2["net"] *= m / K
    print(f"vol-scaled size {lab}: sharpe fixed {A.score(z1)['sharpe']:.2f} -> scaled {A.score(z2)['sharpe']:.2f}")
R.to_csv("ibs_adaptive_results.csv")

print("\n===== family-level on/off gate =====")
for M in [3, 6, 12]:
    g = A.family_gate(T, M, START, END)
    for lab, x in [("ensemble", A.ensemble(T[g], K, START, END)), ("canonical", T[g & (T.combo == canon).to_numpy()])]:
        s = A.score(x, START, END); print(f"  gate {M:2d}m trailing, {lab:9s}: sharpe {s['sharpe']:.2f}  %/yr {s['pct_per_yr']:.1f}  maxdd {s['maxdd']:.1f}")
