"""Confluence: intraday setups x filters, split 2018-22 / 2023-26 (NQ, ES, gold, BTC 1-min).
Base setups (one trade a day each, rules as in levels.py / vwap_mp.py / nq_orb.py; exit: stop 0.25 x ADR, else
the window close):
  level fade / break at PDH, PDL, PDC, prior-day mid, pivots P/R1/S1/R2/S2, Camarilla H3/L3/H4/L4,
  overnight high/low (indices), prior week high/low, round numbers above/below;
  fib 0.382 / 0.5 / 0.618 pullback of the prior day; VWAP pullback; ORB E (indices and gold).
Filters, all known at the entry minute (pass = agrees with the trade's side unless stated):
  daily trend: prior close vs daily EMA20 / EMA50; daily RSI14 vs 50; prior day closed in its upper (lower) half;
  VWAP side at entry; intraday 1-min EMA100 vs EMA300 (~ 5-min EMA20/60); fib confluence (entry within
  0.05 ADR of a prior-day 0.382/0.5/0.618); level confluence (within 0.05 ADR of another daily level);
  high / low volatility (ADR above / below its 100-day median); morning / afternoon entry (before / after 11:00 NY,
  BTC 12:00 UTC).
Combinations: every setup x each filter and x each pair of filters. Pick on 2018-22 t (>= 40 trades).
Luck: for a pick, 200 random subsets of the same setup's trades with the same count per period."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from numba import njit
from nq_lib import matrices, orb, lon_min, adr as adr_fut
from levels import matrices_utc, session_hlc, prev_valid, ROUND
from common import TRAIN, TEST, tstat

mk = sys.argv[1]
COSTP = {"nq": 1.62, "es": 0.5, "xau": 0.5}
WIN = {"nq": (570, 955), "es": (570, 955), "xau": (180, 1015), "btc": (0, 1435)}
if mk == "btc":
    df = pd.read_parquet("data/btc_1m.parquet"); days, O, H, L, C = matrices_utc(df)
    V = np.full(O.shape, np.nan); dd = df.index.normalize().tz_localize(None)
    V[np.searchsorted(days.values, dd.values), (df.index.hour * 60 + df.index.minute).to_numpy()] = df.volume.to_numpy()
    lon0 = None
else:
    days, O, H, L, C, lon0 = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    prof = pd.read_csv("data/qqq_5m_volume_profile.csv", index_col=0).iloc[:, 0]; w = np.zeros(1440)
    for m5, v in prof.items(): w[int(m5):int(m5) + 5] = v / 5
    if mk == "xau": w[:] = 1.0
    V = np.where(np.isnan(C), np.nan, w[None, :])
keep = days >= "2017-06-01"
days, O, H, L, C, V = days[keep], O[keep], H[keep], L[keep], C[keep], V[keep]
if lon0 is not None: lon0 = lon0[keep]
nd = len(days); WS, WE = WIN[mk]
hi, lo, cl, op = session_hlc(days, O, H, L, C, WS, WE); valid = ~np.isnan(cl)
ADR = pd.Series(np.where(valid, hi - lo, np.nan)).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
pH, pL, pC = (prev_valid(np.where(valid, x, np.nan)) for x in (hi, lo, cl)); pR = pH - pL; P = (pH + pL + pC) / 3

# ---- VWAP (as vwap_mp.py) and 1-min EMAs (continuous series) ----
tp = (H + L + C) / 3; wv = np.nan_to_num(np.where(np.isnan(tp), 0, V)); wv[:, :WS] = 0; wv[:, WE:] = 0
cw = np.cumsum(wv, 1); VW = np.where(cw > 0, np.cumsum(wv * np.nan_to_num(tp), 1) / np.where(cw > 0, cw, 1), np.nan)
flat = pd.Series(C.ravel()).ffill()
E100 = flat.ewm(span=100, adjust=False).mean().to_numpy().reshape(C.shape); E300 = flat.ewm(span=300, adjust=False).mean().to_numpy().reshape(C.shape)
dclose = pd.Series(np.where(valid, cl, np.nan)).ffill()
ema20d = prev_valid(dclose.ewm(span=20, adjust=False).mean().where(valid).to_numpy())
ema50d = prev_valid(dclose.ewm(span=50, adjust=False).mean().where(valid).to_numpy())
ch = dclose.diff(); u = ch.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-ch).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
rsi14d = prev_valid((100 - 100 / (1 + u / dn)).where(valid).to_numpy())
adr_med = pd.Series(ADR).rolling(100, min_periods=50).median().to_numpy()

@njit(cache=True)
def touch(O, H, L, C, lvl, ws, we, sd, mode, want):
    nd = O.shape[0]; ep = np.full(nd, np.nan); xp = np.full(nd, np.nan); sdr = np.zeros(nd); em = np.full(nd, -1)
    for d in range(nd):
        lv = lvl[d]
        if not (lv == lv) or not (sd[d] > 0): continue
        o = np.nan; m0 = ws
        for m in range(ws, we):
            if O[d, m] == O[d, m]: o = O[d, m]; m0 = m; break
        if not (o == o) or o == lv: continue
        above = o > lv
        side = (1 if above else -1) if mode == 0 else (-1 if above else 1)
        if want != 0 and side != want: continue
        ent = -1
        for m in range(m0, we):
            if H[d, m] != H[d, m]: continue
            if (above and L[d, m] <= lv) or ((not above) and H[d, m] >= lv): ent = m; break
        if ent < 0: continue
        stop = lv - side * sd[d]; x = np.nan; last = lv
        for m in range(ent, we):
            if H[d, m] != H[d, m]: continue
            last = C[d, m]
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop): x = stop; break
        if not (x == x): x = last
        ep[d] = lv; xp[d] = x; sdr[d] = side; em[d] = ent
    return ep, xp, sdr, em

def to_trades(name, ep, xp, sdr, em):
    ok = sdr != 0
    cost = 0.0012 * ep if mk == "btc" else COSTP[mk]
    pnl = (sdr * (xp - ep) - cost) / ep * 100
    return pd.DataFrame({"setup": name, "d": np.where(ok)[0], "side": sdr[ok], "e": ep[ok], "m": em[ok], "pnl": pnl[ok]})

sd = 0.25 * ADR
levels = {"PDH": pH, "PDL": pL, "PDC": pC, "prior-day mid": (pH + pL) / 2, "pivot P": P, "pivot R1": 2 * P - pL, "pivot S1": 2 * P - pH,
          "pivot R2": P + pR, "pivot S2": P - pR, "Cam H3": pC + pR * 1.1 / 4, "Cam L3": pC - pR * 1.1 / 4, "Cam H4": pC + pR * 1.1 / 2,
          "Cam L4": pC - pR * 1.1 / 2, "round above": np.ceil(op / ROUND[mk]) * ROUND[mk], "round below": np.floor(op / ROUND[mk]) * ROUND[mk]}
s = pd.DataFrame({"h": np.where(valid, hi, np.nan), "l": np.where(valid, lo, np.nan)}, index=days)
wk = s.groupby(days.to_period("W-SUN")).agg({"h": "max", "l": "min"}).shift(1).reindex(days.to_period("W-SUN")).to_numpy()
levels["week high"], levels["week low"] = wk[:, 0], wk[:, 1]
if mk != "btc":
    levels["ON high"] = np.fmax(np.r_[np.nan, np.nanmax(H[:-1, 1080:], axis=1)], np.nanmax(H[:, :WS], axis=1))   # 18:00 -> window start (no look-ahead)
    levels["ON low"] = np.fmin(np.r_[np.nan, np.nanmin(L[:-1, 1080:], axis=1)], np.nanmin(L[:, :WS], axis=1))
TR = []
for nm, lv in levels.items():
    for mode in (0, 1):
        TR.append(to_trades(f"{nm} {'fade' if mode == 0 else 'break'}", *touch(O, H, L, C, lv.astype(float), WS, WE, sd, mode, 0)))
up = (pC - pL) / pR >= 0.5
fibs = {f: np.where(up, pH - f * pR, pL + f * pR) for f in (0.382, 0.5, 0.618)}
for f, lv in fibs.items():
    parts = []
    for wnt in (1, -1):
        parts.append(to_trades(f"fib {f}", *touch(O, H, L, C, np.where(np.where(up, 1, -1) == wnt, lv, np.nan).astype(float), WS, WE, sd, 0, wnt)))
    TR.append(pd.concat(parts))
# VWAP pullback: trend in first hour (BTC 4 h), first touch of VWAP after it
T1 = 240 if mk == "btc" else 630
vl = np.full(nd, np.nan); want = np.zeros(nd)
for d in range(nd):
    seg = C[d, WS:T1]; vv = VW[d, WS:T1]; okm = ~np.isnan(seg)
    if okm.sum() < 20: continue
    ab = (seg[okm] > vv[okm]).mean(); cT = C[d, T1 - 1]
    if ab >= 0.8 and cT > VW[d, T1 - 1]: want[d] = 1
    elif ab <= 0.2 and cT < VW[d, T1 - 1]: want[d] = -1
@njit(cache=True)
def vwap_pb(H, L, C, VW, want, T1, WE, sd):
    nd = H.shape[0]; ep = np.full(nd, np.nan); xp = np.full(nd, np.nan); sdr = np.zeros(nd); em = np.full(nd, -1)
    for d in range(nd):
        side = want[d]
        if side == 0 or not (sd[d] > 0): continue
        for m in range(T1, WE):
            if H[d, m] != H[d, m]: continue
            lv = VW[d, m - 1]
            if L[d, m] <= lv <= H[d, m]:
                stop = lv - side * sd[d]; x = np.nan; last = lv
                for j in range(m, WE):
                    if H[d, j] != H[d, j]: continue
                    last = C[d, j]
                    if (side == 1 and L[d, j] <= stop) or (side == -1 and H[d, j] >= stop): x = stop; break
                if x != x: x = last
                ep[d] = lv; xp[d] = x; sdr[d] = side; em[d] = m; break
    return ep, xp, sdr, em
TR.append(to_trades("VWAP pullback", *vwap_pb(H, L, C, VW, want, T1, WE, sd)))
if mk != "btc":
    rs, re_ = lon_min(lon0, 730), lon_min(lon0, 830); ex = np.full(nd, 955)
    a = adr_fut(days, H, L); slv = np.where(days.dayofweek.to_numpy() < 5, a, np.nan)
    dr, ep, xp, em, kind = orb(O, H, L, C, rs, re_, ex, slv, np.full(nd, np.nan), 0)
    TR.append(to_trades("ORB E", ep, xp, dr.astype(float), em))
T = pd.concat(TR, ignore_index=True); T = T[T.m >= 0]
d, m, sdr = T.d.to_numpy(), T.m.to_numpy(), T.side.to_numpy(); mm1 = np.maximum(m - 1, 0)
px = C[d, mm1]; px = np.where(np.isnan(px), T.e.to_numpy(), px)
allfib = np.stack([fibs[f] for f in fibs], 1)
others = np.stack(list(levels.values()), 1)
dist_fib = np.nanmin(np.abs(allfib[d] - T.e.to_numpy()[:, None]), 1)
dl = np.abs(others[d] - T.e.to_numpy()[:, None]); dl[dl < 1e-9] = np.inf; dist_lvl = np.nanmin(dl, 1)
noon = 720 if mk == "btc" else 660
F = {
    "daily EMA20 trend": np.sign(pC[d] - ema20d[d]) == sdr, "daily EMA50 trend": np.sign(pC[d] - ema50d[d]) == sdr,
    "daily RSI14": np.sign(rsi14d[d] - 50) == sdr, "prior close half": np.where(up[d], 1, -1) == sdr,
    "VWAP side": np.sign(px - VW[d, mm1]) == sdr, "1m EMA100>300": np.sign(E100[d, mm1] - E300[d, mm1]) == sdr,
    "fib confluence": dist_fib < 0.05 * ADR[d], "level confluence": dist_lvl < 0.05 * ADR[d],
    "high vol": ADR[d] > adr_med[d], "low vol": ADR[d] <= adr_med[d], "morning": m < noon, "afternoon": m >= noon}
for k, v in F.items(): T[k] = np.asarray(v, bool)
T["time"] = days[d]
fnames = list(F)
rows = []
def stat(sub):
    tr = sub[(sub.time >= TRAIN[0]) & (sub.time < TRAIN[1])].pnl; te = sub[sub.time >= TEST[0]].pnl
    return len(tr), tr.mean(), tstat(tr), len(te), te.mean(), tstat(te)
for su, g in T.groupby("setup"):
    rows.append(dict(mkt=mk, setup=su, filters="(none)", nf=0, **dict(zip(["train_n", "train_avg", "train_t", "test_n", "test_avg", "test_t"], stat(g)))))
    for k in range(1, 3):
        for fs in itertools.combinations(fnames, k):
            if "high vol" in fs and "low vol" in fs or "morning" in fs and "afternoon" in fs: continue
            sub = g[np.logical_and.reduce([g[f].to_numpy() for f in fs])]
            rows.append(dict(mkt=mk, setup=su, filters=" + ".join(fs), nf=k, **dict(zip(["train_n", "train_avg", "train_t", "test_n", "test_avg", "test_t"], stat(sub)))))
R = pd.DataFrame(rows)
# luck for top 20 combos (by train t, >= 40 trades, with a filter): random subsets of the same setup
top = R[(R.nf > 0) & (R.train_n >= 40)].sort_values("train_t", ascending=False).head(20)
lk = []
for _, r in top.iterrows():
    g = T[T.setup == r.setup]; gtr = g[(g.time >= TRAIN[0]) & (g.time < TRAIN[1])]; gte = g[g.time >= TEST[0]]
    rng = np.random.default_rng(0); a_, b_ = [], []
    for _ in range(200):
        a_.append(gtr.pnl.sample(int(r.train_n), random_state=rng.integers(1e9)).mean())
        if r.test_n > 1: b_.append(gte.pnl.sample(int(r.test_n), random_state=rng.integers(1e9)).mean())
    lk.append({**r.to_dict(), "luck_train_p95": np.percentile(a_, 95), "luck_test_p95": np.percentile(b_, 95) if b_ else np.nan})
R.to_csv(f"results/combo_levels_{mk}.csv", index=False); pd.DataFrame(lk).to_csv(f"results/combo_levels_top_{mk}.csv", index=False)
print(mk, "done", len(R), "combos")
