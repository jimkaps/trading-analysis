"""Do strategies that had NO edge become profitable with adaptive parameters? (7 Dec 2026)

Six families that failed as fixed rules in earlier research, each run through the same adaptive battery
(walk-forward re-optimisation x8, regime-switched parameters x2, equity-curve gate, family gates) and judged against
picking a random parameter set each quarter. Control: the BTC 1h breakout (a real edge) from btc_adaptive.py.

Families (costs per backtest standards):
 1 BTC 15m Bollinger fade          81 sets  len{20,50,100} x std{2,2.5,3} x stop{1,2,3}ATR x time{8,24,96} bars, 0.10% RT
 2 BTC 15m Bollinger breakout      81 sets  same grid, stop trails to middle band, 0.10% RT
 3 BTC ORB at every hour (15m)     96 sets  range start 00..23 UTC x length {1h,2h} x stop {0.5,1.0} x ADR, flat 8h after range, 0.10% RT
 4 BTC daily IBS                   96 sets  same grid as the QQQ IBS study, 0.10% RT (no funding)
 5 NQ 15m Bollinger fade           81 sets  as 1, cost 1.5 pt + $1.24 per MNQ round trip (as % of price)
 6 NQ New York-open ORB            54 sets  start {09:30,09:45,10:00} x length {5,15,30}m x stop {0.25,0.5,1.0}xADR x exit {12:00,15:55}
Usage: python noedge_adaptive.py
"""
import sys; sys.path.insert(0, "..")
import numpy as np, pandas as pd
import adaptive_lib as A
from orb_sweep import day_matrix
pd.set_option("display.width", 230); pd.set_option("display.max_columns", 30)
BTC_S, BTC_E = pd.Timestamp("2019-10-01"), pd.Timestamp("2026-11-01")
NQ_S, NQ_E = pd.Timestamp("2017-01-01"), pd.Timestamp("2026-12-01")
G = dict(lens=[20, 50, 100], ks=[2.0, 2.5, 3.0], sls=[1.0, 2.0, 3.0], tbs=[8, 24, 96])
summ = []

# ---------------- BTC 15m Bollinger fade / breakout
b15 = pd.read_parquet("data/btc_15m.parquet")
fee = np.full(len(b15), 0.10)
vt = A.vol_tag(b15.c.to_numpy(), 96 * 30, 96 * 365)
for mode, name in [(-1, "1 BTC 15m Bollinger fade"), (1, "2 BTC 15m Bollinger breakout")]:
    T, P = A.bb_gen_family(b15, mode, **G, fee_arr=fee); T["vol"] = vt[T.ei - 1]
    summ.append(A.battery(T, P, BTC_S, BTC_E, name, seed=1)[1])

# ---------------- BTC ORB at every hour (UTC day matrix of 15m bars -> use minute matrix with 15m steps)
loc = b15.copy(); loc.index = loc.index.tz_localize("UTC")
loc = loc.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
days, O, H, L, C = day_matrix(loc, "UTC")
cnt = np.sum(~np.isnan(H), axis=1)
with np.errstate(all="ignore"):
    dr = np.where(cnt > 80, np.nanmax(np.where(np.isnan(H), -np.inf, H), 1) - np.nanmin(np.where(np.isnan(L), np.inf, L), 1), np.nan)
adr = pd.Series(dr).shift(1).rolling(14, min_periods=10).mean().to_numpy()
# day matrices only span one UTC day: for late starts, join each day with the next day so the 8h hold can run past midnight
O2, H2, L2, C2 = (np.concatenate([X, np.vstack([X[1:], np.full((1, 1440), np.nan)])], axis=1) for X in (O, H, L, C))
dvol = A.vol_tag(pd.Series(np.nanmean(np.where(np.isnan(C), np.nan, C), 1)).ffill().to_numpy(), 30, 365)
rows, P = [], []
for hr in range(24):
    for ln in [60, 120]:
        for sl in [0.5, 1.0]:
            rs = hr * 60; o = A.orb_days(O2, H2, L2, C2, adr, rs, ln, sl, rs + ln + 480)
            ok = ~np.isnan(o[:, 0]); cid = len(P); P.append((hr, ln, sl))
            rows.append(pd.DataFrame({"combo": cid, "entry": days[ok] + pd.to_timedelta(o[ok, 1], "m"),
                                      "exit": days[ok] + pd.to_timedelta(o[ok, 2], "m"),
                                      "net": o[ok, 0] / o[ok, 3] * 100 - 0.10, "ei": np.where(ok)[0]}))
T = pd.concat(rows, ignore_index=True); T["vol"] = dvol[np.maximum(T.ei - 1, 0)]
summ.append(A.battery(T, P, BTC_S, BTC_E, "3 BTC ORB at every hour", seed=3)[1])

# ---------------- BTC daily IBS
b1 = pd.read_parquet("data/btc_1h.parquet")
bd = b1.resample("D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
bd.columns = ["Open", "High", "Low", "Close"]
T, P = A.ibs_family(bd, [.1, .15, .2, .25, .3, .35], [10, 20, 30, 100], ["all", "nofri"], ["next", "prevhigh"], 0.10)
T["vol"] = A.vol_tag(bd.Close.to_numpy(), 30, 365)[T.ei]
summ.append(A.battery(T, P, BTC_S, BTC_E, "4 BTC daily IBS", seed=4)[1])

# ---------------- NQ 15m Bollinger fade
nq = pd.read_parquet("data/ndx_1m.parquet")
n15 = nq.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
n15.columns = ["o", "h", "l", "c"]; n15.index = n15.index.tz_localize(None)
nfee = (1.5 + 0.62) / n15.o.to_numpy() * 100          # 1.5 pt slippage + $1.24 at $2/pt, as % of price
T, P = A.bb_gen_family(n15, -1, **G, fee_arr=nfee); T["vol"] = A.vol_tag(n15.c.to_numpy(), 92 * 30, 92 * 250)[T.ei - 1]
summ.append(A.battery(T, P, NQ_S, NQ_E, "5 NQ 15m Bollinger fade", seed=5)[1])

# ---------------- NQ New York ORB
days, O, H, L, C = day_matrix(nq, "America/New_York")
cnt = np.sum(~np.isnan(H), axis=1)
with np.errstate(all="ignore"):
    dr = np.where(cnt > 600, np.nanmax(np.where(np.isnan(H), -np.inf, H), 1) - np.nanmin(np.where(np.isnan(L), np.inf, L), 1), np.nan)
adr = pd.Series(dr).shift(1).rolling(14, min_periods=10).mean().to_numpy()
amed = pd.Series(adr).rolling(250, min_periods=120).median().to_numpy()
rows, P = [], []
for rs in [570, 585, 600]:
    for ln in [5, 15, 30]:
        for sl in [0.25, 0.5, 1.0]:
            for ex in [720, 955]:
                o = A.orb_days(O, H, L, C, adr, rs, ln, sl, ex); ok = ~np.isnan(o[:, 0]); cid = len(P); P.append((rs, ln, sl, ex))
                rows.append(pd.DataFrame({"combo": cid, "entry": days[ok] + pd.to_timedelta(o[ok, 1], "m"),
                                          "exit": days[ok] + pd.to_timedelta(o[ok, 2], "m"),
                                          "net": o[ok, 0] * 2 - 1.5 * 2 - 1.24, "ei": np.where(ok)[0]}))
T = pd.concat(rows, ignore_index=True)
T["vol"] = np.where(np.isnan(amed[T.ei]), "na", np.where(adr[T.ei] > amed[T.ei], "hi", "lo"))
summ.append(A.battery(T, P, NQ_S, NQ_E, "6 NQ New York ORB ($ per MNQ)", seed=6)[1])

# ---------------- control: BTC 1h breakout (real edge)
T, P = A.bb_family(b1, [15, 20, 30], [2.5, 3.0, 3.5], [1.0, 1.5, 2.0], [25, 50, 100], 0.10)
T["vol"] = A.vol_tag(b1.c.to_numpy(), 720, 8760)[T.ei - 1]
summ.append(A.battery(T, P, BTC_S, BTC_E, "control: BTC 1h breakout (real edge)", seed=7)[1])

S = pd.DataFrame(summ).set_index("family")
print("\n\n================ SUMMARY (Sharpe on the test period) ================")
print(S.round(2).to_string())
S.to_csv("noedge_adaptive_summary.csv")
