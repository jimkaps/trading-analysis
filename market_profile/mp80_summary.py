"""Summary tables for the 80% rule grid (mp80_grid.py output)."""
import numpy as np
import pandas as pd
from pathlib import Path

D = Path(__file__).resolve().parent
r = pd.read_csv(D / "mp80_grid_results.csv")
nu = pd.read_csv(D / "mp80_grid_null.csv")
h = pd.read_csv(D / "mp80_far_hit.csv")
pd.set_option("display.width", 250)
cols = ["prof", "trig", "dead", "tgt", "stop", "n_A", "pts_A", "t_A", "pts_B", "t_B", "pts_C", "t_C", "usd_yr_C"]


def survive(x, mn=100):
    x = x[x.n_A >= mn]
    s = x[x.t_A > 2]
    return dict(variants=len(x), best_tA=x.t_A.max(), tA_over_2=len(s),
                of_those_pos_B=int((s.pts_B > 0).sum()), of_those_pos_B_and_C=int(((s.pts_B > 0) & (s.pts_C > 0)).sum()),
                all_variants_pos_A_B_C=int(((x.pts_A > 0) & (x.pts_B > 0) & (x.pts_C > 0)).sum()),
                share_pos_A=(x.pts_A > 0).mean(), share_pos_C=(x.pts_C > 0).mean())


print("=== Real value areas vs fake value areas (luck control), variants with >= 100 trades in 2013-19 ===")
rows = []
for mk in r.mkt.unique():
    rows.append(dict(mkt=mk, kind="real", **survive(r[r.mkt == mk])))
    for dr in sorted(nu.draw.unique()):
        rows.append(dict(mkt=mk, kind=f"fake {dr}", **survive(nu[(nu.mkt == mk) & (nu.draw == dr)])))
print(pd.DataFrame(rows).round(2).to_string(index=False))

for mk in r.mkt.unique():
    x = r[(r.mkt == mk) & (r.n_A >= 100)]
    print(f"\n=== {mk}: top 8 by t in 2013-19 (chosen), then 2020-22 and 2023-26 ===")
    print(x.sort_values("t_A", ascending=False)[cols].head(8).round(2).to_string(index=False))
    print(f"--- {mk}: top 5 by t in 2023-26 only (what a recent backtest/video shows), and how they did before ---")
    print(x.sort_values("t_C", ascending=False)[cols].head(5).round(2).to_string(index=False))

print("\n=== Average points/trade over all variants, by component (A / B / C) ===")
for comp in ["trig", "tgt", "stop", "prof"]:
    print(r.groupby(["mkt", comp])[["pts_A", "pts_B", "pts_C"]].mean().unstack(0).round(2).to_string(), "\n")

print("=== How often price reaches the far side of the value area after the trigger (the '80%') ===")
hh = h[(h.tgt == "none") & (h.stop == "none") & (h.dead == "1h before close")]
print(hh.pivot_table(index=["mkt", "prof"], columns="trig", values="far_hit").round(2).to_string())
