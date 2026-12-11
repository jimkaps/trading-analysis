"""Summarise results/prop_tpsl.csv: training pick and plateau pick per strategy x plan, their 2023-26 result,
and grid luck (best training result over the whole grid with random sides)."""
import ast, numpy as np, pandas as pd
R = pd.read_csv("results/prop_tpsl.csv"); R["ix"] = R.ix.apply(ast.literal_eval)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
out = []
for (st, plan), g in R.groupby(["strategy", "plan"]):
    real = g[g.run == "real"]
    tr = real[real.period == "train"].reset_index(drop=True); te = real[real.period == "test"].set_index(["params", "size"])
    ix = np.array(tr.ix.tolist()); plat = []
    for i, r in tr.iterrows():
        nb = (tr["size"] == r["size"]).to_numpy() & (np.abs(ix - ix[i]).max(1) <= 1); plat.append(np.nanmedian(tr.net_med[nb]))
    tr["plat"] = plat
    luck = g[(g.run != "real") & (g.period == "train")].groupby("run").net_med.max()
    for kind, col in (("best", "net_med"), ("plateau", "plat")):
        b = tr.loc[tr[col].idxmax()]; t = te.loc[(b.params, b["size"])]
        out.append(dict(strategy=st, plan=plan, pick=kind, params=b.params, size=b["size"], train=b.net_med, train_worst=b.net_worst,
                        test=t.net_med, test_worst=t.net_worst, test_payouts=t.payouts_yr, test_pct=(te.net_med < t.net_med).mean() * 100,
                        luck_best_train=luck.max(), luck_med=luck.median(), beats_luck=b.net_med > luck.max(),
                        test_share_pos=(te.net_med > 0).mean() * 100, test_best_any=te.net_med.max()))
S = pd.DataFrame(out); S.to_csv("results/prop_tpsl_summary.csv", index=False)
print(S.round(0).to_string(index=False))
