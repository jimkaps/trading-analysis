"""Parameter grids for combinations on the live strategies, split 2018-22 / 2023-26.
ORB E (NQ, ES, gold; rules as nq_orb.py preset E) x volatility filter x daily trend filter:
  volatility: ADR length {5,14,30} vs its rolling median over {50,100,250} days, keep {above, below} or no filter (19)
  trend: trade only in the direction of the prior close vs daily EMA {none, 20, 50, 100, 200}            -> 95 settings
IBS app rule (NQ, CFD costs; rules as nq_ibs.py) x trend filter x volatility filter:
  trend: 15:50 price vs daily SMA {none, 20, 50, 100, 200} {above, below}; volatility: as above            -> 171 settings
All filters use data known before the entry. Pick: best training t (>= 40 trades) and plateau pick.
Grid luck: for each draw, random subsets of the unfiltered trades with the same count as each setting; best training t
over the whole grid = best found by chance (50 draws)."""
import warnings; warnings.filterwarnings("ignore")
import itertools, numpy as np, pandas as pd
from nq_lib import matrices, orb, lon_min, adr as adr_fut
from common import TRAIN, TEST, tstat

COSTP = {"nq": 1.62, "es": 0.5, "xau": 0.5}
def vol_filters(dates_idx, rng_daily):
    """rng_daily: Series of completed-day ranges indexed by date (known after each day) -> dict name -> bool per row (prior info)."""
    out = {("none",): None}
    for la, (lb), side in itertools.product([5, 14, 30], [50, 100, 250], ["above", "below"]):
        a = rng_daily.rolling(la, min_periods=max(3, la // 2)).mean().shift(1)
        med = a.rolling(lb, min_periods=lb // 2).median()
        ok = (a > med) if side == "above" else (a <= med)
        out[(la, lb, side)] = ok.reindex(dates_idx).fillna(False).to_numpy()
    return out
def evaluate(pnl, dates, masks, label, rng, ndraw=50):
    trm = (dates >= TRAIN[0]) & (dates < TRAIN[1]); tem = dates >= TEST[0]
    rows = []
    for key, m in masks.items():
        x = pnl[m]; dt = dates[m]; a = x[(dt >= TRAIN[0]) & (dt < TRAIN[1])]; b = x[dt >= TEST[0]]
        rows.append(dict(**label, filt=str(key[1:]) if False else str(key), ix=key[0], train_n=len(a), train_avg=a.mean(), train_t=tstat(pd.Series(a)),
                         test_n=len(b), test_avg=b.mean(), test_t=tstat(pd.Series(b)), mask=m))
    # luck
    pa, pb = pnl[trm], pnl[tem]
    best = []
    for _ in range(ndraw):
        bt = -9
        for r in rows:
            if r["train_n"] < 40 or r["train_n"] == len(pa): continue
            s = rng.choice(pa, r["train_n"], replace=False); bt = max(bt, tstat(pd.Series(s)))
        best.append(bt)
    return rows, np.array(best)

out = []; luck = {}
rng = np.random.default_rng(0)
for mk in ("nq", "es", "xau"):
    days, O, H, L, C, lon0 = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    keep = days >= "2017-06-01"; days, O, H, L, C, lon0 = days[keep], O[keep], H[keep], L[keep], C[keep], lon0[keep]
    nd = len(days); rs, re_ = lon_min(lon0, 730), lon_min(lon0, 830); ex = np.full(nd, 955)
    a = adr_fut(days, H, L); slv = np.where(days.dayofweek.to_numpy() < 5, a, np.nan)
    dr, ep, xp, em, kind = orb(O, H, L, C, rs, re_, ex, slv, np.full(nd, np.nan), 0)
    ok = dr != 0
    pnl = ((dr * (xp - ep) - COSTP[mk]) / ep * 100)[ok]; dts = days[ok]; side = dr[ok]
    # daily ranges / closes (futures-style day up to 17:00)
    hi = np.nanmax(np.where(np.arange(1440) < 1020, H, np.nan), 1); lo = np.nanmin(np.where(np.arange(1440) < 1020, L, np.nan), 1)
    cl = pd.Series([r[~np.isnan(r)][-1] if (~np.isnan(r[:1020])).any() else np.nan for r in C[:, :1020]], index=days)
    rngd = pd.Series(hi - lo, index=days).dropna(); cl = cl.dropna()
    V = vol_filters(dts, rngd)
    masks = {}
    for (j, (vk, vm)), (k, n) in itertools.product(enumerate(V.items()), enumerate([None, 20, 50, 100, 200])):
        m = np.ones(len(pnl), bool) if vm is None else vm.copy()
        if n:
            e = cl.ewm(span=n, adjust=False).mean(); pc = cl.shift(1).reindex(dts).to_numpy(); pe = e.shift(1).reindex(dts).to_numpy()
            m &= np.sign(pc - pe) == side
        masks[((j, k), vk, n)] = m
    rows, best = evaluate(pnl, dts, {(k[0],) + k[1:]: v for k, v in masks.items()}, dict(mkt=mk, strat="ORB E"), rng)
    for r in rows: r["filt"] = f"vol {r['filt']}"
    out += rows; luck[(mk, "ORB E")] = best
    print(mk, "ORB E", len(rows), flush=True)

# IBS
src = open("nq_ibs.py").read(); g = {}
exec(src[:src.index("rows, lines")], g)
D, simulate = g["D"], g["simulate"]
app = ((D.ibs_live < 0.3) & (D.ibs_prev < 0.3)) | (D.ibs_live < 0.1) | (D.rsi < 10)
t = simulate(app); t["time"] = pd.to_datetime(t.time)
rngd = (D.hi - D.lo); V = vol_filters(pd.DatetimeIndex(t.time), rngd)
p_at = D.p.reindex(t.time).to_numpy()
masks = {}
for (j, (vk, vm)), (k, (n, sd)) in itertools.product(enumerate(V.items()), enumerate([(None, None)] + [(n, s) for n in (20, 50, 100, 200) for s in ("above", "below")])):
    m = np.ones(len(t), bool) if vm is None else vm.copy()
    if n:
        sma = D.c.rolling(n).mean().shift(1).reindex(t.time).to_numpy()
        m &= (p_at > sma) if sd == "above" else (p_at <= sma)
    masks[((j, k), vk, (n, sd))] = m
rows, best = evaluate(t.pnl.to_numpy(), pd.DatetimeIndex(t.time), masks, dict(mkt="nq", strat="IBS app"), rng)
out += rows; luck[("nq", "IBS app")] = best
R = pd.DataFrame(out).drop(columns="mask"); R["ix"] = R.ix.astype(str)
R.to_csv("results/grid_combo.csv", index=False)
pd.DataFrame({f"{k[0]} {k[1]}": v for k, v in luck.items()}).to_csv("results/grid_combo_luck.csv", index=False)
print("done", len(R))
