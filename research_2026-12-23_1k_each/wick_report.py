import numpy as np, pandas as pd, os
from pots import R, H, P
pd.set_option("display.width", 220); d = pd.read_csv(H + "/results/wick_trades.csv"); d["y"] = d.year; d["q"] = pd.to_datetime(d.t, unit="s").dt.to_period("Q"); rng = np.random.default_rng(3)
def ct(x):
    m = x.net.mean(); u = (x.net - m).groupby(x.day).sum(); return m, m / ((u ** 2).sum() ** .5 / len(x))
for r, g in d.groupby("rule"):
    print("\n", r, "Binance, no cap, $1,000 a trade"); print(pd.DataFrame([dict(year=y, trades=len(x), crash_days=x.day.nunique(), avg_pct=x.net.mean() / 100, median_pct=x.net.median() / 100, win=round((x.net > 0).mean() * 100), t=ct(x)[1], profit=x.net.sum() / 10, best3days=x.groupby("day").net.sum().nlargest(3).sum() / 10, worst_open=x.mae.min()) for y, x in g.groupby("y")]).round(2).to_string(index=False))
    a, b = g[g.y.isin([2023, 2024])], g[g.y >= 2025]
    for nm, a, b in (("2023-24 vs 2025-26", a, b), ("2020-22 vs 2023-26", g[g.y <= 2022], g[g.y >= 2023])):
        def bs(x): z = x.groupby("day").net.agg(["sum", "size"]).values; i = rng.integers(0, len(z), (10000, len(z))); return z[i, 0].sum(1) / z[i, 1].sum(1)
        z = bs(b) - bs(a); print(f"{nm}: avg a trade {a.net.mean() / 100:.2f}% -> {b.net.mean() / 100:.2f}%, change 90% range {np.percentile(z, 5) / 100:.2f} to {np.percentile(z, 95) / 100:.2f}, chance it really fell {np.mean(z < 0):.0%}")
v = pd.read_csv(H + "/results/wick_vol.csv", index_col=0); print("\naverage coin's daily swing %, by year", v.mean(axis=1).round(1).to_dict())
o = pd.read_csv(R + "research_2026-12-20_gaps_and_wick/deep/wick_phase0/curve/trades.csv", parse_dates=["entry"]); print("\noriginal rule on Phemex"); print(o.groupby(o.entry.dt.year).net.agg(["size", "mean", "median"]).round(1).to_string())
q = P["Wick catcher"].resample("QS").sum().round(); print("\nmix, £ a quarter on £1,000", dict(zip(q.index.to_period("Q").astype(str), q.astype(int))))
print("trades per quarter since 2024:", d[d.y >= 2024].groupby(["rule", "q"]).size().unstack(0).fillna(0).astype(int).T.to_string())
