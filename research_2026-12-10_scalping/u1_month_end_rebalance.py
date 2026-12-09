"""U1 (new idea). Month-end rebalancing flow on NQ.

Why it might work: pension and balanced funds (60/40 etc.) rebalance back to fixed weights at month end.
After a month where stocks beat bonds, they must SELL stocks into the last days / closing auctions;
after a month where bonds won, they must BUY.  That is forced, price-insensitive flow, the same kind of
reason IBS works (someone must trade regardless of price), and it is known in advance from public prices.
Nothing like it has been tested in this repo (turn-of-month long-only was, and failed as an IBS filler).

Rules fixed before running:
  R = month-to-date return of SPY minus TLT, from the last close of the previous month to the close of
      the decision day (Yahoo daily, adjusted closes).
  V1 (3-day hold): decide at the close of the 4th-from-last trading day; position = -sign(R) if |R| >= k;
      exit at the close of the last trading day.  k in {0, 2%, 4%}.
  V2 (closing hour): last trading day, enter 15:00 NY, exit 15:59, position = -sign(R as of the previous
      close) if |R| >= k.
  Instruments: Nasdaq-100 1-minute (Dukascopy) for Dec 2016 - Nov 2026 with MNQ costs (1.62 pts);
  extra untouched period for V1: QQQ daily 2003 - Nov 2016 (close to close, 0.02% cost).
  Benchmarks: (a) always long in the same window (removes the turn-of-month drift),
              (b) random sign, 2,000 draws.
"""
import numpy as np
import pandas as pd
import yfinance as yf
from lib import load_ny, NQ_COST_PTS, SPLIT

px = yf.download(["SPY", "TLT", "QQQ"], start="2002-07-01", end="2026-12-01", auto_adjust=True, progress=False)["Close"].dropna()
px.index = pd.DatetimeIndex(px.index).tz_localize(None)
mon = px.index.to_period("M")
prev_month_close = px.groupby(mon).last().shift(1)
rng = np.random.default_rng(3)


def mtd(day):
    base = prev_month_close.loc[day.to_period("M")]
    return (px.loc[day, "SPY"] / base["SPY"] - 1) - (px.loc[day, "TLT"] / base["TLT"] - 1)


def summarize(name, rows):
    df = pd.DataFrame(rows, columns=["date", "R", "move"])  # move = long return of the window (pts or %)
    df["date"] = pd.to_datetime(df.date)
    for k in (0.0, 0.02, 0.04):
        s = df[df.R.abs() >= k]
        side = -np.sign(s.R)
        net = side * s.move - COST
        lng = s.move - COST
        a, b = net[s.date < SPLIT], net[s.date >= SPLIT]
        t = lambda x: x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
        sims = np.array([(rng.choice([-1, 1], len(s)) * s.move).mean() - COST for _ in range(2000)])
        print(f"{name} k {k:.0%}: n {len(s):3d}  rule {net.mean():+7.3f} (t {t(net):+.1f}; A {a.mean():+.3f} n{len(a)}, "
              f"B {b.mean():+.3f} n{len(b)})  always-long {lng.mean():+7.3f}  beats {np.mean(sims < net.mean()):.0%} of random"
              f"  | long when bonds won {s.move[s.R < 0].mean():+.3f}, long when stocks won {s.move[s.R > 0].mean():+.3f}")


# ---- NQ 1-minute, Dec 2016 - Nov 2026
d = load_ny("nq_1m_2016.parquet")
d = d[d.index >= "2016-12-01"]
day = d.index.normalize().tz_localize(None)
tmin = d.index.hour * 60 + d.index.minute
c1559 = d.close[tmin == 959].groupby(day[tmin == 959]).last()
c1500 = d.open[tmin == 900].groupby(day[tmin == 900]).last()
tdays = px.index[(px.index >= "2016-12-01")]
last_days = pd.Series(tdays).groupby(tdays.to_period("M")).apply(list)
v1, v2 = [], []
for m, ds in last_days.items():
    if len(ds) < 5 or m == pd.Period("2026-12", "M"):
        continue
    dec, last = ds[-4], ds[-1]
    prev = ds[-2]
    if dec in c1559.index and last in c1559.index:
        v1.append((last, mtd(dec), c1559[last] - c1559[dec]))
    if last in c1500.index and last in c1559.index:
        v2.append((last, mtd(prev), c1559[last] - c1500[last]))
COST = NQ_COST_PTS
print("NQ points per trade, net of 1.62 pts (x $2 per MNQ). A = Dec 2016-2021, B = 2022-Nov 2026")
summarize("V1 3-day ", v1)
summarize("V2 15:00-16:00", v2)

# ---- QQQ daily, untouched period 2003 - Nov 2016 (V1 only), returns in %
COST = 0.02
q = []
tdays = px.index[(px.index >= "2002-09-01") & (px.index < "2016-12-01")]
for m, ds in pd.Series(tdays).groupby(tdays.to_period("M")).apply(list).items():
    if len(ds) < 5:
        continue
    q.append((ds[-1], mtd(ds[-4]), 100 * (px.loc[ds[-1], "QQQ"] / px.loc[ds[-4], "QQQ"] - 1)))
print("\nQQQ daily 2002-2016 (% per trade, 0.02% cost); A/B split not meaningful here, all are before 2017")
summarize("V1 QQQ 3-day", q)
