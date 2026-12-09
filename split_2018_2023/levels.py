"""Price levels on NQ, ES, gold and BTC (1-min), split 2018-22 / 2023-26.
Engine: one trade a day at the first touch of a level inside the trading window (NQ/ES 09:30-15:55 NY,
gold 03:00-16:55 NY, BTC 00:00-23:55 UTC). Approach side = where the window opens relative to the level.
  fade : limit at the level, trade away from it (support / resistance)
  break: stop order at the level, trade through it
Stop s x ADR(14) from the level, target t x ADR or none (window end). Stop first in the same minute.
Costs a round trip: NQ 1.62 pt, ES 0.5 pt, gold 0.5 $, BTC 0.12 %. Result: % of price a trade.
Level families (all known before the window opens):
  Fib retracements of the prior day (and of the prior week) in the direction of the
  prior close's half of the range: buy the pullback after an up close, sell the rally after a down close. Every
  level from 0.20 to 0.80 in 0.02 steps plus the exact fibs, so fib levels can be compared with their neighbours.
  PDH, PDL, PDC, prior-day midpoint, overnight high/low (indices), classic pivots P/R1/S1/R2/S2, Camarilla
  H3/L3/H4/L4, prior week high/low, prior month high/low, weekly / monthly open, round numbers.
Selection: per market x family, the stop/target/mode with the best 2018-22 t is the pick.
Luck: fake levels = each day's real level moved by a random 0.1-0.4 x ADR up or down (10 draws), same pick."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from numba import njit
from nq_lib import matrices
from common import TRAIN, TEST, tstat

COST_PTS = {"nq": 1.62, "es": 0.5, "xau": 0.5}
WIN = {"nq": (570, 955), "es": (570, 955), "xau": (180, 1015), "btc": (0, 1435)}
ROUND = {"nq": 100.0, "es": 50.0, "xau": 25.0, "btc": 1000.0}

def matrices_utc(df):
    d = df.index.normalize().tz_localize(None); mins = (df.index.hour * 60 + df.index.minute).to_numpy()
    days, di = np.unique(d.to_numpy(), return_inverse=True); sh = (len(days), 1440)
    M = {k: np.full(sh, np.nan) for k in ("open", "high", "low", "close")}
    for k in M: M[k][di, mins] = df[k].to_numpy()
    return pd.DatetimeIndex(days), M["open"], M["high"], M["low"], M["close"]

@njit(cache=True)
def level_trade(O, H, L, C, lvl, ws, we, sd, td, mode, want):
    """mode 0 fade, 1 break. want: +1 only long trades, -1 only short, 0 any. Returns entry, exit, side."""
    nd = O.shape[0]; ep = np.full(nd, np.nan); xp = np.full(nd, np.nan); sdr = np.zeros(nd)
    for d in range(nd):
        lv = lvl[d]
        if not (lv == lv) or not (sd[d] > 0): continue
        o = np.nan; m0 = ws
        for m in range(ws, we):
            if O[d, m] == O[d, m]:
                o = O[d, m]; m0 = m; break
        if not (o == o) or o == lv: continue
        above = o > lv
        side = (1 if above else -1) if mode == 0 else (-1 if above else 1)
        if want != 0 and side != want: continue
        ent = -1
        for m in range(m0, we):
            if H[d, m] != H[d, m]: continue
            if (above and L[d, m] <= lv) or ((not above) and H[d, m] >= lv):
                ent = m; break
        if ent < 0: continue
        stop = lv - side * sd[d]
        tgt = lv + side * td[d] if td[d] == td[d] else np.nan
        x = np.nan; last = lv
        for m in range(ent, we):
            if H[d, m] != H[d, m]: continue
            last = C[d, m]
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop):
                x = stop; break
            if m > ent and tgt == tgt and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)):
                x = tgt; break
        if not (x == x): x = last
        ep[d] = lv; xp[d] = x; sdr[d] = side
    return ep, xp, sdr

def load(mk):
    if mk == "btc":
        days, O, H, L, C = matrices_utc(pd.read_parquet("data/btc_1m.parquet"))
    else:
        days, O, H, L, C, _ = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    keep = days >= "2017-06-01"
    return days[keep], O[keep], H[keep], L[keep], C[keep]

def session_hlc(days, O, H, L, C, a, b):
    hi = np.nanmax(H[:, a:b], axis=1); lo = np.nanmin(L[:, a:b], axis=1)
    cl = np.array([r[~np.isnan(r)][-1] if (~np.isnan(r)).any() else np.nan for r in C[:, a:b]])
    op = np.array([r[~np.isnan(r)][0] if (~np.isnan(r)).any() else np.nan for r in O[:, a:b]])
    n = np.sum(~np.isnan(C[:, a:b]), axis=1)
    ok = n > (b - a) * 0.6
    for v in (hi, lo, cl, op): v[~ok] = np.nan
    return hi, lo, cl, op

def prev_valid(x):
    s = pd.Series(x); return s.ffill().shift(1).to_numpy()   # prior trading day's value (skips empty days)

def run_market(mk):
    days, O, H, L, C = load(mk)
    ws, we = WIN[mk]
    hi, lo, cl, op = session_hlc(days, O, H, L, C, ws, we)
    valid = ~np.isnan(cl)
    rng = hi - lo
    adr = pd.Series(np.where(valid, rng, np.nan)).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
    pH, pL, pC = prev_valid(np.where(valid, hi, np.nan)), prev_valid(np.where(valid, lo, np.nan)), prev_valid(np.where(valid, cl, np.nan))
    pR = pH - pL
    lv = {}
    up = (pC - pL) / pR >= 0.5
    # fib grid on the prior day: level and wanted side
    fibs = sorted(set(np.round(np.arange(0.20, 0.801, 0.02), 3)) | {0.236, 0.382, 0.5, 0.618, 0.786})
    for f in fibs:
        lv[("fib day", f)] = (np.where(up, pH - f * pR, pL + f * pR), np.where(up, 1, -1))
    # weekly fib (prior calendar week)
    s = pd.DataFrame({"h": np.where(valid, hi, np.nan), "l": np.where(valid, lo, np.nan), "c": np.where(valid, cl, np.nan)}, index=days)
    wk = s.groupby(days.to_period("W-SUN")).agg({"h": "max", "l": "min", "c": "last"})
    wprev = wk.shift(1).reindex(days.to_period("W-SUN")).to_numpy()
    wH, wL, wC = wprev[:, 0], wprev[:, 1], wprev[:, 2]; wR = wH - wL; wup = (wC - wL) / wR >= 0.5
    for f in fibs:
        lv[("fib week", f)] = (np.where(wup, wH - f * wR, wL + f * wR), np.where(wup, 1, -1))
    mo = s.groupby(days.to_period("M")).agg({"h": "max", "l": "min", "c": "last"})
    mprev = mo.shift(1).reindex(days.to_period("M")).to_numpy()
    wopen = s.assign(o=op).groupby(days.to_period("W-SUN")).o.transform("first").to_numpy()
    mopen = s.assign(o=op).groupby(days.to_period("M")).o.transform("first").to_numpy()
    first_day_w = pd.Series(days.to_period("W-SUN")).ne(pd.Series(days.to_period("W-SUN")).shift()).to_numpy()
    first_day_m = pd.Series(days.to_period("M")).ne(pd.Series(days.to_period("M")).shift()).to_numpy()
    P = (pH + pL + pC) / 3
    simple = {
        "PDH": pH, "PDL": pL, "PDC": pC, "prior-day mid": (pH + pL) / 2,
        "pivot P": P, "pivot R1": 2 * P - pL, "pivot S1": 2 * P - pH, "pivot R2": P + pR, "pivot S2": P - pR,
        "Camarilla H3": pC + pR * 1.1 / 4, "Camarilla L3": pC - pR * 1.1 / 4,
        "Camarilla H4": pC + pR * 1.1 / 2, "Camarilla L4": pC - pR * 1.1 / 2,
        "prior week high": wH, "prior week low": wL, "prior month high": mprev[:, 0], "prior month low": mprev[:, 1],
        "weekly open": np.where(first_day_w, np.nan, wopen), "monthly open": np.where(first_day_m, np.nan, mopen),
        "round number above": np.ceil(op / ROUND[mk]) * ROUND[mk], "round number below": np.floor(op / ROUND[mk]) * ROUND[mk],
    }
    if mk in ("nq", "es"):
        # overnight 18:00 (prev day) - 09:30
        on_h = np.fmax(np.r_[np.nan, np.nanmax(H[:-1, 1080:], axis=1)], np.nanmax(H[:, :570], axis=1))
        on_l = np.fmin(np.r_[np.nan, np.nanmin(L[:-1, 1080:], axis=1)], np.nanmin(L[:, :570], axis=1))
        simple["overnight high"] = on_h; simple["overnight low"] = on_l
    for k, v in simple.items():
        lv[(k, 0)] = (v, np.zeros(len(days)))
    return days, O, H, L, C, adr, lv, valid, op

def pnl_pct(mk, ep, xp, sdr):
    cost = 0.0012 * ep if mk == "btc" else COST_PTS[mk]
    return (sdr * (xp - ep) - cost) / ep * 100

SL = [0.1, 0.25]; TG = [0.2, 0.5, np.nan]; MODES = [0, 1]

def evaluate(mk, days, O, H, L, C, adr, lvl, want, sl, tg, mode, ws, we):
    sd = sl * adr; td = tg * adr if tg == tg else np.full(len(adr), np.nan)
    ep, xp, sdr = level_trade(O, H, L, C, lvl.astype(float), ws, we, sd, td, mode, int(want) if np.isscalar(want) else 0)
    p = pnl_pct(mk, ep, xp, sdr)
    s = pd.Series(p, index=days)
    tr = s[(s.index >= TRAIN[0]) & (s.index < TRAIN[1])].dropna(); te = s[s.index >= TEST[0]].dropna()
    return tr, te

def evaluate_dir(mk, days, O, H, L, C, adr, lvl, wantarr, sl, tg, mode, ws, we):
    """fib: wanted side differs by day -> run longs and shorts separately and merge."""
    out = []
    for w in (1, -1):
        l2 = np.where(wantarr == w, lvl, np.nan)
        sd = sl * adr; td = tg * adr if tg == tg else np.full(len(adr), np.nan)
        ep, xp, sdr = level_trade(O, H, L, C, l2.astype(float), ws, we, sd, td, mode, w)
        out.append(pnl_pct(mk, ep, xp, sdr))
    p = np.where(np.isnan(out[0]), out[1], out[0])
    s = pd.Series(p, index=days)
    return s[(s.index >= TRAIN[0]) & (s.index < TRAIN[1])].dropna(), s[s.index >= TEST[0]].dropna()

if __name__ == "__main__":
    rows = []
    mk = sys.argv[1]
    days, O, H, L, C, adr, LV, valid, op = run_market(mk)
    ws, we = WIN[mk]
    rng0 = np.random.default_rng(0)
    for (fam, f), (lvl, want) in LV.items():
        is_fib = fam.startswith("fib")
        combos = list(itertools.product(SL, TG, [0] if is_fib else MODES))
        for sl, tg, mode in combos:
            if is_fib:
                tr, te = evaluate_dir(mk, days, O, H, L, C, adr, lvl, want, sl, tg, mode, ws, we)
            else:
                tr, te = evaluate(mk, days, O, H, L, C, adr, lvl, 0, sl, tg, mode, ws, we)
            rows.append(dict(mkt=mk, family=fam, level=f, sl=sl, tg=tg, mode="fade" if mode == 0 else "break",
                             train_n=len(tr), train_avg=tr.mean(), train_t=tstat(tr), test_n=len(te), test_avg=te.mean(), test_t=tstat(te)))
    R = pd.DataFrame(rows)
    # fake-level control for each non-fib family's training pick
    fake = []
    for fam, g in R[~R.family.str.startswith("fib")].groupby("family"):
        pick = g[g.train_n >= 50].sort_values("train_t", ascending=False)
        if pick.empty: continue
        pk = pick.iloc[0]; lvl = LV[(fam, 0)][0]; res = []
        for s in range(10):
            r = np.random.default_rng(s)
            off = r.uniform(0.1, 0.4, len(lvl)) * r.choice([-1, 1], len(lvl)) * adr
            tr, te = evaluate(mk, days, O, H, L, C, adr, lvl + off, 0, pk.sl, pk.tg, 0 if pk["mode"] == "fade" else 1, ws, we)
            res.append((tr.mean(), te.mean(), tstat(tr), tstat(te)))
        res = np.array(res)
        fake.append(dict(mkt=mk, family=fam, sl=pk.sl, tg=pk.tg, mode=pk["mode"], real_train=pk.train_avg, real_train_t=pk.train_t,
                         real_test=pk.test_avg, real_test_t=pk.test_t, fake_train=res[:, 0].mean(), fake_test=res[:, 1].mean(),
                         fake_test_p95=np.percentile(res[:, 1], 95), fake_train_p95=np.percentile(res[:, 0], 95)))
    R.to_csv(f"results/levels_{mk}.csv", index=False); pd.DataFrame(fake).to_csv(f"results/levels_fake_{mk}.csv", index=False)
    print(mk, "done", len(R))
