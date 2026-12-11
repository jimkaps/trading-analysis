"""Stop-loss / take-profit grids for non-ORB intraday strategies, judged directly on prop-firm profit (Lucid Flex 50K and
MFFU Builder 50K, blown accounts re-bought; engine ../prop_firms.py). Pick on 2018-22, read 2023-26.
  A. NQ noise-band momentum (rule as prop_other.py) + a daily stop {none, 150, 250, 400 $/MNQ} and daily take-profit
     {none, 200, 400, 800 $/MNQ}: flat for the day when the day's running P&L hits either (stop first in a minute)
  B. ES pivot R1 breakout: stop {0.1, 0.15, 0.25, 0.4} x ADR, target {0.25, 0.5, 0.75, 1.0 x ADR, none}
  C. NQ prior-week-high breakout: stop {0.1, 0.15, 0.25, 0.4} x ADR, target {0.25, 0.5, 1.0 x ADR, none}
  D. NEW: intraday volatility breakout (NQ): stop orders at the 09:30 open +/- k x prior RTH range, k {0.3, 0.5, 0.7},
     first touch 09:31-15:55 (both in one minute: skipped), stop {0.15, 0.25, 0.4} x ADR, target {0.5, 1.0 x ADR, none}
Sizes: NQ 1-3 MNQ, ES 2-6 MES. Picks per strategy x plan: best training median net/yr, and the plateau pick
(median over the setting and its stop/target neighbours at the same size). Grid luck: the whole grid re-run with a
random side each day (stops and targets re-applied), 3 draws -> best training result by chance."""
import warnings; warnings.filterwarnings("ignore")
import sys, itertools
import numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, "..")
import prop_firms as pf
from nq_lib import matrices
from levels import session_hlc, prev_valid
from common import TRAIN, TEST

def mn(h): return h // 100 * 60 + h % 100
SPEC = {"nq": (2.0, 1.0), "es": (5.0, 0.5)}
WS, WE = 570, 955

def load(mk):
    days, O, H, L, C, _ = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    keep = (days >= "2017-06-01") & (days.dayofweek < 5)
    days, O, H, L, C = days[keep], O[keep], H[keep], L[keep], C[keep]
    hi, lo, cl, op = session_hlc(days, O, H, L, C, WS, WE); valid = ~np.isnan(cl)
    adr = pd.Series(np.where(valid, hi - lo, np.nan)).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
    return dict(days=days, O=O, H=H, L=L, C=C, hi=hi, lo=lo, cl=cl, op=op, valid=valid, adr=adr)

@njit(cache=True)
def walk_all(H, L, C, d_, m_, e_, side_, sd_, td_, end):
    n = len(d_); g = np.zeros(n); lo = np.zeros(n); hi = np.zeros(n)
    for i in range(n):
        d = d_[i]; m0 = m_[i]; e = e_[i]; side = side_[i]; stop = e - side * sd_[i]; tgt = e + side * td_[i] if td_[i] == td_[i] else np.nan
        l = 0.0; h = 0.0; lastc = e; x = np.nan
        for m in range(m0, end):
            if H[d, m] != H[d, m]: continue
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop):
                x = stop; l = min(l, side * (stop - e)); break
            adv = (L[d, m] - e) if side == 1 else (e - H[d, m]); fav = (H[d, m] - e) if side == 1 else (e - L[d, m])
            l = min(l, adv); h = max(h, fav); lastc = C[d, m]
            if tgt == tgt and m > m0 and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)):
                x = tgt; h = max(h, side * (tgt - e)); break
        if x != x: x = lastc
        g[i] = side * (x - e); lo[i] = l; hi[i] = h
    return g, lo, hi

@njit(cache=True)
def noise_days(H, L, C, idx, want, dsl, dtp, flip):
    """want[ii, k]: wanted position at check k (10:00 + 30k, decided on close of minute before); exec at C[d, m-1]."""
    n = len(idx); g = np.zeros(n); lo = np.zeros(n); hi = np.zeros(n); ntr = np.zeros(n)
    for ii in range(n):
        d = idx[ii]; pos = 0; e = 0.0; real = 0.0; l = 0.0; h = 0.0; nt = 0; done = False
        for m in range(600, 955):
            k = (m - 600) // 30
            if (m - 600) % 30 == 0 and m <= 930:
                p = C[d, m - 1]
                if p == p:
                    w = want[ii, k] * flip[ii]
                    if w != pos:
                        if pos != 0: real += pos * (p - e)
                        if w != 0: nt += 1
                        pos = w; e = p
            if pos != 0 and H[d, m] == H[d, m]:
                worst = real + ((L[d, m] - e) if pos == 1 else (e - H[d, m])); best = real + ((H[d, m] - e) if pos == 1 else (e - L[d, m]))
                if dsl == dsl and worst <= -dsl:
                    real = -dsl; l = min(l, -dsl); pos = 0; done = True; break
                l = min(l, worst); h = max(h, best)
                if dtp == dtp and best >= dtp:
                    real = dtp; h = max(h, dtp); pos = 0; done = True; break
        if not done and pos != 0:
            lastc = np.nan
            for m in range(950, 955):
                if C[d, m] == C[d, m]: lastc = C[d, m]
            if lastc == lastc: real += pos * (lastc - e)
        g[ii] = real; lo[ii] = l; hi[ii] = h; ntr[ii] = nt
    return g, lo, hi, ntr

def sim(dates, pnl, low, high, plan, s, e, every=21):
    p = pf.PLANS[plan]; P = np.array([float(p[f]) for f in pf.FIELDS])
    m = (dates >= s) & (dates < e); d = dates[m]
    if m.sum() < 20: return np.nan, np.nan, np.nan
    fin = ((pnl[m] + 3.24) / 2).astype(float); adv = np.zeros((m.sum(), 1), np.float32); fav = adv.copy()
    adv[:, 0] = (low[m] + 3.24) / 2; fav[:, 0] = high[m] / 2; nlen = np.ones(m.sum(), np.int64)
    cal = ((d - d[0]).days).to_numpy().astype(np.int64); n = len(d)
    starts = [i for i in range(n) if cal[-1] - cal[i] >= 365]
    step = max(1, every * n // max(1, int((cal[-1] - cal[0]) / 365.25 * 252)))
    out = []; pays = []
    for st in starts[::step]:
        curve, bought, passed, npay, paid, fbust, retired = pf.simulate(fin, adv, fav, nlen, cal, st, 1, 1, P)
        yrs = (cal[-1] - cal[st]) / 365.25; out.append(curve[-1] / yrs); pays.append(npay / yrs)
    f = np.array(out); return np.median(f), f.min(), np.median(pays)

def usd(g, lo, hi, ntr, mk, q):
    mult, slip = SPEC[mk]; c = ntr * (slip * mult + 1.24) * q
    return g * mult * q - c, lo * mult * q - c, np.maximum(hi * mult * q - c, 0)

PLANS = ("Lucid Flex 50K", "MFFU Builder 50K")
FLIPS = [None] + [np.random.default_rng(500 + i) for i in range(3)]

def evaluate(name, mk, sizes, cases):
    """cases: list of (params dict, ix tuple, fn(flip_rng) -> (dates, g, lo, hi, ntr))"""
    rows = []
    for prm, ix, fn in cases:
        for di, rng in enumerate(FLIPS):
            dates, g, lo, hi, ntr = fn(rng)
            for q in sizes:
                pnl, low, high = usd(g, lo, hi, ntr, mk, q)
                for plan in PLANS:
                    for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                        if di > 0 and lab == "test": continue
                        med, worst, pay = sim(dates, pnl, low, high, plan, s, e, 21 if di == 0 else 63)
                        rows.append(dict(strategy=name, run="real" if di == 0 else f"random{di}", size=q, plan=plan, period=lab,
                                         params=str(prm), ix=ix, net_med=med, net_worst=worst, payouts_yr=pay))
    return rows

ALL = []
# ---- A noise band
D = load("nq"); a, b = mn(930), mn(1600)
ok = np.array([np.sum(~np.isnan(D["C"][d, a:b])) > 330 for d in range(len(D["days"]))]); idx = np.where(ok)[0]
rth_o = np.array([D["O"][d, a:a + 5][~np.isnan(D["O"][d, a:a + 5])][0] if ok[d] and (~np.isnan(D["O"][d, a:a + 5])).any() else np.nan for d in range(len(D["days"]))])
mv = np.full((len(D["days"]), 1440), np.nan)
for d in idx: mv[d, a:b] = np.abs(D["C"][d, a:b] / rth_o[d] - 1)
sig = pd.DataFrame(mv[idx]).rolling(14).mean().shift(1).to_numpy()
keep = ~np.isnan(sig[:, mn(1000)]) & ~np.isnan(rth_o[idx]); idx = idx[keep]; sig = sig[keep]
want = np.zeros((len(idx), 12), np.int64)
for ii, d in enumerate(idx):
    for k in range(12):
        m = 600 + 30 * k; p = D["C"][d, m - 1]
        if p == p:
            up, dn = rth_o[d] * (1 + sig[ii, m - 1]), rth_o[d] * (1 - sig[ii, m - 1]); want[ii, k] = 1 if p > up else -1 if p < dn else 0
        else: want[ii, k] = want[ii, k - 1] if k else 0
nb_dates = D["days"][idx]
cases = []
for (i, sl), (j, tp) in itertools.product(enumerate([np.nan, 150, 250, 400]), enumerate([np.nan, 200, 400, 800])):
    def fn(rng, sl=sl, tp=tp):
        fl = np.ones(len(idx), np.int64) if rng is None else rng.choice([-1, 1], len(idx)).astype(np.int64)
        g, lo, hi, ntr = noise_days(D["H"], D["L"], D["C"], idx, want, sl / 2.0, tp / 2.0, fl)   # $/MNQ -> points
        okd = ntr > 0
        return nb_dates[okd], g[okd], lo[okd], hi[okd], ntr[okd]
    cases.append((dict(day_stop=sl, day_tp=tp), (i, j), fn))
ALL += evaluate("A NQ noise-band momentum", "nq", [1, 2, 3], cases); print("A done", flush=True)

# ---- B / C level breakouts
def level_cases(mk, which, SL, TG):
    D = load(mk); days = D["days"]
    pH, pL, pC = (prev_valid(np.where(D["valid"], D[x], np.nan)) for x in ("hi", "lo", "cl"))
    if which == "R1": lvl = 2 * (pH + pL + pC) / 3 - pL
    else:
        s = pd.DataFrame({"h": np.where(D["valid"], D["hi"], np.nan)}, index=days)
        lvl = s.groupby(days.to_period("W-SUN")).h.max().shift(1).reindex(days.to_period("W-SUN")).to_numpy()
    ent = []
    for d in range(len(days)):
        lv = lvl[d]
        if not (lv == lv) or not (D["adr"][d] > 0) or not D["valid"][d]: continue
        o = D["op"][d]
        if not (o == o) or o >= lv: continue
        hh = D["H"][d, WS:WE]; hit = np.where(hh >= lv)[0]
        if len(hit): ent.append((d, WS + hit[0], lv, D["adr"][d]))
    E = np.array(ent); d_, m_, e_, adr_ = E[:, 0].astype(np.int64), E[:, 1].astype(np.int64), E[:, 2], E[:, 3]
    cases = []
    for (i, sl), (j, tg) in itertools.product(enumerate(SL), enumerate(TG)):
        def fn(rng, sl=sl, tg=tg):
            side = np.ones(len(d_), np.int64) if rng is None else rng.choice([-1, 1], len(d_)).astype(np.int64)
            g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, side, sl * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
            return days[d_], g, lo, hi, np.ones(len(d_))
        cases.append((dict(stop=sl, target=tg), (i, j), fn))
    return cases
ALL += evaluate("B ES pivot R1 breakout", "es", [2, 4, 6], level_cases("es", "R1", [0.1, 0.15, 0.25, 0.4], [0.25, 0.5, 0.75, 1.0, np.nan])); print("B done", flush=True)
ALL += evaluate("C NQ prior-week-high breakout", "nq", [1, 2, 3], level_cases("nq", "week", [0.1, 0.15, 0.25, 0.4], [0.25, 0.5, 1.0, np.nan])); print("C done", flush=True)

# ---- D intraday volatility breakout (new)
D = load("nq"); days = D["days"]
prior_rng = prev_valid(np.where(D["valid"], D["hi"] - D["lo"], np.nan))
cases = []
for (ki, k), (i, sl), (j, tg) in itertools.product(enumerate([0.3, 0.5, 0.7]), enumerate([0.15, 0.25, 0.4]), enumerate([0.5, 1.0, np.nan])):
    ent = []
    for d in range(len(days)):
        o = D["op"][d]; r = prior_rng[d]
        if not (o == o and r == r and D["adr"][d] > 0 and D["valid"][d]): continue
        bu, bd = o + k * r, o - k * r
        for m in range(WS + 1, WE):
            hh, ll = D["H"][d, m], D["L"][d, m]
            if hh != hh: continue
            u, dn = hh >= bu, ll <= bd
            if u and dn: break
            if u: ent.append((d, m, max(bu, D["O"][d, m]), 1, D["adr"][d])); break
            if dn: ent.append((d, m, min(bd, D["O"][d, m]), -1, D["adr"][d])); break
    E = np.array(ent); d_, m_, e_, s_, adr_ = E[:, 0].astype(np.int64), E[:, 1].astype(np.int64), E[:, 2], E[:, 3].astype(np.int64), E[:, 4]
    def fn(rng, d_=d_, m_=m_, e_=e_, s_=s_, adr_=adr_, sl=sl, tg=tg):
        side = s_ if rng is None else s_ * rng.choice([-1, 1], len(d_)).astype(np.int64)
        g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, side, sl * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
        return days[d_], g, lo, hi, np.ones(len(d_))
    cases.append((dict(k=k, stop=sl, target=tg), (ki, i, j), fn))
ALL += evaluate("D NQ intraday volatility breakout", "nq", [1, 2, 3], cases); print("D done", flush=True)
pd.DataFrame(ALL).to_csv("results/prop_tpsl.csv", index=False)
