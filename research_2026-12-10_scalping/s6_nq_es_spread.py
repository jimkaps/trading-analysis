"""S6. NQ-ES relative-value scalp (intraday stat-arb on 1-minute bars).

Rules fixed before running (Dukascopy Nasdaq-100 and S&P 500 1-minute, Dec 2016 - Nov 2026, 10:00-15:55 NY):
  s = log(NQ) - b * log(ES), b = 60-day rolling beta of daily returns (known at the open).
  z = (s - mean of s over the last W bars) / std over the last W bars, W in {30, 60, 120}.
  When |z| >= z0 (z0 in 2, 2.5, 3), at the next bar's open sell the rich leg and buy the cheap leg
  (equal dollar risk scaled by b), exit when z crosses 0, after 30 minutes, or at 15:55.  9 settings.
Costs: MNQ 1.62 pts + MES 0.75 pts a round trip, converted to % of each leg (~0.02-0.03% for the pair).
Result is in % of the NQ leg's notional.
"""
import numpy as np
import pandas as pd
from numba import njit
from lib import load_ny, stats, NQ_COST_PTS, ES_COST_PTS

nq = load_ny("nq_1m_2016.parquet").close.rename("nq")
es = load_ny("es_1m_2016.parquet").close.rename("es")
m = pd.concat([nq, es], axis=1, join="inner")
m = m[m.index >= "2016-12-01"]
t = m.index.hour * 60 + m.index.minute
m = m[(t >= 600) & (t <= 955)]
day = m.index.normalize().tz_localize(None)
dly = m.groupby(day).last()
r = np.log(dly).diff()
beta = (r.nq.rolling(60).cov(r.es) / r.es.rolling(60).var()).shift(1)
m["b"] = beta.reindex(day).values
m = m.dropna()
day = m.index.normalize().tz_localize(None)
sess = pd.factorize(day)[0].astype(np.int64)
lnq, les = np.log(m.nq.values), np.log(m.es.values)
b = m.b.values
cost_pct = NQ_COST_PTS / m.nq.values + b * ES_COST_PTS / m.es.values  # pair round trip, in NQ-notional units


@njit(cache=True)
def sim(lnq, les, b, sess, W, z0, maxhold):
    n = len(lnq)
    s = lnq - b * les
    out_i = np.empty(n, np.int64); out_r = np.empty(n)
    k = 0; j = W
    while j < n - 1:
        if sess[j - W] != sess[j]:
            j += 1; continue
        win = s[j - W:j]
        mu = win.mean(); sd = win.std()
        if sd <= 0:
            j += 1; continue
        z = (s[j] - mu) / sd
        if abs(z) >= z0 and sess[j + 1] == sess[j]:
            side = -1.0 if z > 0 else 1.0  # side on the spread (long NQ / short b*ES when +1)
            e = j + 1
            x = e
            while x < n - 1 and sess[x + 1] == sess[e] and x - e < maxhold:
                zz = (s[x] - mu) / sd
                if (side < 0 and zz <= 0) or (side > 0 and zz >= 0):
                    break
                x += 1
            # P&L of the pair approximated in log terms, entry/exit at bar closes (signal at j, enter at e)
            out_i[k] = e
            out_r[k] = side * ((lnq[x] - lnq[e]) - b[e] * (les[x] - les[e]))
            k += 1
            j = x + 1
        else:
            j += 1
    return out_i[:k], out_r[:k]


rows = []
for W in (30, 60, 120):
    for z0 in (2.0, 2.5, 3.0):
        ii, rr = sim(lnq, les, b, sess, W, z0, 30)
        gross = 100 * rr
        net = gross - 100 * cost_pct[ii]
        dts = m.index[ii].tz_localize(None)
        st = stats(net, dts); st.update(W=W, z0=z0, gross_all=gross.mean(), trades_per_yr=len(ii) / 10)
        rows.append(st)
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print("NQ-ES spread fade, % of NQ notional per trade (net of both legs' costs)")
print(res[["W", "z0", "trades_per_yr", "gross_all", "n_A", "avg_A", "t_A", "n_B", "avg_B", "t_B", "years_pos"]].round(4).to_string(index=False))
res.to_csv("s6_nq_es_spread_results.csv", index=False)
