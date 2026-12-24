"""How bad could the suggested five get, and how should the money be split? £5,000, profits not reinvested, from daily results Jan 2023 - Nov 2026."""
import itertools, numpy as np, pandas as pd
from pots import P, w, ix
five = ["IBS", "BTC SFP+VOL", "ORB E", "T3 trend", "Wick catcher"]; short = ["IBS", "BTC", "ORB", "T3", "Wick"]; X = P[five].values; n = len(X)
cl = pd.Series(w["c"], ix).reindex(P.index) / 4; low = (cl.cummax().clip(lower=0) + pd.Series(w["o"], ix).reindex(P.index) / 4 - cl).clip(upper=0).values   # wick trades: open loss at the day's low
rng = np.random.default_rng(7)
def sims(W, days, N=10000, block=30, edge=1.0):
    """Random 30-day blocks (all strategies together, so crash days stay joint). edge 0.5 = take half the average profit away."""
    s = X @ W - (1 - edge) * (X @ W).mean(); o = low * W[4]; k = -(-days // block); i = (rng.integers(0, n, (N, k))[:, :, None] + np.arange(block)) % n; i = i.reshape(N, -1)[:, :days]
    q = s[i].cumsum(1); pk = np.maximum(np.maximum.accumulate(q, 1), 0); return q[:, -1], (q + o[i] - pk).min(1)
def show(nm, W, days, edge, **k):
    e, d = sims(W, days, edge=edge, **k); print(f"{nm:34} typical £{np.median(e):6.0f}  bad 1-in-20 £{np.percentile(e, 5):6.0f}  best 1-in-20 £{np.percentile(e, 95):6.0f}  losing {np.mean(e < 0):4.0%} | worst drop: typical £{np.median(d):5.0f}, 1-in-20 £{np.percentile(d, 5):5.0f}, 1-in-100 £{np.percentile(d, 1):5.0f}")
E1 = np.ones(5)
def st(W, a, b):
    s = pd.Series(X[a:b] @ W, P.index[a:b]); q = s.cumsum(); dd = (q + low[a:b] * W[4] - q.cummax().clip(lower=0)).min(); k = s.resample("W").sum(); return s.sum() / len(s) * 365.25, dd, k.mean() / k.std() * 52 ** .5
if __name__ == "__main__":
    for e in (1, .5, .25, 0): show(f"1 year, {e:.0%} of the backtest edge", E1, 365, e)
    for e in (1, .5, 0): show(f"3 years, {e:.0%} of the edge", E1, 1095, e)
    for b in (7, 60): show(f"1 year, half edge, {b}-day blocks", E1, 365, .5, block=b)
    show("without wick, 1 year, half edge", np.array([1, 1, 1, 1, 0.]), 365, .5)
    print("\nWorst single days (closed)"); s = P[five].sum(axis=1); print(P.loc[s.nsmallest(5).index, five].assign(total=s).round(0).to_string())
    c = pd.DataFrame({k: v for k, v in zip(short, X.T)}, P.index); print("own worst drop each", {k: round((c[k].cumsum() - c[k].cumsum().cummax().clip(lower=0)).min()) for k in short}, "wick with open trades", round(min(w["o"]) / 4))
    m = (P.index < "2025-01-01").sum(); G = [np.array(g, float) for g in itertools.product(range(11), repeat=5) if sum(g) == 10]; rows = []
    for g in G: W = g / 2; rows.append((*g, *st(W, 0, m), *st(W, m, n), *st(W, 0, n)))
    D = pd.DataFrame(rows, columns=short + [f"{a}_{b}" for b in ("tr", "te", "all") for a in ("yr", "dd", "sh")]); D["r_tr"], D["r_te"] = D.yr_tr / -D.dd_tr, D.yr_te / -D.dd_te
    print(f"\n{len(D)} splits of £5,000 in £500 steps. rank link 2023-24 -> 2025-26: smoothness {D.sh_tr.rank().corr(D.sh_te.rank()):.2f}, profit per drop {D.r_tr.rank().corr(D.r_te.rank()):.2f}, profit {D.yr_tr.rank().corr(D.yr_te.rank()):.2f}")
    V = pd.DataFrame(X[:m], P.index[:m]).resample("W").sum(); iv = 1 / V.std().values; od = np.array([-(c[k][:m].cumsum() - c[k][:m].cumsum().cummax().clip(lower=0)).min() for k in short]); od[4] = -min(w["o"][:m]) / 4
    F = {"Equal": E1, "Equal weekly swing": iv / iv.sum() * 5, "Equal worst drop": (1 / od) / (1 / od).sum() * 5, "Half in wick": np.array([1.125] * 4 + [.5]), "Quarter in wick": np.array([1.1875] * 4 + [.25]), "Double IBS": np.array([5 / 3, *[5 / 6] * 4]), "Double IBS, half wick": np.array([2, 1, 1, 1, .5]) * 5 / 5.5}
    for nm, key in (("Best 2023-24 smoothness", "sh_tr"), ("Best 2023-24 profit per drop", "r_tr"), ("Best 2023-24 profit", "yr_tr")): F[nm] = D.loc[D[key].idxmax(), short].values.astype(float) / 2
    T = []
    for k, W in F.items():
        a, b, z = st(W, 0, m), st(W, m, n), st(W, 0, n); T.append(dict(split=k, **{q: round(x * 1000) for q, x in zip(short, W)}, yr_23_24=a[0], yr_25_26=b[0], dd_23_24=a[1], dd_25_26=b[1], smooth_23_24=a[2], smooth_25_26=b[2], better_than_smooth=(D.sh_te < b[2]).mean() * 100, better_than_ratio=(D.r_te < b[0] / -b[1]).mean() * 100))
    pd.set_option("display.width", 250); T = pd.DataFrame(T); print(T.round(1).to_string(index=False)); T.round(2).to_csv("splits.csv", index=False)
