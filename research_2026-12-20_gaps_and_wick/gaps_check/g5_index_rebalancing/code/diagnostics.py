"""Alignment / data-quality diagnostics (no new tests): which candidate became E, volume ratio at E, spot checks."""
import sys, pathlib, pickle
import numpy as np, pandas as pd
root = pathlib.Path(sys.argv[1])
sc = pd.read_csv(root / "results" / "events_scored.csv", parse_dates=["listed", "E"])
P = pickle.load(open(root / "data" / "prices.pkl", "rb"))
cal = P["SPY"].index
ok = sc[sc.status == "ok"].copy()
ok["E_is_listed"] = ok.E == ok.listed
def vr(r):
    px = P[r.ticker]; e = cal.get_loc(r.E)
    return px.at[r.E, "Volume"] / px.loc[cal[e-60]:cal[e-6], "Volume"].median()
ok["vol_ratio"] = ok.apply(vr, axis=1)
print(ok.groupby("test").agg(n=("ticker", "size"), E_is_listed=("E_is_listed", "mean"),
      vol_ratio_median=("vol_ratio", "median"), vol_ratio_p10=("vol_ratio", lambda x: x.quantile(.1))).round(2))
for t in ["TSLA", "PLTR", "SMCI", "NFLX", "DELL", "UBER", "ABNB"]:
    print(ok[(ok.ticker == t)][["test", "ticker", "listed", "E", "gross_bp", "vol_ratio"]].round(1).to_string(header=False))
missing = sc[sc.status == "missing_ticker"].groupby(["test", "period"]).ticker.apply(lambda s: ", ".join(sorted(set(s))[:12]))
print(missing.to_string())
