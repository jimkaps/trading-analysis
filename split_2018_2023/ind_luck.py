"""Luck control for the indicator suite: for each market x timeframe x family x mode, take the 2018-22 pick and
compare its 2023-26 Sharpe with 100 circular shifts of its own position series (same exposure and holding
lengths, timing destroyed) and with buy & hold. Usage: python ind_luck.py MKT"""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
from ind_suite import load_m, resample, rules, backtest, period_stats, COST

mk = sys.argv[1]
R = pd.read_csv(f"results/ind_suite_{mk}.csv")
m = load_m(mk); out = []
for tf, g in R[R.family != "Buy & hold"].groupby("tf"):
    b = resample(m, tf, mk); b = b[b.index >= "2017-01-01"]
    r = b.close.pct_change().fillna(0).to_numpy()
    hours = {"1h": 1, "4h": 4, "1D": 24, "5min_rth": 1 / 12}[tf]
    fund = 0.000005 * hours if mk == "btc" else 0.0
    idx = b.index.tz_convert(None) if b.index.tz is not None else b.index
    day = idx.normalize(); ann = 365 if mk == "btc" else 252; flat = None
    if tf == "5min_rth":
        mm = b.index.hour * 60 + b.index.minute; flat = np.asarray(mm >= 950)
        r = np.where(np.r_[True, day[1:] != day[:-1]], 0, r)
    bh = period_stats(pd.Series(r, index=day).groupby(level=0).sum(), ann)
    picks = g[g.trades >= 20].sort_values("train_sh", ascending=False).groupby(["family", "mode"]).head(1)
    want = {(p.family, p.rule, p["mode"]) for _, p in picks.iterrows()}
    for fam, name, p in rules(b):
        for mode in ("long-short", "long-only"):
            if (fam, name, mode) not in want: continue
            pp = (p if mode == "long-short" else p.clip(lower=0)).fillna(0).to_numpy()
            st = period_stats(backtest(pd.Series(pp), r, COST[mk], fund, day, flat)[0], ann)
            rng = np.random.default_rng(0); sh = []
            for k in range(100):
                off = rng.integers(len(pp) // 10, len(pp) * 9 // 10)
                s2 = period_stats(backtest(pd.Series(np.roll(pp, off)), r, COST[mk], fund, day, flat)[0], ann)
                sh.append((s2["train"][0], s2["test"][0]))
            sh = np.array(sh)
            fam_rows = g[(g.family == fam) & (g["mode"] == mode)]
            pct = (fam_rows.test_sh < st["test"][0]).mean() * 100
            out.append(dict(mkt=mk, tf=tf, family=fam, mode=mode, rule=name, train_sh=st["train"][0], test_sh=st["test"][0],
                            test_ret=st["test"][1], test_dd=st["test"][2], luck_train_p95=np.percentile(sh[:, 0], 95),
                            luck_test_p95=np.percentile(sh[:, 1], 95), luck_test_mean=sh[:, 1].mean(),
                            bh_train_sh=bh["train"][0], bh_test_sh=bh["test"][0], pick_test_pctile=pct))
    print(mk, tf, flush=True)
pd.DataFrame(out).to_csv(f"results/ind_luck_{mk}.csv", index=False)
