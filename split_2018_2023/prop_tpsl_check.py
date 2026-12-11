"""Unseen-period luck check for the intraday volatility breakout (prop_tpsl.py strategy D) and the noise-band plateau pick:
the same settings with a random side each day (stops/targets re-applied), 20 draws, in 2023-26; and the whole D grid
on random sides in 2023-26 (3 draws) vs the real D grid."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, itertools
src = open("prop_tpsl.py").read(); exec(src[:src.index("ALL = []")].replace("cache=True", "cache=False"))
D = load("nq"); days = D["days"]
prior_rng = prev_valid(np.where(D["valid"], D["hi"] - D["lo"], np.nan))
def entries(k):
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
    E = np.array(ent); return E[:, 0].astype(np.int64), E[:, 1].astype(np.int64), E[:, 2], E[:, 3].astype(np.int64), E[:, 4]
EN = {k: entries(k) for k in (0.3, 0.5, 0.7)}
def run(k, sl, tg, q, plan, s, e, rng=None, every=21):
    d_, m_, e_, s_, adr_ = EN[k]
    side = s_ if rng is None else s_ * rng.choice([-1, 1], len(d_)).astype(np.int64)
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, side, sl * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    pnl, low, high = usd(g, lo, hi, np.ones(len(d_)), "nq", q)
    return sim(days[d_], pnl, low, high, plan, s, e, every)[0]
for plan, (k, sl, tg) in (("Lucid Flex 50K", (0.3, 0.15, 1.0)), ("MFFU Builder 50K", (0.3, 0.4, np.nan)), ("MFFU Builder 50K", (0.3, 0.15, np.nan))):
    real = run(k, sl, tg, 3, plan, *TEST); rr = [run(k, sl, tg, 3, plan, *TEST, np.random.default_rng(900 + i), 42) for i in range(20)]
    rt = [run(k, sl, tg, 3, plan, *TRAIN, np.random.default_rng(900 + i), 42) for i in range(20)]
    print(f"D {plan} k{k} stop {sl} tg {tg} 3 MNQ: test real {real:.0f} | random test median {np.median(rr):.0f}, 90th {np.percentile(rr,90):.0f}, max {np.max(rr):.0f}, beaten {np.mean(np.array(rr)<real):.2f} | random train median {np.median(rt):.0f}")
# whole grid, test: real vs random
for plan in ("Lucid Flex 50K", "MFFU Builder 50K"):
    re_, ra = [], []
    for k, sl, tg, q in itertools.product((0.3, 0.5, 0.7), (0.15, 0.25, 0.4), (0.5, 1.0, np.nan), (1, 2, 3)):
        re_.append(run(k, sl, tg, q, plan, *TEST, None, 42))
        ra += [run(k, sl, tg, q, plan, *TEST, np.random.default_rng(950 + i), 63) for i in range(3)]
    re_, ra = np.array(re_), np.array(ra)
    print(f"D grid {plan} 2023-26: real settings median {np.median(re_):.0f} (share > 0 {np.mean(re_>0):.2f}) vs random median {np.median(ra):.0f} (share > 0 {np.mean(ra>0):.2f})")
# own-account stats of the pick and overlap with ORB E
from common import tstat
d_, m_, e_, s_, adr_ = EN[0.3]
for sl, tg in ((0.15, 1.0), (0.15, np.nan)):
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, sl * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    pnl = pd.Series(usd(g, lo, hi, np.ones(len(d_)), "nq", 1)[0], index=days[d_])
    for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
        x = pnl[(pnl.index >= s) & (pnl.index < e)]; yrs = (x.index[-1] - x.index[0]).days / 365.25
        print(f"own account 1 MNQ, stop {sl} tg {tg} {lab}: {len(x)/yrs:.0f} trades/yr, win {np.mean(x>0):.2f}, ${x.mean():.1f}/trade (t {tstat(x):.2f}), ${x.sum()/yrs:,.0f}/yr, worst day ${x.min():.0f}, by year {x.groupby(x.index.year).sum().round(0).to_dict()}")
    E = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"]); E["day"] = pd.DatetimeIndex(E.time).tz_localize(None).normalize() if pd.DatetimeIndex(E.time).tz is not None else pd.DatetimeIndex(E.time).normalize()
    Ed = E.groupby("day").agg(dir=("dir", "first"), usd=("usd", "sum"))
    Dd = pd.DataFrame({"dir": s_, "usd": pnl.values}, index=days[d_])
    j = Dd.join(Ed, lsuffix="_vb", rsuffix="_e", how="inner")
    print(f"   overlap with ORB E: both trade on {len(j)} days; opposite direction {np.mean(j.dir_vb != j.dir_e):.2f}; daily P&L correlation {j.usd_vb.corr(j.usd_e):.2f}")
