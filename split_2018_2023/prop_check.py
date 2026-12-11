"""Follow-up to prop_grid.py: random-side luck for ES ORB E, real-vs-random percentiles, and sensitivity to the
evaluation price ($88 coupon / $150 / $250) and to the payout floor-lock rule."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from dataclasses import replace
from prop_grid import orb_daily, run, Rules, matrices
from common import TRAIN, TEST
out = []
cfg = {"ORB E NQ 2 MNQ": ("nq", 2), "ORB E ES 4 MES": ("es", 4), "ORB E ES 6 MES": ("es", 6), "ORB E NQ 1 MNQ": ("nq", 1)}
for cost in (88, 150, 250):
    for lock in (True, False):
        rules = replace(Rules(), eval_cost=cost, lock_on_request=lock)
        for name, (mk, q) in cfg.items():
            cap = 600 * (q if mk == "nq" else q / 2)
            D = orb_daily(mk, q, cap)
            for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                out.append(dict(kind="real", name=name, cost=cost, lock=lock, period=lab, draw=-1, **run(D, s, e, rules, every=2)))
            nd = len(matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))[0])
            for dr in range(12 if (cost == 88 and lock) else 6):
                f = np.random.default_rng(100 + dr).choice([-1, 1], nd).astype(np.int64)
                Dr = orb_daily(mk, q, cap, force=f)
                for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                    out.append(dict(kind="random", name=name, cost=cost, lock=lock, period=lab, draw=dr, **run(Dr, s, e, rules, every=3)))
        print(cost, lock, flush=True)
R = pd.DataFrame(out); R.to_csv("results/prop_check.csv", index=False)
g = R.groupby(["name", "cost", "lock", "period"])
rows = []
for k, x in g:
    real = x[x.kind == "real"].net_med.iloc[0]; rnd = x[x.kind == "random"].net_med
    rows.append(dict(zip(["name", "cost", "lock", "period"], k), real=real, rand_med=rnd.median(), rand_max=rnd.max(), real_beats=(rnd < real).mean(),
                     real_worst=x[x.kind == "real"].net_worst.iloc[0], evals=x[x.kind == "real"].evals_yr.iloc[0], payouts=x[x.kind == "real"].payouts_yr.iloc[0]))
S = pd.DataFrame(rows); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print(S.round(2).to_string(index=False)); S.to_csv("results/prop_check_summary.csv", index=False)
