"""Daily-bar patterns on NQ, ES, gold (futures-style 18:00-18:00 NY days from 1-min data) and BTC (UTC days).
Split 2018-22 / 2023-26. Rules written before running. Costs a round trip: NQ/ES 0.012 %, gold 0.02 %, BTC 0.12 %
(+ 0.012 % funding a day held). Result: % a trade. Long-only rules are compared with buying every day (same hold).
Breakout entries use stop orders inside the next day; when the entry and the protective stop are both inside
that day's range the order is unknown, so it is counted as entered and stopped (worst case).
  NR7 / NR4 breakout : today's range is the narrowest of 7 (4) -> tomorrow buy-stop at the high, sell-stop at the
                       low (first touch), stop the other side, exit at the close (1 day) or after 5 days
  Inside-day breakout: today inside yesterday -> same orders
  Outside-day reversal: outside day closing in its bottom (top) quarter -> buy (sell) next open, exit close
  Volatility breakout (Larry Williams): buy-stop at open + k x yesterday's range, sell-stop at open - k x range,
                       exit at the close, k = 0.25 / 0.5 / 0.75
  5-day high / low close: close above the prior 5-day high -> long next day (momentum), or short (reversal)
  3 down days (Connors): three lower closes -> buy the close, exit after 1 / 5 days
  Turnaround Tuesday: Monday down -> long Tuesday (open to close)
  Candles: hammer, shooting star, bullish / bearish engulfing, doji -> trade next day open to close
           in the textbook direction"""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
from ind_suite import load_m, resample
from common import TRAIN, TEST, tstat

COST = {"nq": 0.00012, "es": 0.00012, "xau": 0.0002, "btc": 0.0012}
rows = []
def add(mk, name, t):
    t = t.dropna()
    tr = t[(t.index >= TRAIN[0]) & (t.index < TRAIN[1])]; te = t[t.index >= TEST[0]]
    rows.append(dict(mkt=mk, rule=name, train_n=len(tr), train_avg=tr.mean(), train_t=tstat(tr), test_n=len(te), test_avg=te.mean(), test_t=tstat(te)))

def run(mk):
    b = resample(load_m(mk), "1D", mk)
    if b.index.tz is not None: b.index = b.index.tz_localize(None)
    b = b[b.index >= "2017-01-01"]
    o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close")); n = len(b); idx = b.index
    cost = COST[mk] + (0.00012 if mk == "btc" else 0)
    rng = h - l
    def stop_break(setup, hold=1):
        res = np.full(n, np.nan)
        for i in np.where(setup)[0]:
            j = i + 1
            if j + hold - 1 >= n: continue
            H0, L0 = h[i], l[i]
            up = h[j] >= H0; dn = l[j] <= L0
            if up and dn:
                res[j] = -(H0 - L0) / H0 - cost; continue          # worst case: entered and stopped
            if not (up or dn): continue
            side = 1 if up else -1; e = max(o[j], H0) if up else min(o[j], L0); stop = L0 if up else H0
            x = c[j + hold - 1]
            for k in range(j + 1, j + hold):
                if (side == 1 and l[k] <= stop) or (side == -1 and h[k] >= stop): x = stop; break
            res[j] = side * (x / e - 1) - cost
        return pd.Series(res * 100, index=idx)
    nr7 = rng == pd.Series(rng).rolling(7).min().to_numpy(); nr4 = rng == pd.Series(rng).rolling(4).min().to_numpy()
    inside = (h < np.r_[np.nan, h[:-1]]) & (l > np.r_[np.nan, l[:-1]])
    for nm, s in (("NR7", nr7), ("NR4", nr4), ("Inside day", inside)):
        for hold in (1, 5):
            add(mk, f"{nm} breakout, hold {hold}d", stop_break(s, hold))
    outside = (h > np.r_[np.nan, h[:-1]]) & (l < np.r_[np.nan, l[:-1]])
    pos = (c - l) / rng
    nxt_oc = np.r_[(c[1:] / o[1:] - 1), np.nan]
    sig = np.where(outside & (pos < 0.25), 1, np.where(outside & (pos > 0.75), -1, 0))
    add(mk, "Outside-day reversal, next day", pd.Series(np.where(sig != 0, sig * nxt_oc - cost, np.nan) * 100, index=idx).shift(1))
    for k in (0.25, 0.5, 0.75):
        res = np.full(n, np.nan)
        for j in range(1, n):
            bu, bd = o[j] + k * rng[j - 1], o[j] - k * rng[j - 1]
            up, dn = h[j] >= bu, l[j] <= bd
            if up and dn: res[j] = -(bu - bd) / bu - cost
            elif up: res[j] = c[j] / bu - 1 - cost
            elif dn: res[j] = 1 - c[j] / bd - cost
        add(mk, f"Volatility breakout k={k}, exit close", pd.Series(res * 100, index=idx))
    hh5 = pd.Series(h).rolling(5).max().shift().to_numpy(); ll5 = pd.Series(l).rolling(5).min().shift().to_numpy()
    nxt_cc = np.r_[c[1:] / c[:-1] - 1, np.nan]
    s5 = np.where(c > hh5, 1, np.where(c < ll5, -1, 0))
    add(mk, "5-day breakout close -> follow 1d", pd.Series(np.where(s5 != 0, s5 * nxt_cc - cost, np.nan) * 100, index=idx).shift(1))
    add(mk, "5-day breakout close -> fade 1d", pd.Series(np.where(s5 != 0, -s5 * nxt_cc - cost, np.nan) * 100, index=idx).shift(1))
    d3 = (c < np.r_[np.nan, c[:-1]]) & (np.r_[np.nan, c[:-1]] < np.r_[np.nan, np.nan, c[:-2]]) & (np.r_[np.nan, np.nan, c[:-2]] < np.r_[np.nan, np.nan, np.nan, c[:-3]])
    for hold in (1, 5):
        fwd = np.r_[c[hold:] / c[:-hold] - 1, [np.nan] * hold]
        add(mk, f"3 down days -> buy, hold {hold}d", pd.Series(np.where(d3, fwd - cost - (0.00012 * hold if mk == 'btc' else 0), np.nan) * 100, index=idx).shift(1))
    if mk != "btc":
        mon_dn = (idx.dayofweek == 0) & (c < np.r_[np.nan, c[:-1]])
        add(mk, "Turnaround Tuesday (Mon down -> Tue O->C)", pd.Series(np.where(mon_dn, nxt_oc - cost, np.nan) * 100, index=idx).shift(1))
    body = np.abs(c - o); up_w = h - np.maximum(c, o); lo_w = np.minimum(c, o) - l
    po, pc_ = np.r_[np.nan, o[:-1]], np.r_[np.nan, c[:-1]]
    cand = {
        "Hammer -> long": (lo_w > 2 * body) & (up_w < body) & (rng > 0), "Shooting star -> short": (up_w > 2 * body) & (lo_w < body),
        "Bullish engulfing -> long": (c > o) & (pc_ < po) & (c >= po) & (o <= pc_),
        "Bearish engulfing -> short": (c < o) & (pc_ > po) & (c <= po) & (o >= pc_),
        "Doji -> fade prior day": body < 0.1 * rng}
    for nm, s in cand.items():
        side = 1 if "long" in nm else -1
        if nm.startswith("Doji"):
            side = -np.sign(c - pc_)
        add(mk, f"Candle: {nm}, next day O->C", pd.Series(np.where(s, side * nxt_oc - cost, np.nan) * 100, index=idx).shift(1))

for mk in ["nq", "es", "xau", "btc"]:
    run(mk); print(mk, "done", flush=True)
R = pd.DataFrame(rows); R.to_csv("results/dailies.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(R.round(3).to_string(index=False))
