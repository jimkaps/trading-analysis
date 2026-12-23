"""All 511 equal-money mixes of the 9 strategies: pick on 2023-24, check on 2025-26. Then money split by risk."""
import itertools, numpy as np, pandas as pd
from pots import P, w, ix
A, B = P[:"2024-12-31"], P["2025-01-01":]; wd = P.index.dayofweek < 5
k = list(P); cl = pd.Series(w["c"], ix).reindex(P.index) / 4; op = (cl.cummax().clip(lower=0) + pd.Series(w["o"], ix).reindex(P.index) / 4 - cl).clip(upper=0)      # open loss of the wick trades at the day's low
def st(X, W):
    s = X @ W / W.sum() * 1.0; o = op.reindex(X.index) * W[k.index("Wick catcher")] / W.sum(); q = s.cumsum(); dd = (q + o - q.cummax().clip(lower=0)).min(); m = s.resample("W").sum(); y = len(s) / 365.25
    return dict(pct=s.sum() / y / 10, dd=dd / 10, ratio=s.sum() / y / -dd, sharpe=m.mean() / m.std() * 52 ** .5)
rows = []
for n in range(1, 10):
    for c in itertools.combinations(range(9), n):
        W = np.zeros(9); W[list(c)] = 1; rows.append(dict(mix=" + ".join(k[i] for i in c), n=n, **{a + "_tr": b for a, b in st(A, W).items()}, **{a + "_te": b for a, b in st(B, W).items()}, **{a + "_all": b for a, b in st(P, W).items()}))
D = pd.DataFrame(rows); D.round(3).to_csv("mixes.csv", index=False); pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 95)
print("rank correlation 2023-24 vs 2025-26: Sharpe", round(D.sharpe_tr.rank().corr(D.sharpe_te.rank()), 2), " ratio", round(D.ratio_tr.rank().corr(D.ratio_te.rank()), 2))
sh = ["mix", "pct_tr", "sharpe_tr", "pct_te", "dd_te", "sharpe_te", "ratio_te"]
for r in ("sharpe", "ratio"):
    T = D.nlargest(10, r + "_tr"); print(f"\nbest 10 of 2023-24 by {r}; unseen percentile of each:", [int(D[r + "_te"].rank(pct=True)[i] * 100) for i in T.index]); print(T[sh].round(2).to_string(index=False))
print("\naverage by number of strategies"); print(D.groupby("n")[["pct_all", "dd_all", "sharpe_tr", "sharpe_te", "sharpe_all", "ratio_all"]].mean().round(2).to_string())
print("\nwhat adding each one does to a mix (average change)"); 
for i in k:
    has = D.mix.str.split(" + ", regex=False).apply(lambda z: i in z); print(f"{i:16}", {c: round(D[has][c].mean() - D[~has][c].mean(), 2) for c in ("sharpe_tr", "sharpe_te", "pct_all", "dd_all")})
iv = 1 / A.resample("W").sum().std().values; iv /= iv.sum(); H = {}
def mix(n, d): W = np.array([d.get(i, 0) for i in k], float); H[n] = dict(**{a + "_23-24": b for a, b in st(A, W).items()}, **{a + "_25-26": b for a, b in st(B, W).items()}, **{a + "_all": b for a, b in st(P, W).items()})
mix("Equal money, all 9", {i: 1 for i in k}); mix("Risk-weighted, all 9", dict(zip(k, iv))); mix("3 live", {"IBS": 1, "BTC SFP+VOL": 1, "ORB E": 1}); mix("IBS + BTC", {"IBS": 1, "BTC SFP+VOL": 1}); mix("IBS + BTC + T3", {"IBS": 1, "BTC SFP+VOL": 1, "T3 trend": 1})
mix("IBS + BTC + T3 + ORB", {"IBS": 1, "BTC SFP+VOL": 1, "T3 trend": 1, "ORB E": 1}); mix("IBS + BTC + wick", {"IBS": 1, "BTC SFP+VOL": 1, "Wick catcher": 1}); mix("IBS + BTC + ORB + wick", {"IBS": 1, "BTC SFP+VOL": 1, "ORB E": 1, "Wick catcher": 1}); mix("IBS + BTC + T3 + ORB + wick", {"IBS": 1, "BTC SFP+VOL": 1, "T3 trend": 1, "ORB E": 1, "Wick catcher": 1}); mix("...plus BB-B", {"IBS": 1, "BTC SFP+VOL": 1, "T3 trend": 1, "ORB E": 1, "Wick catcher": 1, "BTC BB-B": 1})
print("\nrisk weights", dict(zip(k, iv.round(2)))); print(pd.DataFrame(H).T.round(2).to_string())
five = ["IBS", "BTC SFP+VOL", "ORB E", "T3 trend", "Wick catcher"]; i = D.index[D.mix.str.split(" + ", regex=False).apply(lambda z: sorted(z) == sorted(five))][0]
print("\nfive-strategy mix: unseen percentile among 511", {c: int(D[c].rank(pct=True)[i] * 100) for c in ("sharpe_te", "ratio_te", "pct_te")}); s = P[five].sum(axis=1)
print("£ by year", s.groupby(s.index.year).sum().round().to_dict(), "total", round(s.sum()), "months up", (s.resample("MS").sum() > 0).sum(), "of 47, worst month", round(s.resample("MS").sum().min()))
for x in five: W = np.array([float(j in five and j != x) for j in k]); print("without", x, {a: round(b, 2) for a, b in st(P, W).items()})
