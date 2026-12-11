"""Analyse the level, fib, VWAP, 80 % rule and daily-pattern grids: per market x family the best-training pick (t, min trades),
the plateau pick, test result and percentile, rank correlation, and the grid luck control."""
import warnings; warnings.filterwarnings("ignore")
import ast, numpy as np, pandas as pd

def plateau(g, col="train_t"):
    ix = np.array([ast.literal_eval(v) if isinstance(v, str) else v for v in g.ix]); s = g[col].to_numpy(); out = np.empty(len(g))
    for i in range(len(g)): out[i] = np.nanmedian(s[np.abs(ix - ix[i]).max(1) <= 1])
    return out
def summarise(g, null_best, label, minn):
    g = g[g.train_n >= minn].dropna(subset=["train_t", "test_t"]).reset_index(drop=True)
    if len(g) < 5: return None
    g["plat"] = plateau(g); b = g.loc[g.train_t.idxmax()]; p = g.loc[g.plat.idxmax()]
    pr = lambda v: (g.test_t < v).mean() * 100
    return dict(**label, n=len(g), best=b.params, best_train_t=b.train_t, best_test_avg=b.test_avg, best_test_t=b.test_t, best_test_n=b.test_n, best_pct=pr(b.test_t),
                plat=p.params, plat_train_t=p.train_t, plat_test_avg=p.test_avg, plat_test_t=p.test_t, plat_pct=pr(p.test_t),
                top10_test_t=g.nlargest(10, "train_t").test_t.median(), rho=g.train_t.corr(g.test_t, method="spearman"),
                luck_best_train_t=null_best, beats_luck=b.train_t > null_best)
rows = []
for mk in ("nq", "es", "xau", "btc"):
    # levels: grid per level; luck = best training t of the same grid on fake levels (max over 3 draws)
    L = pd.read_csv(f"results/grid_levels_{mk}.csv")
    L["params"] = L["mode"] + " sl " + L.sl.astype(str) + " tg " + L.tg.fillna("none").astype(str) + " off " + L.off.astype(str) + " " + L.window
    L["ix"] = [str(ast.literal_eval(i) + (int(m == "break"), int(w == "morning"))) for i, m, w in zip(L.ix, L["mode"], L.window)]
    for lv, g in L.groupby("level"):
        fk = g[g.run != "real"]; fk = fk[fk.train_n >= 50]
        nb = fk.groupby("run").train_t.max().max()
        r = summarise(g[g.run == "real"], nb, dict(mkt=mk, kind="level", family=lv), 50)
        if r: rows.append(r)
    # pooled: all levels one grid
    real = L[L.run == "real"]; real = real[real.train_n >= 50]
    b = real.loc[real.train_t.idxmax()]
    nb = L[(L.run != "real") & (L.train_n >= 50)].groupby("run").train_t.max()
    print(f"{mk} levels pooled ({len(real)} settings): best {b.level} {b.params} train t {b.train_t:.2f} -> test {b.test_avg:.3f}% t {b.test_t:.2f} n {b.test_n};"
          f" fake-level best train t {nb.round(2).tolist()} ; rho {real.train_t.corr(real.test_t, method='spearman'):.2f};"
          f" settings test t>2: real {(real.test_t > 2).mean()*100:.1f}% fake {(L[(L.run!='real')&(L.train_n>=50)].test_t > 2).mean()*100:.1f}%")
    F = pd.read_csv(f"results/grid_fib_{mk}.csv")
    F["params"] = "fib " + F.fib.astype(str) + " " + F.dir + " sl " + F.sl.astype(str) + " tg " + F.tg.fillna("none").astype(str) + " " + F.window
    F["ix"] = [str(ast.literal_eval(i) + (int(w == "morning"),)) for i, w in zip(F.ix, F.window)]
    for dirn, g in F.groupby("dir"):
        r = summarise(g, np.nan, dict(mkt=mk, kind="fib", family=f"fib ({dirn})"), 50)
        if r: rows.append(r)
    # fib vs non-fib: are exact fib ratios better than their neighbours?
    F2 = F[F.train_n >= 50]
    isf = F2.fib.isin([0.236, 0.382, 0.5, 0.618, 0.786])
    print(f"{mk} fibs: median test t exact fibs {F2[isf].test_t.median():.2f} vs other ratios {F2[~isf].test_t.median():.2f};"
          f" median train t {F2[isf].train_t.median():.2f} vs {F2[~isf].train_t.median():.2f}")
    V = pd.read_csv(f"results/grid_vwap_{mk}.csv")
    for fam, g in V.groupby("family"):
        gg = g[g.train_n >= 50]
        nulls = np.array([[float(x) for x in v.split(",")] for v in gg.null_train]); nb = np.nanpercentile(np.nanmax(nulls, axis=0), 95)
        r = summarise(g, nb, dict(mkt=mk, kind="vwap", family=fam), 50)
        if r: rows.append(r)
    try:
        M = pd.read_csv(f"results/grid_80_{mk}.csv")
        M["params"] = "VA " + M.va.astype(str) + " " + M.trig + " " + M.deadline + " " + M.target + " " + M.stop
        nb = M[(M.run != "real") & (M.train_n >= 40)].groupby("run").train_t.max().max()
        r = summarise(M[M.run == "real"], nb, dict(mkt=mk, kind="80% rule", family="80% rule"), 40)
        if r: rows.append(r)
    except FileNotFoundError: pass
    D = pd.read_csv(f"results/grid_dailies_{mk}.csv")
    for fam, g in D.groupby("family"):
        gg = g[g.train_n >= 30]
        if len(gg) == 0: continue
        nulls = np.array([[float(x) for x in v.split(",")] for v in gg.null_train]); nb = np.nanpercentile(np.nanmax(nulls, axis=0), 95)
        r = summarise(g, nb, dict(mkt=mk, kind="daily", family=fam), 30)
        if r:
            if fam.startswith("N down"):
                bb = g.loc[g.params == r["best"]].iloc[0]; r["bench_test"] = bb.bench_test; r["bench_train"] = bb.bench_train
                pp = g.loc[g.params == r["plat"]].iloc[0]; r["plat_bench_test"] = pp.bench_test
            rows.append(r)
R = pd.DataFrame(rows); R.to_csv("results/grid_other_summary.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 46)
cols = ["mkt", "kind", "family", "n", "best", "best_train_t", "best_test_avg", "best_test_t", "best_pct", "plat_test_t", "plat_pct", "top10_test_t", "rho", "luck_best_train_t", "beats_luck"]
print(R[cols].round(2).to_string(index=False))
print("\nby kind:"); print(R.groupby("kind")[["rho", "best_pct", "plat_pct", "best_test_t", "plat_test_t", "top10_test_t"]].median().round(2))
print("share beating luck in training:", R.groupby("kind").beats_luck.mean().round(2).to_dict())
print("best pick test t > 2:", (R.best_test_t > 2).sum(), "of", len(R), "| plateau test t > 2:", (R.plat_test_t > 2).sum())
print(R[(R.best_test_t > 2) | (R.plat_test_t > 2)][["mkt", "kind", "family", "best", "best_train_t", "best_test_avg", "best_test_t", "plat", "plat_train_t", "plat_test_avg", "plat_test_t", "luck_best_train_t", "beats_luck"]].round(3).to_string(index=False))
dn = R[R.family.str.startswith("N down")]
print("\nN down days vs buying every day (same hold):"); print(dn[["mkt", "best", "best_test_avg", "bench_test", "plat", "plat_test_avg", "plat_bench_test"]].round(3).to_string(index=False))
