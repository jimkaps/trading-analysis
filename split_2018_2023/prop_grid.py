"""Which strategies make money at a prop firm, if blown accounts are re-bought? (Lucid Flex 50K rules, the repo's
simulator .claude/skills/trading-research/scripts/lucidflex_sim.py.) Split: choose on 2018-22, read 2023-26.
Candidates (intraday, flat the same day; IBS and the BTC bot are not allowed or not offered at futures prop firms):
  ORB E on NQ (MNQ), ES (MES), gold (MGC): London 07:30-08:30 range, stop orders, stop 1 x ADR, exit 15:55 NY
  ORB E NQ + ES in the same account
  Daily volatility breakout (grid-search lead): NQ k 0.8, ES k 0.6 (picked on 2018-22), stop orders at the
    futures-day open +/- k x yesterday's range, exit at the day's close
  Luck: ORB E NQ with a random side at the same entry time and the same stop (20 draws)
Each day's worst open-trade P&L is measured from 1-minute data (ORB) or the day's low/high (breakout,
conservative), so intraday breaches are counted. Evaluation: daily take-profit of $600 per MNQ-equivalent
(the consistency rule). Size: 1-3 MNQ-equivalent (2 MES = 1 MNQ-equivalent risk; gold 1 MGC). Costs a round
trip per contract: MNQ 1 pt + $1.24, MES 0.5 pt + $1.24, MGC $0.3 + $1.24. A run starts every month; net = money
received - evaluation fees, per year."""
import warnings; warnings.filterwarnings("ignore")
import sys, statistics
from datetime import date
import numpy as np, pandas as pd
from numba import njit
from nq_lib import matrices, adr, lon_min
from ind_suite import load_m, resample
from common import TRAIN, TEST
sys.path.insert(0, "../.claude/skills/trading-research/scripts")
from lucidflex_sim import Rules, simulate

@njit(cache=True)
def orb_mae(O, H, L, C, rs, re_, ex, sl, tp, force):
    nd = O.shape[0]; pts = np.full(nd, np.nan); mae = np.full(nd, np.nan)
    for d in range(nd):
        a, b, e = rs[d], re_[d], ex[d]
        if a < 0 or b > 1440 or e > 1440 or not (sl[d] > 0): continue
        rh = -1e18; rl = 1e18; nb = 0
        for m in range(a, b):
            if H[d, m] == H[d, m]: nb += 1; rh = max(rh, H[d, m]); rl = min(rl, L[d, m])
        if nb < (b - a) * 0.6 or rh <= rl: continue
        side = 0; px = 0.0; m0 = -1
        for m in range(b, e):
            if H[d, m] != H[d, m]: continue
            o = O[d, m]; up = H[d, m] >= rh; dn = L[d, m] <= rl
            if up or dn:
                if o >= rh: side = 1; px = o
                elif o <= rl: side = -1; px = o
                elif up and dn:
                    if rh - o <= o - rl: side = 1; px = rh
                    else: side = -1; px = rl
                elif up: side = 1; px = rh
                else: side = -1; px = rl
                m0 = m; break
        if side == 0: continue
        lvl = rh if side == 1 else rl
        if force[d] != 0 and force[d] != side:      # luck control: other side at the same moment, same stop distance
            side = force[d]; lvl = px
        stop = lvl - side * sl[d]; tgt = lvl + side * tp[d] if tp[d] == tp[d] else np.nan
        x = np.nan; last = px; worst = 0.0
        for m in range(m0, e):
            if H[d, m] != H[d, m]: continue
            last = C[d, m]
            adv = (L[d, m] - px) if side == 1 else (px - H[d, m])
            hs = (L[d, m] <= stop) if side == 1 else (H[d, m] >= stop)
            if hs:
                o = O[d, m]; x = (min(o, stop) if side == 1 else max(o, stop)) if m > m0 else stop
                worst = min(worst, side * (x - px)); break
            worst = min(worst, adv)
            if tgt == tgt and ((H[d, m] >= tgt) if side == 1 else (L[d, m] <= tgt)):
                o = O[d, m]; x = (max(o, tgt) if side == 1 else min(o, tgt)) if m > m0 else tgt; break
        if x != x: x = last
        pts[d] = side * (x - px); mae[d] = worst
    return pts, mae

SPEC = {"nq": (2.0, 1.0), "es": (5.0, 0.5), "xau": (10.0, 0.3)}     # $ a point per micro, slippage pts a round trip
COMM = 1.24
def orb_daily(mk, contracts, cap_usd, force=None):
    days, O, H, L, C, lon0 = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    n = len(days); a = adr(days, H, L)
    rs, re_ = lon_min(lon0, 730), lon_min(lon0, 830); ex = np.full(n, 955)
    sl = np.where(days.dayofweek.to_numpy() < 5, a, np.nan)
    mult, slip = SPEC[mk]; f = np.zeros(n, np.int64) if force is None else force
    out = {}
    for tag, cap in (("", None), ("_eval", cap_usd)):
        tp = np.full(n, np.nan) if cap is None else np.full(n, (cap / contracts + COMM) / mult + slip)
        pts, mae = orb_mae(O, H, L, C, rs, re_, ex, sl, tp, f)
        out["pnl" + tag] = ((pts - slip) * mult - COMM) * contracts
        out["low" + tag] = np.minimum((mae - slip) * mult * contracts - COMM * contracts, 0)
    D = pd.DataFrame(out, index=days).dropna()
    return D

def volbo_daily(mk, k, contracts, cap_usd):
    b = resample(load_m(mk), "1D", mk)
    if b.index.tz is not None: b.index = b.index.tz_localize(None)
    o, h, l, c = (b[x].to_numpy() for x in ("open", "high", "low", "close")); r = np.r_[np.nan, (h - l)[:-1]]
    mult, slip = SPEC[mk]
    bu, bd = o + k * r, o - k * r; up, dn = h >= bu, l <= bd
    pts = np.where(up & dn, -(bu - bd), np.where(up, c - bu, np.where(dn, bd - c, np.nan)))
    mae = np.where(up & dn, -(bu - bd), np.where(up, l - bu, np.where(dn, bd - h, np.nan)))   # day's extreme, conservative
    pnl = ((pts - slip) * mult - COMM) * contracts; low = np.minimum((np.minimum(mae, pts) - slip) * mult * contracts - COMM * contracts, 0)
    D = pd.DataFrame({"pnl": pnl, "low": low}, index=b.index).dropna()
    D["pnl_eval"] = np.minimum(D.pnl, cap_usd); D["low_eval"] = D.low
    return D

def run(D, s, e, rules, every=1):
    D = D[(D.index >= s) & (D.index < e)]
    rows = [(d.date(), r.pnl, min(r.low, 0.0), r.pnl_eval, min(r.low_eval, 0.0)) for d, r in D.iterrows()]
    first, last = rows[0][0], rows[-1][0]; y, m = first.year, first.month; res = []
    while date(y, m, 1) <= last:
        st = date(y, m, 1); sub = [r for r in rows if r[0] >= st]
        yrs = (sub[-1][0] - sub[0][0]).days / 365.25 if sub else 0
        if yrs >= 1.0:
            R = simulate(sub, rules); res.append((R.net / yrs, R.evals_bought / yrs, R.payouts / yrs, R.received / yrs, R.fees / yrs))
        m += every; y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    a = np.array(res)
    return dict(net_med=np.median(a[:, 0]), net_worst=a[:, 0].min(), net_best=a[:, 0].max(), lose_share=(a[:, 0] < 0).mean(),
                evals_yr=np.median(a[:, 1]), payouts_yr=np.median(a[:, 2]), recv_yr=np.median(a[:, 3]), fees_yr=np.median(a[:, 4]), starts=len(a))

if __name__ == "__main__":
    rules = Rules()
    S = {}
    for q in (1, 2, 3):
        cap = 600 * q
        S[("ORB E NQ", f"{q} MNQ")] = orb_daily("nq", q, cap)
        S[("ORB E ES", f"{2*q} MES")] = orb_daily("es", 2 * q, cap)
        S[("ORB E gold", f"{q} MGC")] = orb_daily("xau", q, cap)
        a_, b_ = orb_daily("nq", q, cap / 2 if q > 1 else cap), orb_daily("es", 2 * q, cap / 2 if q > 1 else cap)
        j = a_.join(b_, how="outer", lsuffix="_a", rsuffix="_b").fillna(0)
        S[("ORB E NQ + ES", f"{q} MNQ + {2*q} MES")] = pd.DataFrame({c: j[c + "_a"] + j[c + "_b"] for c in ("pnl", "low", "pnl_eval", "low_eval")})
        S[("Vol breakout NQ k0.8", f"{q} MNQ")] = volbo_daily("nq", 0.8, q, cap)
        S[("Vol breakout ES k0.6", f"{2*q} MES")] = volbo_daily("es", 0.6, 2 * q, cap)
    rows = []
    for (st, size), D in S.items():
        for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
            r = run(D, s, e, rules); rows.append(dict(strategy=st, size=size, period=lab, **r))
            print(st, size, lab, {k: round(v, 2) for k, v in r.items()}, flush=True)
    # luck: ORB E NQ with random sides, 20 draws, sizes 1-3
    days = matrices(pd.read_parquet("data/nq_1m.parquet"))[0]
    for q in (1, 2, 3):
        for dr in range(20):
            f = np.random.default_rng(100 + dr).choice([-1, 1], len(days)).astype(np.int64)
            D = orb_daily("nq", q, 600 * q, force=f)
            for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                r = run(D, s, e, rules, every=3); rows.append(dict(strategy="RANDOM side ORB NQ", size=f"{q} MNQ", period=lab, draw=dr, **r))
        print("random", q, flush=True)
    pd.DataFrame(rows).to_csv("results/prop_grid.csv", index=False)
