"""MyFundedFutures (Builder, Pro, Rapid 50K) vs Lucid Flex 50K for ORB E, train 2018-22 / unseen 2023-26,
re-buying every failed evaluation and blown funded account. Uses the repo's multi-firm engine (../prop_firms.py:
plan rules read from the firms' sites 23 Nov 2026, per-minute drawdown checks, MFFU Rapid's intraday trailing
drawdown, Builder's $1,000 daily loss limit, the Tier 1 news rule on Rapid and Pro, buffers, payout gaps, splits).
Trades: ORB E (07:30-08:30 London range, stop orders, 1 x ATR14 stop, flat 15:55 NY) on NQ (MNQ: $2/pt,
1 pt + $1.24 a round trip) and ES (MES: $5/pt, 0.5 pt + $1.24; converted to the engine's MNQ units).
No daily take-profit in evaluations (unlike prop_grid.py), as in prop_firms.py.
Luck: the same trades with a random side (same entry moment, same stop distance), 10 draws.
News dates 2018-19 (not in news_dates.py) were added from the published BLS / Fed calendars from memory:
treat them as approximate. A run starts every month (random: every 3 months); net = payouts received - fees."""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
from numba import njit
sys.path.insert(0, "..")
import prop_firms as pf
import orb_sweep as osw
from common import TRAIN, TEST

pf.CPI = list(pf.CPI) + ["2018-01-12", "2018-02-14", "2018-03-13", "2018-04-11", "2018-05-10", "2018-06-12", "2018-07-12",
    "2018-08-10", "2018-09-13", "2018-10-11", "2018-11-14", "2018-12-12", "2019-01-11", "2019-02-13", "2019-03-12", "2019-04-10",
    "2019-05-10", "2019-06-12", "2019-07-11", "2019-08-13", "2019-09-12", "2019-10-10", "2019-11-13", "2019-12-11"]
pf.NFP = list(pf.NFP) + ["2018-01-05", "2018-02-02", "2018-03-09", "2018-04-06", "2018-05-04", "2018-06-01", "2018-07-06",
    "2018-08-03", "2018-09-07", "2018-10-05", "2018-11-02", "2018-12-07", "2019-01-04", "2019-02-01", "2019-03-08", "2019-04-05",
    "2019-05-03", "2019-06-07", "2019-07-05", "2019-08-02", "2019-09-06", "2019-10-04", "2019-11-01", "2019-12-06"]
pf.FOMC = list(pf.FOMC) + ["2018-01-31", "2018-03-21", "2018-05-02", "2018-06-13", "2018-08-01", "2018-09-26", "2018-11-08",
    "2018-12-19", "2019-01-30", "2019-03-20", "2019-05-01", "2019-06-19", "2019-07-31", "2019-09-18", "2019-10-30", "2019-12-11"]
MAXLEN = pf.MAXLEN

@njit
def paths_f(O, H, L, C, rs, re_, exm, cut, resume, stop, force):
    nd = O.shape[0]; fin = np.full(nd, np.nan)
    adv = np.zeros((nd, MAXLEN), dtype=np.float32); fav = np.zeros((nd, MAXLEN), dtype=np.float32); nlen = np.zeros(nd, dtype=np.int64)
    for d in range(nd):
        rh = -1e18; rl = 1e18; nbar = 0; nflat = 0
        for m in range(rs, re_):
            h = H[d, m]
            if h == h:
                nbar += 1
                if h > rh: rh = h
                if L[d, m] < rl: rl = L[d, m]
                if h == L[d, m]: nflat += 1
        sp = stop[d]
        if nbar < (re_ - rs) * 0.8 or nflat > nbar * 0.5 or rh <= rl or sp != sp: continue
        ex = exm[d]; c = cut[d]; side = 0; ent = -1; px = 0.0; tend = ex
        for seg in range(2):
            a0 = re_ if seg == 0 else resume[d]
            a1 = (c if c >= 0 else ex) if seg == 0 else ex
            if seg == 1 and c < 0: break
            for m in range(a0, a1):
                h = H[d, m]
                if h != h: continue
                o = O[d, m]; ua = h >= rh; db = L[d, m] <= rl
                if ua or db:
                    if o >= rh: side = 1; px = o
                    elif o <= rl: side = -1; px = o
                    elif ua and db:
                        if rh - o <= o - rl: side = 1; px = rh
                        else: side = -1; px = rl
                    elif ua: side = 1; px = rh
                    else: side = -1; px = rl
                    ent = m; tend = a1; break
            if ent >= 0: break
        if ent < 0: continue
        if force[d] != 0: side = force[d]
        res = np.nan; lastc = px; k = 0
        for m in range(ent, tend):
            h = H[d, m]
            if h != h: continue
            lo = L[d, m]; lastc = C[d, m]
            f = (h - px) if side == 1 else (px - lo); a = (lo - px) if side == 1 else (px - h)
            if a <= -sp:
                adv[d, k] = -sp; fav[d, k] = f; k += 1; res = -sp; break
            adv[d, k] = a; fav[d, k] = f; k += 1
            if k >= MAXLEN: break
        if res != res: res = (lastc - px) * side
        fin[d] = res; nlen[d] = k
    return fin, adv, fav, nlen

def build(mk):
    df = pd.read_parquet(f"data/{mk}_1m.parquet"); df = df[df.index >= "2017-09-01"]
    days, O, H, L, C = osw.day_matrix(df, "Europe/London")
    wk = days.day_of_week < 5; days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    rng = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
    atr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    ny = pd.DatetimeIndex([pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55) for d in days]).tz_convert("Europe/London")
    exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    nocut = np.full(len(days), -1, dtype=np.int64); cut, res = pf.news_cut(days)
    cal = ((days - days[0]).days).to_numpy().astype(np.int64)
    return days, cal, (O, H, L, C, exm, nocut, cut, res, atr)

def make_paths(B, mk, force):
    O, H, L, C, exm, nocut, cut, res, atr = B
    out = []
    for cc, rr in ((nocut, nocut), (cut, res)):
        fin, adv, fav, nlen = paths_f(O, H, L, C, 450, 510, exm, cc, rr, atr, force)
        if mk == "es":      # 1 engine contract = 1 MES: points x 2.5 ($5 vs $2), extra cost $0.50 a contract = 0.25 engine pts
            fin = fin * 2.5 - 0.25; adv = adv * 2.5 - 0.25; fav = fav * 2.5
        out.append((fin, adv.astype(np.float32), fav.astype(np.float32), nlen))
    return out

PLANS = ["MFFU Builder 50K", "MFFU Pro 50K", "MFFU Rapid 50K", "Lucid Flex 50K"]
SIZES = {"nq": [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3)], "es": [(2, 2), (4, 2), (4, 4), (6, 4), (6, 6)]}
def run(days, cal, P2, plan, ne, nf, s, e, every):
    p = pf.PLANS[plan]; P = np.array([float(p[f]) for f in pf.FIELDS])
    fin, adv, fav, nlen = P2[1] if p["news"] else P2[0]
    sel = (days >= s) & (days < e); i0 = int(np.argmax(sel)); i1 = int(len(sel) - np.argmax(sel[::-1])); sl = slice(i0, i1)
    args = (fin[sl], adv[sl], fav[sl], nlen[sl], cal[sl]); n = i1 - i0
    finals, info = [], []
    for st in range(0, n - 252, every):
        curve, bought, passed, npay, paid, fbust, retired = pf.simulate(*args, st, ne, nf, P)
        yrs = (n - st) / 252; finals.append(curve[-1] / yrs); info.append((bought / yrs, npay / yrs, paid / yrs))
    f = np.array(finals); inf = np.median(np.array(info), axis=0)
    return dict(net_med=np.median(f), net_worst=f.min(), net_best=f.max(), pos_share=(f > 0).mean(), evals_yr=inf[0], payouts_yr=inf[1], recv_yr=inf[2])

rows = []
for mk in ("nq", "es"):
    days, cal, B = build(mk)
    real = make_paths(B, mk, np.zeros(len(days), np.int64))
    rnd = [make_paths(B, mk, np.random.default_rng(200 + i).choice([-1, 1], len(days)).astype(np.int64)) for i in range(10)]
    for plan in PLANS:
        for ne, nf in SIZES[mk]:
            for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                r = run(days, cal, real, plan, ne, nf, s, e, 21)
                rr = [run(days, cal, R_, plan, ne, nf, s, e, 63)["net_med"] for R_ in rnd]
                rows.append(dict(mkt=mk, plan=plan, size=f"{ne}/{nf}", period=lab, **r, rand_med=np.median(rr), rand_max=np.max(rr), beats_rand=np.mean(np.array(rr) < r["net_med"])))
                x = rows[-1]; print(f"{mk} {plan:17s} {ne}/{nf} {lab:5s} net/yr {x['net_med']:8.0f} worst {x['net_worst']:8.0f} pos {x['pos_share']:.2f} evals {x['evals_yr']:5.1f} payouts {x['payouts_yr']:4.1f} | random {x['rand_med']:7.0f} (max {x['rand_max']:6.0f}) beaten {x['beats_rand']:.1f}", flush=True)
pd.DataFrame(rows).to_csv("results/prop_mffu.csv", index=False)
