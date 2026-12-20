"""POST-HOC, NOT GATED. Chosen after seeing results/paths.csv: S&P adds at scheduled quarterly rebalances
(E = 3rd Friday of Mar/Jun/Sep/Dec, so the announcement is >= 5 trading days earlier), long open E-4 -> close E-1
and open E-4 -> close E, minus SPY, 24 bp round trip. Reported only as a candidate for a future forward test."""
import sys, pathlib, pickle
import numpy as np, pandas as pd
root = pathlib.Path(sys.argv[1])
sc = pd.read_csv(root / "results" / "events_scored.csv", parse_dates=["listed", "E"])
P = pickle.load(open(root / "data" / "prices.pkl", "rb"))
cal = P["SPY"].index[P["SPY"].index <= "2026-12-07"]
ok = sc[(sc.test == "T1") & (sc.status == "ok")].copy()
q = ok[(ok.E.dt.month % 3 == 0) & (ok.E.dt.weekday == 4) & ok.E.dt.day.between(15, 21)].copy()
def r(t, e, end):
    px, b = P[t], P["SPY"]
    a, z = cal[e - 4], cal[e + end]
    if a not in px.index or z not in px.index: return np.nan
    return ((px.at[z, "Close"] / px.at[a, "Open"] - 1) - (b.at[z, "Close"] / b.at[a, "Open"] - 1)) * 1e4 - 24
rows = []
for name, end in (("openE-4_to_closeE-1", -1), ("openE-4_to_closeE", 0)):
    q[name] = [r(t, cal.get_loc(E), end) for t, E in zip(q.ticker, q.E)]
    for per in ["design", "validation"]:
        by = q[q.period == per].groupby("E")[name].mean().dropna()
        rows.append(dict(trade=name, period=per, n_events=int(q[q.period == per][name].notna().sum()), n_dates=len(by),
                         net_mean_bp=by.mean(), t_dates=by.mean() / (by.std(ddof=1) / np.sqrt(len(by)))))
out = pd.DataFrame(rows).round(2)
out.to_csv(root / "results" / "exploratory_posthoc.csv", index=False)
print(out)
