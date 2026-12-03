"""Tables for FINDINGS: per-coin results, pick-on-2020-22 / check-on-2023-26, and baskets vs BTC alone."""
import numpy as np
import pandas as pd
from pathlib import Path

D = Path(__file__).resolve().parent
r = pd.read_csv(D / "alt_results.csv")
t = pd.read_parquet(D / "alt_trades.parquet")
pd.set_option("display.width", 250)
SPLIT = pd.Timestamp("2023-01-01")


def curve(tt, per_coin_weight):
    d = tt.groupby(tt.tx.dt.floor("D")).pct_eq.sum() * per_coin_weight
    d = d.reindex(pd.date_range(d.index.min(), d.index.max()), fill_value=0)
    eq = d.cumsum()
    yrs = len(d) / 365.25
    dd = (eq.cummax().clip(lower=0) - eq).max()
    return d.sum() / yrs, dd


for strat in ["SFP+VOL", "BB60", "SFP+VOL btc-filter"]:
    w = r[r.strategy == strat].pivot(index="coin", columns="period",
                                     values=["n", "R", "t", "rand_R", "eq_yr", "dd", "yrs_pos"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    cols = [c for c in ["n_train", "R_train", "t_train", "rand_R_train", "n_test", "R_test", "t_test",
                        "rand_R_test", "eq_yr_test", "dd_test", "yrs_pos_test"] if c in w]
    w = w[cols].sort_values("R_test", ascending=False)
    print(f"\n=== {strat} (R per trade after fees, slippage, funding; test = 2023 - Oct 2026) ===")
    print(w.round(3).to_string())
    if strat.endswith("filter"):
        continue
    # pick on train only: t > 1.5 and beat random entries
    tr = r[(r.strategy == strat) & (r.period == "train")]
    pick = tr[(tr.t > 1.5) & (tr.R > tr.rand_R) & (tr.n >= 50)].coin.tolist()
    alts = [c for c in tr[tr.n >= 50].coin if c != "BTC"]
    te = t[(t.strategy == strat) & (t.t >= SPLIT)]
    print(f"picked on 2020-22: {pick}")
    for name, coins in [("BTC alone", ["BTC"]), ("picked coins", pick),
                        ("all coins with 2020-22 history", alts + ["BTC"]),
                        ("picked, without BTC", [c for c in pick if c != "BTC"])]:
        if not coins:
            continue
        x = te[te.coin.isin(coins)]
        yr, dd = curve(x, 1 / len(coins))
        print(f"  2023-26 {name:32s} coins={len(coins):2d} trades={len(x):5d} R={x.R.mean():.3f} "
              f"%/yr={yr:6.1f} worstDD={dd:5.1f}  ratio={yr / dd if dd else np.nan:.2f}")
    # correlation of monthly results with BTC
    m = te.groupby([te.coin, te.tx.dt.to_period("M")]).pct_eq.sum().unstack(0).fillna(0)
    if "BTC" in m:
        c = m.corr()["BTC"].drop("BTC")
        print(f"  monthly correlation with BTC's strategy: median {c.median():.2f}, range {c.min():.2f} to {c.max():.2f}")
