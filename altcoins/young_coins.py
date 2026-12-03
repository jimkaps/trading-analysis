"""Hypothesis check: does BB60 work on coins in their first 2 years after listing?
The 2023+ listings (PEPE, WIF, HYPE, ARB, TIA, SEI...) looked good, but were seen before forming the idea.
The honest check is the earlier cohort: coins listed on Binance futures mid-2020 to 2022, first 2 years."""
import numpy as np, pandas as pd
from pathlib import Path
D = Path(__file__).resolve().parent
t = pd.read_parquet(D / "alt_trades.parquet")
r = pd.read_csv(D / "alt_results.csv")
start = r.groupby("coin").start.first().pipe(pd.to_datetime)
listed = start[start > "2020-06-01"]          # before that the data start is not the listing date
rows = []
for strat in ["BB60", "SFP+VOL"]:
    for c, d0 in listed.items():
        x = t[(t.strategy == strat) & (t.coin == c) & (t.t < d0 + pd.Timedelta(days=730))]
        rows.append(dict(strategy=strat, coin=c, listed=d0.date(), cohort="2020-22" if d0 < pd.Timestamp("2023-01-01") else "2023-25",
                         n=len(x), R=x.R.mean()))
df = pd.DataFrame(rows)
print(df.sort_values(["strategy", "cohort", "R"]).round(3).to_string(index=False))
for (s, co), g in df.groupby(["strategy", "cohort"]):
    x = t[(t.strategy == s) & t.coin.isin(g.coin)]
    x = pd.concat([x[(x.coin == c) & (x.t < pd.Timestamp(d) + pd.Timedelta(days=730))] for c, d in zip(g.coin, g.listed)])
    print(f"{s:8s} cohort {co}: coins={len(g)} trades={len(x)} R={x.R.mean():.3f} t={x.R.mean()/x.R.std()*np.sqrt(len(x)):.2f} coins positive={int((g.R>0).sum())}/{len(g)}")
