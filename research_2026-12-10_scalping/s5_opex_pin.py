"""S5. Options-expiry "pinning" scalp on NQ: on expiry afternoons, dealers hedging large open interest at
round strikes are said to pull the index toward the nearest big strike.

Rules fixed before running (Dukascopy Nasdaq-100 1-minute, Dec 2016 - Nov 2026):
  Days: monthly expiry = 3rd Friday (the Thursday before when the Friday is a market holiday is ignored).
  At 14:00 NY find the nearest multiple of 100 (strike level L). If the distance is at least 10% of the
  14-day ADR (enough room to cover costs), trade TOWARD L at the
  14:00 bar's close, target L, no stop, exit at 15:55.  Also a 50-point grid version.
  Benchmarks: the same rule on (a) all other days and (b) expiry days with a control level offset by 37.
Costs: 1.62 points a round trip (MNQ).
"""
import numpy as np
import pandas as pd
from lib import load_ny, run_trade, NQ_COST_PTS, SPLIT

d = load_ny("nq_1m_2016.parquet")
d = d[d.index >= "2016-12-01"]
hi, lo, op, cl = (d[c].values.astype(float) for c in ("high", "low", "open", "close"))
pos = pd.Series(np.arange(len(d)), index=d.index)
day = d.index.normalize().tz_localize(None)
rth = d[(d.index.hour * 60 + d.index.minute >= 570) & (d.index.hour * 60 + d.index.minute < 960)]
rday = rth.index.normalize().tz_localize(None)
adr = (rth.high.groupby(rday).max() - rth.low.groupby(rday).min()).rolling(14).mean().shift(1)
days = adr.dropna().index


def third_friday(ts):
    return ts.weekday() == 4 and 15 <= ts.day <= 21


def run(spacing, offset, select):
    pnl, dts = [], []
    for ds in days:
        if not select(ds):
            continue
        i = pos.get(pd.Timestamp(ds).tz_localize("America/New_York") + pd.Timedelta(hours=14))
        j = pos.get(pd.Timestamp(ds).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55))
        if i is None or j is None:
            continue
        p = cl[i]
        L = np.round((p - offset) / spacing) * spacing + offset
        if abs(p - L) < 0.10 * adr[ds]:
            continue
        side = 1 if L > p else -1
        px, jx, why = run_trade(hi, lo, op, cl, i + 1, p, side, np.nan, L, j)
        pnl.append(side * (px - p) - NQ_COST_PTS); dts.append(ds)
    pnl = np.array(pnl); dts = pd.DatetimeIndex(dts)
    a, b = pnl[dts < SPLIT], pnl[dts >= SPLIT]
    t = lambda x: x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
    return f"n {len(a):4d}/{len(b):4d}  A {a.mean():+6.2f} (t {t(a):+.1f})  B {b.mean():+6.2f} (t {t(b):+.1f})"


for sp in (100, 50):
    print(f"\nStrike grid {sp} points, points/trade net (14:00 -> 15:55)")
    print(" expiry days, strike level     ", run(sp, 0, third_friday))
    print(" expiry days, control level +37", run(sp, 37 if sp == 100 else 18, third_friday))
    print(" other Fridays, strike level   ", run(sp, 0, lambda x: x.weekday() == 4 and not third_friday(x)))
    print(" all other days, strike level  ", run(sp, 0, lambda x: not third_friday(x)))
