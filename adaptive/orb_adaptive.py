"""Adaptive-parameter study 3: NQ opening-range breakout (preset E family), Nasdaq-100 1-min, 2013-2026.
E = London range 07:30-08:30, stop 1.0 x 14-day average daily range, no target, flat 15:55 NY (20:55 London).
Grid: range start {07:00,07:30,08:00} x length {30,60,90} x stop {0.5,0.75,1.0,1.5,2.0} x ADR = 45 sets.
P&L in $ per 1 MNQ ($2/pt), cost 1.5 pt + $1.24 per round trip. Stop-first on ambiguous minutes.
Decisions quarterly from 2017-01 (warm-up 2013-06..2016-12); the 2020 regime shift sits inside the test."""
import sys; sys.path.insert(0, "..")
import numpy as np, pandas as pd
from numba import njit
import adaptive_lib as A
from orb_sweep import day_matrix
pd.set_option("display.width", 220)
df = pd.read_parquet("data/ndx_1m.parquet")
days, O, H, L, C = day_matrix(df, "Europe/London")
nd = len(days)
cnt = np.sum(~np.isnan(H), axis=1)
with np.errstate(all="ignore"):
    dr = np.nanmax(np.where(np.isnan(H), -np.inf, H), axis=1) - np.nanmin(np.where(np.isnan(L), np.inf, L), axis=1)
dr = np.where(cnt > 600, dr, np.nan)
adr = pd.Series(dr).shift(1).rolling(14, min_periods=10).mean().to_numpy()
adr_med = pd.Series(adr).rolling(250, min_periods=120).median().shift(0).to_numpy()
EXIT = 20 * 60 + 55

@njit
def run(O, H, L, C, adr, rs, rl, slm, exit_m):
    nd = O.shape[0]; out = np.full((nd, 3), np.nan)   # pnl_pts, entry_min, exit_min
    for d in range(nd):
        if np.isnan(adr[d]): continue
        rh = -1e18; rlw = 1e18; ok = True
        for m in range(rs, rs + rl):
            if np.isnan(H[d, m]): ok = False; break
            rh = max(rh, H[d, m]); rlw = min(rlw, L[d, m])
        if not ok: continue
        ent = 0; px = 0.0; em = -1
        for m in range(rs + rl, exit_m):
            if np.isnan(H[d, m]): continue
            up = H[d, m] >= rh; dn = L[d, m] <= rlw
            if up and dn: ent = 0; em = m; break      # both in one minute: skip (counted as no trade)
            if up: ent = 1; px = max(rh, O[d, m]); em = m; break
            if dn: ent = -1; px = min(rlw, O[d, m]); em = m; break
        if ent == 0: continue
        stop = px - ent * slm * adr[d]; xm = exit_m; xp = np.nan
        for m in range(em, exit_m + 1):
            if np.isnan(H[d, m]): continue
            if (ent == 1 and L[d, m] <= stop) or (ent == -1 and H[d, m] >= stop):
                xp = stop; xm = m; break
        if np.isnan(xp):
            m = exit_m
            while m > em and np.isnan(C[d, m]): m -= 1
            xp = C[d, m]; xm = m
        out[d, 0] = ent * (xp - px); out[d, 1] = em; out[d, 2] = xm
    return out

rows, P = [], []
for rs in [7 * 60, 7 * 60 + 30, 8 * 60]:
    for rl in [30, 60, 90]:
        for sl in [0.5, 0.75, 1.0, 1.5, 2.0]:
            o = run(O, H, L, C, adr, rs, rl, sl, EXIT)
            ok = ~np.isnan(o[:, 0]); cid = len(P); P.append((rs, rl, sl))
            rows.append(pd.DataFrame({"combo": cid, "entry": days[ok] + pd.to_timedelta(o[ok, 1], "m"),
                                      "exit": days[ok] + pd.to_timedelta(o[ok, 2], "m"),
                                      "net": o[ok, 0] * 2.0 - 1.5 * 2.0 - 1.24, "ei": np.where(ok)[0]}))
T = pd.concat(rows, ignore_index=True); K = len(P)
hi = (adr > adr_med); T["vol"] = np.where(hi[T.ei], "hi", "lo"); T.loc[np.isnan(adr_med[T.ei]), "vol"] = "na"
canon = P.index((7 * 60 + 30, 60, 1.0)); print(K, "sets", len(T), "trades; E =", P[canon])
t = T[T.combo == canon]; print("Preset E by year ($/yr, 1 MNQ):", t.groupby(t.entry.dt.year).net.sum().round(0).astype(int).to_dict())
yy = T.groupby([T.entry.dt.year, "combo"]).net.sum().unstack(); print("share of 45 sets profitable by year:", (yy > 0).mean(axis=1).round(2).to_dict())
START, END = pd.Timestamp("2017-01-01"), pd.Timestamp("2026-12-01")
dates = A.decision_dates(START, END, 3)
res = []; add = lambda l, x: res.append(A.score(x, START, END, l))
add("static E (07:30, 60m, 1.0 ADR)", T[T.combo == canon])
b0 = T[T.exit < START].groupby("combo").net.mean().idxmax(); print("best on 2013-16:", P[b0])
add("static: best on 2013-16, never changed", T[T.combo == b0])
add("ensemble: all 45 sets", A.ensemble(T, K, START, END))
v = 0
for W in [12, 24, 36, None]:
    for m in ["mean", "t"]:
        wf, _ = A.walk_forward(T, dates, W, m); v += 1; add(f"WF re-optimise {W or 'expanding'} {m}", wf)
Tv = T[T.vol != "na"]
for W in [24, None]:
    v += 1; add(f"regime-switch by vol {W or 'expanding'}", A.regime_walk_forward(Tv, dates, W, "vol"))
Tn = T.reset_index(drop=True)
for N in [20, 40]:
    k = A.gate_perf(Tn, N); v += 1; add(f"ensemble + equity-curve gate {N}", A.ensemble(Tn[k], K, START, END))
    add(f"E + equity-curve gate {N}", Tn[(Tn.combo == canon) & k])
for side in ["hi", "lo"]:
    v += 1; add(f"ensemble only when ADR vol={side}", A.ensemble(Tv[Tv.vol == side], K, START, END))
R = pd.DataFrame(res).set_index("label"); print(R.round(2).to_string())
rb = A.random_select(T, dates, K, np.random.default_rng(3), 1000)
print("\nrandom-set luck band, sharpe 5/50/95:", rb.sharpe.quantile([.05, .5, .95]).round(2).tolist())
for l in R.index:
    if l.startswith(("WF", "regime")): print(f"  {l:42s} sharpe {R.loc[l,'sharpe']:.2f} beats {np.mean(rb.sharpe < R.loc[l,'sharpe']):.0%} of random")
yr = lambda x: x.groupby(x.exit.dt.year).net.sum().round(0)
print("\n$/yr per 1 MNQ:\n", pd.DataFrame({"E": yr(t[t.entry >= START]), "ensemble": yr(A.ensemble(T, K, START, END)),
      "WF24 mean": yr(A.walk_forward(T, dates, 24, "mean")[0]), "WF12 mean": yr(A.walk_forward(T, dates, 12, "mean")[0])}).T.to_string())
print("variants tried:", v)
R.to_csv("orb_adaptive_results.csv")

print("\n===== family-level on/off gate (does the whole strategy family work right now?) =====")
for M in [3, 6, 12]:
    g = A.family_gate(T, M, START, END)
    for lab, x in [("ensemble", A.ensemble(T[g], K, START, END)), ("E", T[g & (T.combo == canon).to_numpy()])]:
        s = A.score(x, START, END); print(f"  gate {M:2d}m trailing, {lab:8s}: sharpe {s['sharpe']:.2f}  $/yr {s['pct_per_yr']:.0f}  maxdd {s['maxdd']:.0f}  on-share {g[(T.entry>=START).to_numpy()].mean():.0%}")
