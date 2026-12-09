"""S3. Night-session (Asia hours) mean-reversion scalp on NQ.

Idea: from 20:00 to 02:00 New York the futures market is thin and moves are mostly noise, so stretches away
from the session's average price should snap back.  Earlier Bollinger fades were run across all hours; this
isolates the quiet session and anchors to the session average instead of a band.
Rules fixed before running (Dukascopy Nasdaq-100 1-minute, Dec 2016 - Nov 2026):
  Session average A_t = mean of 1-minute closes since 18:00 NY. ATR = mean 5-minute high-low range of the
  previous 5 nights' 20:00-02:00 session (known before the session).
  Signal on a 5-minute close between 20:00 and 01:30: close >= A + k*ATR -> short; <= A - k*ATR -> long.
  Entry at the next 1-minute open; target A (fixed at entry); stop at entry +/- k*ATR beyond;
  time exit 60 min or 02:00. One trade at a time. k in {2, 3, 4, 6}.  4 settings.
Costs: 1.62 points a round trip (MNQ). Luck: random entries at the same times with random side.
"""
import numpy as np
import pandas as pd
from lib import load_ny, run_trade, stats, NQ_COST_PTS

d = load_ny("nq_1m_2016.parquet")
d = d[d.index >= "2016-12-01"]
tmin = d.index.hour * 60 + d.index.minute
# session date = the date on which the night starts (18:00 onwards belongs to that night)
night = (d.index - pd.Timedelta(hours=18)).normalize().tz_localize(None)
in_s = (tmin >= 1080) | (tmin < 120)
d = d[in_s]; night = night[in_s]; tmin = tmin[in_s]
hi, lo, op, cl = (d[c].values.astype(float) for c in ("high", "low", "open", "close"))
avg = pd.Series(cl).groupby(night.values).expanding().mean().reset_index(level=0, drop=True).sort_index().values
# 5-minute ranges in 20:00-02:00 per night
core = (tmin >= 1200) | (tmin < 120)
f5 = pd.DataFrame({"h": hi, "l": lo, "night": night, "k5": (np.arange(len(d)) // 1)}, index=d.index)
r5 = d[core].resample("5min").agg({"high": "max", "low": "min"}).dropna()
r5n = (r5.index - pd.Timedelta(hours=18)).normalize().tz_localize(None)
atr_n = (r5.high - r5.low).groupby(r5n).mean().rolling(5).mean().shift(1)
atr = atr_n.reindex(night).values
# 5-minute closes: bars whose minute is 4 mod 5 (close of the 5-minute bucket)
is5 = (d.index.minute % 5 == 4) & (((tmin >= 1200) & (tmin < 1440)) | (tmin <= 90))
last_bar = pd.Series(np.arange(len(d))).groupby(night.values).transform("max").values
# exit at 02:00 = last bar of the session (sessions end 01:59)
rng = np.random.default_rng(7)
rows = []
for k in (2, 3, 4, 6):
    pnl, dts, rnd = [], [], []
    j = 0; busy_until = -1
    idx = np.where(is5 & ~np.isnan(atr))[0]
    for i in idx:
        if i <= busy_until or i + 1 > last_bar[i]:
            continue
        a = atr[i]
        dev = cl[i] - avg[i]
        if abs(dev) < k * a:
            continue
        side = -1 if dev > 0 else 1
        e = op[i + 1]
        stop = e - side * k * a
        tgt = avg[i]
        end = min(i + 61, last_bar[i])
        px, jx, why = run_trade(hi, lo, op, cl, i + 1, e, side, stop, tgt, end)
        pnl.append(side * (px - e) - NQ_COST_PTS); dts.append(night[i])
        # luck: same entry time, random side, same stop/target distances
        s2 = rng.choice([-1, 1])
        px2, _, _ = run_trade(hi, lo, op, cl, i + 1, e, s2, e - s2 * k * a, e + s2 * abs(tgt - e), end)
        rnd.append(s2 * (px2 - e) - NQ_COST_PTS)
        busy_until = jx
    st = stats(pnl, dts); st.update(k=k, random_avg=np.mean(rnd) if rnd else np.nan)
    rows.append(st)
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print("Night-session fade to session average, points/trade net (MNQ: x $2)")
print(res[["k", "n_A", "avg_A", "t_A", "n_B", "avg_B", "t_B", "years_pos", "total", "maxdd", "random_avg"]].round(2).to_string(index=False))
res.to_csv("s3_asia_fade_results.csv", index=False)
