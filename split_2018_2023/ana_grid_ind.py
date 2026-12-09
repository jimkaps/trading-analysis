"""Analyse results/grid_ind_{mk}.csv: per market x timeframe x mode x family, the best-training pick, the plateau pick
(median training Sharpe over the setting and its grid neighbours), their test Sharpe and test percentile, rank correlation,
and a grid reality check (real best training Sharpe vs best training Sharpe of the same grid on time-shifted positions).
Also buy & hold Sharpe per period for comparison."""
import warnings; warnings.filterwarnings("ignore")
import ast, numpy as np, pandas as pd
from ind_suite import load_m, resample
from common import TRAIN, TEST

def bh(mk, tf):
    m = load_m(mk); b = resample(m, tf, mk); b = b[b.index >= "2017-01-01"]
    r = b.close.pct_change().fillna(0)
    idx = r.index.tz_convert(None) if r.index.tz is not None else r.index
    d = r.groupby(idx.normalize()).sum(); ann = 365 if mk == "btc" else 252
    out = []
    for mm in ((d.index >= TRAIN[0]) & (d.index < TRAIN[1]), d.index >= TEST[0]):
        x = d[mm]; out.append(x.mean() / x.std() * np.sqrt(ann))
    return out

def plateau(g):
    ix = np.array([ast.literal_eval(v) for v in g.ix]); s = g.train_sh.to_numpy(); out = np.empty(len(g))
    for i in range(len(g)):
        nb = (np.abs(ix - ix[i]).max(1) <= 1); out[i] = np.nanmedian(s[nb])
    return out

rows = []; BH = {}
for mk in ("nq", "es", "xau", "btc"):
    D = pd.read_csv(f"results/grid_ind_{mk}.csv")
    for tf in ("1h", "4h", "1D"): BH[(mk, tf)] = bh(mk, tf)
    for (tf, mode, fam), g in D.groupby(["tf", "mode", "family"]):
        g = g[g.trades >= 20].dropna(subset=["train_sh", "test_sh"]).reset_index(drop=True)
        if len(g) < 5: continue
        g["plat"] = plateau(g)
        nulls = np.array([[float(x) for x in v.split(",")] for v in g.null_train])   # configs x draws
        null_max = np.nanmax(nulls, axis=0)
        b = g.loc[g.train_sh.idxmax()]; p = g.loc[g.plat.idxmax()]
        pr = lambda v: (g.test_sh < v).mean() * 100
        rows.append(dict(mkt=mk, tf=tf, mode=mode, family=fam, n=len(g),
                         best_params=b.params, best_train=b.train_sh, best_test=b.test_sh, best_test_pct=pr(b.test_sh), best_test_ret=b.test_ret,
                         plat_params=p.params, plat_train=p.train_sh, plat_test=p.test_sh, plat_test_pct=pr(p.test_sh), plat_test_ret=p.test_ret,
                         top10_test_med=g.nlargest(10, "train_sh").test_sh.median(), rank_corr=g.train_sh.corr(g.test_sh, method="spearman"),
                         null_max_med=np.nanmedian(null_max), null_max_max=np.nanmax(null_max), beats_null=b.train_sh > np.nanmax(null_max),
                         bh_train=BH[(mk, tf)][0], bh_test=BH[(mk, tf)][1]))
R = pd.DataFrame(rows); R.to_csv("results/grid_ind_summary.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_colwidth", 40)
print("B&H Sharpe train/test:", {k: tuple(round(x, 2) for x in v) for k, v in BH.items()})
print("\nOverall:", len(R), "family groups")
print("rank corr median", R.rank_corr.median().round(2), "| best pick test pct median", R.best_test_pct.median().round(0), "| plateau pick test pct median", R.plat_test_pct.median().round(0))
print("best pick test Sharpe > 0:", (R.best_test > 0).mean().round(2), " plateau > 0:", (R.plat_test > 0).mean().round(2))
print("best pick beats grid null (train):", R.beats_null.mean().round(2))
lo = R[R["mode"] == "long-only"]
print("long-only best pick test Sharpe > B&H test:", (lo.best_test > lo.bh_test).mean().round(2), " plateau:", (lo.plat_test > lo.bh_test).mean().round(2))
ls = R[R["mode"] == "long-short"]
print("long-short best pick test Sharpe > B&H test:", (ls.best_test > ls.bh_test).mean().round(2))
print("\nBy market:"); print(R.groupby("mkt")[["rank_corr", "best_test_pct", "plat_test_pct", "best_test", "plat_test", "beats_null"]].median().round(2))
print("\nBy tf:"); print(R.groupby("tf")[["rank_corr", "best_test_pct", "plat_test_pct", "best_test", "plat_test", "beats_null"]].median().round(2))
print("\nBy family:"); print(R.groupby("family")[["rank_corr", "best_test_pct", "plat_test_pct", "best_test", "plat_test", "beats_null"]].median().round(2))
print("\nGroups beating the grid null AND plateau test Sharpe > B&H test AND > 0.5:")
w = R[R.beats_null & (R.plat_test > R.bh_test) & (R.plat_test > 0.5)]
print(w[["mkt", "tf", "mode", "family", "best_params", "best_train", "best_test", "plat_params", "plat_train", "plat_test", "null_max_max", "bh_test"]].round(2).to_string())
# overall best per market x tf x mode, all families pooled
print("\nPooled grid (all families) best pick per market x tf x mode:")
for mk in ("nq", "es", "xau", "btc"):
    D = pd.read_csv(f"results/grid_ind_{mk}.csv")
    for (tf, mode), g in D.groupby(["tf", "mode"]):
        g = g[g.trades >= 20].dropna(subset=["train_sh", "test_sh"])
        nulls = np.array([[float(x) for x in v.split(",")] for v in g.null_train]); nm = np.nanmax(nulls, axis=0)
        b = g.loc[g.train_sh.idxmax()]
        print(f"{mk} {tf} {mode:10s} {b.family:20s} {b.params:45s} train {b.train_sh:.2f} test {b.test_sh:.2f} pct {(g.test_sh < b.test_sh).mean()*100:.0f}"
              f" | null best train median {np.median(nm):.2f} max {nm.max():.2f} | top10 test med {g.nlargest(10,'train_sh').test_sh.median():.2f} | B&H {BH[(mk,tf)][1]:.2f} | rho {g.train_sh.corr(g.test_sh, method='spearman'):.2f}")
