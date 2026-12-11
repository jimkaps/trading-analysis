"""Daily-bar strategies from the repo, split 2018-22 / 2023-26 (Yahoo daily bars).
A. Trend sleeves (ISA UCITS costs 0.17 % a side): T3 (1/3 each QQQ, TLT, GLD while its 12-month return > 0),
   T1 (QQQ above its 10-month average), T2 dual momentum (QQQ vs EFA 12-month, else TLT), buy & hold QQQ, 60/40.
B. IBS app rule at the 16:00 close on QQQ, SPY, IWM, DIA (the close version overstates ~25 %; CFD costs).
C. Ideas the repo rejected: turn of month, Halloween, weekday, VIX/VIX3M timing, 200-day filter, FOMC
   pre-drift (intraday NQ), pairs (QQQ/SPY, SPY/IWM, GLD/SLV), sector momentum / reversal,
   cross-market predictors of QQQ's next day (sign chosen on 2018-22, read on 2023-26)."""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "..")
from common import row, fmt_row, both, TRAIN, TEST, tstat
from news_dates import FOMC

def px(t, col="Adj Close"):
    return pd.read_parquet(f"data/d_{t}.parquet")[col]

def ohlc(t):
    return pd.read_parquet(f"data/d_{t}.parquet")

lines, rows = [], []
def say(s): lines.append(s); print(s, flush=True)

def perf(r, name, bench=None):
    """r: daily return series (fraction). Report per period: return/yr (sum), Sharpe, worst DD (compounded), exposure."""
    out = {}
    for lab, (a, b) in (("train", TRAIN), ("test", TEST)):
        x = r[(r.index >= a) & (r.index < b)].fillna(0)
        yrs = len(x) / 252
        eq = (1 + x).cumprod(); dd = (eq / eq.cummax() - 1).min()
        cagr = eq.iloc[-1] ** (1 / yrs) - 1
        sh = x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
        out[lab] = (cagr * 100, sh, dd * 100, (x != 0).mean() * 100)
    say(f"{name:<52} TRAIN cagr {out['train'][0]:6.1f}% sharpe {out['train'][1]:5.2f} DD {out['train'][2]:6.1f}% in-mkt {out['train'][3]:3.0f}% | "
        f"TEST cagr {out['test'][0]:6.1f}% sharpe {out['test'][1]:5.2f} DD {out['test'][2]:6.1f}% in-mkt {out['test'][3]:3.0f}%")
    rows.append(dict(strategy=name, train_cagr=out['train'][0], train_sharpe=out['train'][1], train_dd=out['train'][2],
                     test_cagr=out['test'][0], test_sharpe=out['test'][1], test_dd=out['test'][2]))
    return out

# ---------------- A. trend sleeves ----------------
P = pd.DataFrame({t: px(t) for t in ["QQQ", "TLT", "GLD", "EFA", "SPY"]}).dropna()
R = P.pct_change().fillna(0)
me = P.resample("ME").last()
def monthly_weights(w_me):
    """weights decided at month end, traded at the next close (so they apply from the second day of the month)."""
    w = w_me.reindex(P.index, method="ffill").shift(2).fillna(0)
    return w
def sleeve(w, cost=0.0017):
    turn = w.diff().abs().sum(axis=1).fillna(0)
    return (w * R[w.columns]).sum(axis=1) - turn * cost
mom12 = me / me.shift(12) - 1
w3 = (mom12[["QQQ", "TLT", "GLD"]] > 0).astype(float) / 3
r_t3 = sleeve(monthly_weights(w3))
w1 = pd.DataFrame({"QQQ": (me.QQQ > me.QQQ.rolling(10).mean()).astype(float)})
r_t1 = sleeve(monthly_weights(w1))
best = np.where(mom12.QQQ > mom12.EFA, "QQQ", "EFA")
w2 = pd.DataFrame(0.0, index=me.index, columns=["QQQ", "EFA", "TLT"])
for i, (d, b) in enumerate(zip(me.index, best)):
    if np.isnan(mom12.QQQ.iloc[i]): continue
    if mom12[b].iloc[i] > 0: w2.loc[d, b] = 1
    else: w2.loc[d, "TLT"] = 1
r_t2 = sleeve(monthly_weights(w2))
say("== A. Trend sleeves (ISA costs) ==")
perf(R.QQQ, "Buy & hold QQQ")
perf(0.6 * R.SPY + 0.4 * R.TLT, "60/40 SPY/TLT (daily rebalanced, no costs)")
perf(r_t3, "T3: 1/3 QQQ/TLT/GLD while 12m return > 0")
perf(r_t1, "T1: QQQ above 10-month average")
perf(r_t2, "T2: dual momentum QQQ/EFA else TLT")
for L in (6, 9, 12):
    for k in ([["QQQ", "TLT", "GLD"]]):
        m = me / me.shift(L) - 1
        perf(sleeve(monthly_weights((m[k] > 0).astype(float) / 3)), f"   T3 variant: {L}-month lookback")

# ---------------- B. IBS at the 16:00 close on four indices ----------------
say("== B. IBS app rule at the 16:00 close (overstates vs 15:50 by ~25 %), CFD costs ==")
def ibs_close(t):
    d = ohlc(t); c, h, l = d.Close, d.High, d.Low
    ibs = (c - l) / (h - l); ibs_p = ibs.shift()
    ch = c.diff(); au = ch.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); ad = (-ch).clip(lower=0).ewm(alpha=.5, adjust=False).mean()
    rsi = 100 - 100 / (1 + au / ad)
    sig = (((ibs < .3) & (ibs_p < .3)) | (ibs < .1) | (rsi < 10)) & (d.index.dayofweek != 4)
    out = []; pos = False
    for i in range(len(d)):
        if pos and not sig.iloc[i]:
            g = c.iloc[i] / e - 1; nights = (d.index[i] - t0).days
            out.append((t0, g - 0.0002 - 0.065 * nights / 365 - 0.005 * abs(g))); pos = False
        if not pos and sig.iloc[i]:
            pos = True; e = c.iloc[i]; t0 = d.index[i]
    return pd.DataFrame(out, columns=["time", "net"]).assign(pnl=lambda x: x.net * 100)
for t in ["QQQ", "SPY", "IWM", "DIA"]:
    tt = ibs_close(t); r = row(f"IBS app rule @16:00 {t}", tt, "%/trade"); rows.append(r); say(fmt_row(r))

# ---------------- C. rejected ideas ----------------
say("== C. Ideas the repo rejected (CFD-style costs 0.02 % a round trip, financing 6.5 %/yr while long) ==")
q = ohlc("QQQ"); qc = q.Close; qr = px("QQQ").pct_change()
fin = 0.065 / 252
def exposure_strat(mask, name, cost=0.0002):
    m = mask.astype(float).reindex(qr.index).fillna(0)
    held = m.shift(1).fillna(0)                      # decided at today's close, earns tomorrow
    r = held * (qr - fin) - m.diff().abs().fillna(0) * cost / 2
    return perf(r, name)
dom = pd.Series(qr.index.day, index=qr.index)
month = qr.index.to_period("M")
rank_from_end = pd.Series(1, index=qr.index).groupby(month).cumsum()[::-1].groupby(month[::-1]).cumcount()[::-1] if False else None
pos_in_month = pd.Series(np.arange(len(qr)), index=qr.index).groupby(month).rank()
n_in_month = pd.Series(1, index=qr.index).groupby(month).transform("sum")
tom = (pos_in_month >= n_in_month) | (pos_in_month <= 2)       # hold from the last close of the month to day 3
exposure_strat(tom, "Turn of month (last day -> day 3), QQQ")
exposure_strat(pd.Series(qr.index.month.isin([11, 12, 1, 2, 3, 4]), index=qr.index), "Halloween (hold Nov-Apr), QQQ")
for wd, nm in ((1, "Tue close->Wed close"), (2, "Wed close->Thu close")):
    exposure_strat(pd.Series(qr.index.dayofweek == wd, index=qr.index), f"Weekday: {nm}, QQQ")
v, v3 = px("VIX", "Close"), px("VIX3M", "Close")
exposure_strat((v / v3).reindex(qr.index) < 0.95, "VIX/VIX3M < 0.95 -> hold QQQ")
exposure_strat(qc > qc.rolling(200).mean(), "QQQ above 200-day average")
exposure_strat(pd.Series(True, index=qr.index), "Always long QQQ (CFD financing)")

# FOMC pre-drift on NQ 1-min: 14:00 NY day before -> 13:55 on the day
from nq_lib import load, matrices
days, O, H, L, C, _ = matrices(load("nq"))
F = list(FOMC) + ["2018-01-31", "2018-03-21", "2018-05-02", "2018-06-13", "2018-08-01", "2018-09-26", "2018-11-08",
                  "2018-12-19", "2019-01-30", "2019-03-20", "2019-05-01", "2019-06-19", "2019-07-31", "2019-09-18",
                  "2019-10-30", "2019-12-11"]
F = sorted(pd.to_datetime([f for f in F if f not in ("2020-03-03", "2020-03-15")]))
di = {d: i for i, d in enumerate(days)}
out = []
for f in F:
    if f not in di: continue
    i = di[f]; j = i - 1
    a = C[j, 14 * 60 - 1]; b = C[i, 13 * 60 + 54]
    if np.isnan(a) or np.isnan(b): continue
    g = b / a - 1; out.append((f, (g - 0.0002 - 0.065 / 365 - 0.005 * abs(g)) * 100))
tf = pd.DataFrame(out, columns=["time", "pnl"]); r = row("FOMC pre-drift (NQ 14:00 d-1 -> 13:55 d)", tf, "%/trade"); rows.append(r); say(fmt_row(r))

# pairs
def pairs(a, b, name):
    pa, pb = px(a), px(b); lr = np.log(pa / pb).dropna(); z = (lr - lr.rolling(20).mean()) / lr.rolling(20).std()
    ra, rb = pa.pct_change(), pb.pct_change(); pos = 0; days_in = 0; out = []
    for i in range(21, len(z) - 1):
        d = z.index[i]
        if pos == 0 and abs(z.iloc[i]) > 2:
            pos = -np.sign(z.iloc[i]); days_in = 0; acc = 0.0; t0 = d
        elif pos != 0:
            nd = z.index[i]
            acc += pos * (ra.loc[nd] - rb.loc[nd]) - 2 * 0.065 / 252 * 0 - 0.025 / 252 - (0.065 / 252)
            days_in += 1
            if abs(z.iloc[i]) < 0.5 or days_in >= 10:
                out.append((t0, (acc - 0.0004) * 100)); pos = 0
    t = pd.DataFrame(out, columns=["time", "pnl"]); r = row(f"Pairs {name} |z|>2 -> |z|<0.5 or 10d", t, "%/trade"); rows.append(r); say(fmt_row(r))
pairs("QQQ", "SPY", "QQQ/SPY"); pairs("SPY", "IWM", "SPY/IWM"); pairs("GLD", "SLV", "GLD/SLV")

# sector momentum / reversal (monthly, top/bottom 3 of 9 SPDR sectors), ISA costs
S = pd.DataFrame({t: px(t) for t in ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB"]}).dropna()
SR = S.pct_change().fillna(0); sme = S.resample("ME").last()
def sect(score, name, top=True):
    rk = score.rank(axis=1, ascending=not top)
    w = (rk <= 3).astype(float) / 3
    w = w.reindex(S.index, method="ffill").shift(2).fillna(0)
    r = (w * SR).sum(axis=1) - w.diff().abs().sum(axis=1).fillna(0) * 0.0017
    perf(r, name)
sect(sme.shift(1) / sme.shift(12) - 1, "Sector momentum: top 3 by 12-1 month return")
sect(sme / sme.shift(1) - 1, "Sector reversal: bottom 3 by last month", top=False)
perf(px("SPY").pct_change(), "Buy & hold SPY (benchmark)")

# cross-market: yesterday's return of X -> QQQ today, side chosen on train
say("== Cross-market predictors (sign of X's daily return -> trade QQQ next day, side fixed on 2018-22) ==")
X = {t: px(t, "Close") for t in ["TLT", "GLD", "SLV", "EFA", "EEM", "HYG", "SPY", "IWM", "XLE", "XLF", "VIX", "VIX3M"]}
qn = qr.shift(-1)
cnt = 0
for t, s in X.items():
    xr = s.pct_change().reindex(qr.index)
    sig = np.sign(xr)
    pnl = (sig * qn - 0.0002 - fin) * 100
    tr = pnl[(pnl.index >= TRAIN[0]) & (pnl.index < TRAIN[1])].dropna(); te = pnl[(pnl.index >= TEST[0])].dropna()
    side = 1 if tr.mean() > 0 else -1
    tr2 = (side * sig * qn - 0.0002 - fin)[tr.index] * 100; te2 = (side * sig * qn - 0.0002 - fin)[te.index] * 100
    say(f"  {t:<6} side {side:+d}: train avg {tr2.mean():.3f}%/day t {tstat(tr2):.2f} | test avg {te2.mean():.3f}%/day t {tstat(te2):.2f}")
    cnt += (tstat(te2) > 2)
say(f"  predictors with test t > 2: {cnt} of {len(X)}")
pd.DataFrame(rows).to_csv("results/daily_summary.csv", index=False)
open("results/daily_out.txt", "w").write("\n".join(lines) + "\n")
