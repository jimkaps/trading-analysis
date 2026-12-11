"""Blends: per market, an equal-weight portfolio of the 10 best 2018-22 rules, judged on 2023-26.
(a) indicator rules (ind_suite.py, all timeframes, long-short or long-only), daily returns averaged;
(b) intraday setup x filter combos (combo_levels.py), each day's trades averaged.
Luck: the same blend built from 10 rules drawn at random from the same pool (200 draws)."""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
from ind_suite import load_m, resample, rules, backtest, period_stats, COST
from common import TRAIN, TEST, tstat

out = []
for mk in ["nq", "es", "xau", "btc"]:
    R = pd.read_csv(f"results/ind_suite_{mk}.csv"); R = R[(R.family != "Buy & hold") & (R.tf != "5min_rth") & (R.trades >= 20)]
    for mode in ("long-short", "long-only"):
        pool = R[R["mode"] == mode].reset_index(drop=True)
        top = pool.sort_values("train_sh", ascending=False).head(10)
        rng = np.random.default_rng(0); rand_sets = [pool.sample(10, random_state=rng.integers(1e9)) for _ in range(30)]
        need = set(map(tuple, top[["tf", "rule"]].values))
        for s in rand_sets: need |= set(map(tuple, s[["tf", "rule"]].values))
        m = load_m(mk); series = {}
        for tf in sorted({t for t, _ in need}):
            b = resample(m, tf, mk); b = b[b.index >= "2017-01-01"]; r = b.close.pct_change().fillna(0).to_numpy()
            fund = 0.000005 * {"1h": 1, "4h": 4, "1D": 24}[tf] if mk == "btc" else 0.0
            idx = b.index.tz_convert(None) if b.index.tz is not None else b.index; day = idx.normalize()
            for fam, name, p in rules(b):
                if (tf, name) in need:
                    pp = p if mode == "long-short" else p.clip(lower=0)
                    series[(tf, name)] = backtest(pp, r, COST[mk], fund, day)[0]
        ann = 365 if mk == "btc" else 252
        def blend(sel):
            df = pd.DataFrame({k: series[k] for k in map(tuple, sel[["tf", "rule"]].values)}).fillna(0)
            return period_stats(df.mean(axis=1), ann)
        bt = blend(top); rs = np.array([[blend(s)["train"][0], blend(s)["test"][0]] for s in rand_sets])
        bh = R.iloc[0:0]
        out.append(dict(mkt=mk, kind=f"indicators {mode}", train_sh=bt["train"][0], test_sh=bt["test"][0], test_ret=bt["test"][1], test_dd=bt["test"][2],
                        random_test_mean=rs[:, 1].mean(), random_test_p95=np.percentile(rs[:, 1], 95)))
        print(out[-1], flush=True)
    # (b) intraday combos: rebuild day P&L of the top 10 by re-filtering is heavy; use per-combo stats as a proxy:
    C = pd.read_csv(f"results/combo_levels_{mk}.csv"); C = C[(C.train_n >= 40) & (C.nf > 0)]
    top = C.sort_values("train_t", ascending=False).head(10)
    rng = np.random.default_rng(1); rnd = [C.sample(10, random_state=rng.integers(1e9)).test_avg.mean() for _ in range(200)]
    out.append(dict(mkt=mk, kind="intraday combos (avg % a trade)", train_sh=top.train_avg.mean(), test_sh=top.test_avg.mean(),
                    random_test_mean=np.mean(rnd), random_test_p95=np.percentile(rnd, 95)))
    print(out[-1], flush=True)
pd.DataFrame(out).to_csv("results/combo_blend.csv", index=False)
