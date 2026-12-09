"""Parameter grids for level methods (NQ, ES, gold, BTC 1-min), split 2018-22 / 2023-26.
Levels: PDH, PDL, PDC, prior-day mid, pivots P/R1/S1/R2/S2, Camarilla H3/L3/H4/L4, overnight high/low (indices),
prior week high/low, weekly open, round numbers above/below.
  grid: stop {0.05,0.1,0.15,0.25,0.4,0.6} x ADR, target {0.1,0.2,0.3,0.5,0.75,1.0} x ADR or none, fade/break,
        entry offset {0, 0.05 x ADR} (fade: limit deeper through the level; break: stop order beyond it),
        window {full session, until 12:00 NY / 12:00 UTC}  -> 336 per level
Fibs: prior-day retracement levels 0.20-0.80 step 0.02 + exact fibs; direction {prior close half, daily EMA20 trend};
  stop {0.05,0.1,0.15,0.25,0.4}, target {0.1,0.2,0.3,0.5,1.0} x ADR, none, or the prior-day extreme; window full / morning.
Picks: best training t (>= 50 trades) and best plateau (median training t of the setting and its neighbours) per level.
Grid luck: the whole grid re-run with every level moved by a random 0.1-0.4 x ADR (3 draws) -> best training t by chance."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from numba import njit
from nq_lib import matrices
from levels import matrices_utc, session_hlc, prev_valid, ROUND
from common import TRAIN, TEST, tstat

@njit(cache=True)
def touch2(O, H, L, C, lvl, ws, we, sd, td, mode, want, off):
    nd = O.shape[0]; out = np.full(nd, np.nan); ent_px = np.full(nd, np.nan)
    for d in range(nd):
        lv = lvl[d]
        if not (lv == lv) or not (sd[d] > 0): continue
        o = np.nan; m0 = ws
        for m in range(ws, we):
            if O[d, m] == O[d, m]: o = O[d, m]; m0 = m; break
        if not (o == o) or o == lv: continue
        above = o > lv
        side = (1 if above else -1) if mode == 0 else (-1 if above else 1)
        if want[d] != 0 and side != want[d]: continue
        e = lv - off[d] if above else lv + off[d]          # deeper through the level from the open's side
        ent = -1
        for m in range(m0, we):
            if H[d, m] != H[d, m]: continue
            if (above and L[d, m] <= e) or ((not above) and H[d, m] >= e): ent = m; break
        if ent < 0: continue
        stop = e - side * sd[d]; tgt = e + side * td[d] if td[d] == td[d] else np.nan
        x = np.nan; last = e
        for m in range(ent, we):
            if H[d, m] != H[d, m]: continue
            last = C[d, m]
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop): x = stop; break
            if m > ent and tgt == tgt and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)): x = tgt; break
        if not (x == x): x = last
        out[d] = side * (x - e); ent_px[d] = e
    return out, ent_px

mk = sys.argv[1]
COSTP = {"nq": 1.62, "es": 0.5, "xau": 0.5}
WIN = {"nq": (570, 955), "es": (570, 955), "xau": (180, 1015), "btc": (0, 1435)}
if mk == "btc":
    days, O, H, L, C = matrices_utc(pd.read_parquet("data/btc_1m.parquet"))
else:
    days, O, H, L, C, _ = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
keep = days >= "2017-06-01"; days, O, H, L, C = days[keep], O[keep], H[keep], L[keep], C[keep]
nd = len(days); WS, WE = WIN[mk]; NOON = 720
hi, lo, cl, op = session_hlc(days, O, H, L, C, WS, WE); valid = ~np.isnan(cl)
ADR = pd.Series(np.where(valid, hi - lo, np.nan)).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
pH, pL, pC = (prev_valid(np.where(valid, x, np.nan)) for x in (hi, lo, cl)); pR = pH - pL; P = (pH + pL + pC) / 3
dclose = pd.Series(np.where(valid, cl, np.nan)).ffill()
ema20d = prev_valid(dclose.ewm(span=20, adjust=False).mean().where(valid).to_numpy())
s = pd.DataFrame({"h": np.where(valid, hi, np.nan), "l": np.where(valid, lo, np.nan), "o": op}, index=days)
wk = s.groupby(days.to_period("W-SUN")).agg({"h": "max", "l": "min"}).shift(1).reindex(days.to_period("W-SUN")).to_numpy()
wopen = s.groupby(days.to_period("W-SUN")).o.transform("first").to_numpy()
first_w = pd.Series(days.to_period("W-SUN")).ne(pd.Series(days.to_period("W-SUN")).shift()).to_numpy()
LV = {"PDH": pH, "PDL": pL, "PDC": pC, "prior-day mid": (pH + pL) / 2, "pivot P": P, "pivot R1": 2 * P - pL, "pivot S1": 2 * P - pH,
      "pivot R2": P + pR, "pivot S2": P - pR, "Cam H3": pC + pR * 1.1 / 4, "Cam L3": pC - pR * 1.1 / 4, "Cam H4": pC + pR * 1.1 / 2,
      "Cam L4": pC - pR * 1.1 / 2, "week high": wk[:, 0], "week low": wk[:, 1], "weekly open": np.where(first_w, np.nan, wopen),
      "round above": np.ceil(op / ROUND[mk]) * ROUND[mk], "round below": np.floor(op / ROUND[mk]) * ROUND[mk]}
if mk in ("nq", "es"):
    LV["ON high"] = np.fmax(np.r_[np.nan, np.nanmax(H[:-1, 1080:], axis=1)], np.nanmax(H[:, :WS], axis=1))
    LV["ON low"] = np.fmin(np.r_[np.nan, np.nanmin(L[:-1, 1080:], axis=1)], np.nanmin(L[:, :WS], axis=1))

def pct(pts, e):
    cost = 0.0012 * e if mk == "btc" else COSTP[mk]
    return (pts - cost) / e * 100
def tt(p):
    s_ = pd.Series(p, index=days)
    tr = s_[(s_.index >= TRAIN[0]) & (s_.index < TRAIN[1])].dropna(); te = s_[s_.index >= TEST[0]].dropna()
    return len(tr), tr.mean(), tstat(tr), len(te), te.mean(), tstat(te)

SL = [0.05, 0.1, 0.15, 0.25, 0.4, 0.6]; TG = [0.1, 0.2, 0.3, 0.5, 0.75, 1.0, np.nan]; OFF = [0.0, 0.05]
zero = np.zeros(nd, np.int64)
def level_grid(levels, tag):
    rows = []
    for name, lv in levels.items():
        for (i, sl), (j, tg), mode, (k, of), (w, we) in itertools.product(enumerate(SL), enumerate(TG), (0, 1), enumerate(OFF), enumerate([WE, min(NOON, WE)])):
            pts, e = touch2(O, H, L, C, lv.astype(float), WS, we, sl * ADR, tg * ADR if tg == tg else np.full(nd, np.nan), mode, zero, of * ADR)
            n1, a1, t1, n2, a2, t2 = tt(pct(pts, e))
            rows.append(dict(mkt=mk, run=tag, level=name, sl=sl, tg=tg, mode="fade" if mode == 0 else "break", off=of, window="full" if w == 0 else "morning",
                             ix=(i, j, k), train_n=n1, train_avg=a1, train_t=t1, test_n=n2, test_avg=a2, test_t=t2))
    return pd.DataFrame(rows)

R = level_grid(LV, "real")
nulls = []
for dr in range(3):
    rng = np.random.default_rng(dr)
    off_lv = {k: v + rng.uniform(0.1, 0.4, nd) * rng.choice([-1, 1], nd) * ADR for k, v in LV.items()}
    nulls.append(level_grid(off_lv, f"fake{dr}"))
# fibs
up = (pC - pL) / pR >= 0.5; trend_up = pC > ema20d
FIBS = sorted(set(np.round(np.arange(0.20, 0.801, 0.02), 3)) | {0.236, 0.382, 0.5, 0.618, 0.786})
SLF = [0.05, 0.1, 0.15, 0.25, 0.4]; TGF = [0.1, 0.2, 0.3, 0.5, 1.0, np.nan, "extreme"]
fr = []
for f, dirn in itertools.product(FIBS, ("close half", "EMA20 trend")):
    u = up if dirn == "close half" else trend_up
    lv = np.where(u, pH - f * pR, pL + f * pR); want = np.where(u, 1, -1).astype(np.int64)
    for (i, sl), (j, tg), (w, we) in itertools.product(enumerate(SLF), enumerate(TGF), enumerate([WE, min(NOON, WE)])):
        if tg == "extreme": td = f * pR
        elif tg == tg: td = tg * ADR
        else: td = np.full(nd, np.nan)
        pts, e = touch2(O, H, L, C, lv.astype(float), WS, we, sl * ADR, td, 0, want, np.zeros(nd))
        n1, a1, t1, n2, a2, t2 = tt(pct(pts, e))
        fr.append(dict(mkt=mk, fib=f, dir=dirn, sl=sl, tg=str(tg), window="full" if w == 0 else "morning", ix=(FIBS.index(f), i, j),
                       train_n=n1, train_avg=a1, train_t=t1, test_n=n2, test_avg=a2, test_t=t2))
pd.concat([R] + nulls).to_csv(f"results/grid_levels_{mk}.csv", index=False)
pd.DataFrame(fr).to_csv(f"results/grid_fib_{mk}.csv", index=False)
print(mk, "done", len(R), len(fr))
