"""S4. BTC "CME gap fill": fade the weekend move when CME Bitcoin futures reopen.

CME BTC futures stop Friday 17:00 New York and reopen Sunday 18:00 New York (from Dec 2017). Spot trades
all weekend, so the "gap" is spot's weekend move. Folklore says the gap nearly always fills.
Rules fixed before running (Binance spot 1-minute, Dec 2017 - Nov 2026):
  P_fri = spot at Fri 17:00 NY, P_sun = spot at Sun 18:00 NY, gap g = P_sun / P_fri - 1.
  If |g| >= k (k in 0.5%, 1%, 2%, 3%): enter AGAINST the gap at Sun 18:00, target = P_fri (gap filled),
  stop = the gap extending by m x |g| further (m in 0.5, 1, 2), time exit after H hours (H in 24, 72, 119
  = Friday 17:00).  4 x 3 x 3 = 36 settings.
  Also: "fill rate" = share of weekends where price touched P_fri before the next Friday close, against a
  control level at the same distance on the other side (the mirror level).
Costs: 0.10% round trip (taker). A = Dec 2017-2021, B = 2022-Nov 2026.
"""
import numpy as np
import pandas as pd
from lib import DATA, run_trade, stats, BTC_COST

d = pd.read_parquet(DATA + "btc_1m_binance.parquet")
d.index = d.index.tz_convert("America/New_York")
d = d[d.index >= "2017-12-15"]
hi, lo, op, cl = (d[c].values.astype(float) for c in ("high", "low", "open", "close"))
pos = pd.Series(np.arange(len(d)), index=d.index)

fris = pd.date_range("2017-12-15", "2026-11-27", freq="W-FRI", tz="America/New_York")
ev = []
for f in fris:
    i_f = pos.get(f + pd.Timedelta(hours=17) - pd.Timedelta(minutes=1))
    i_s = pos.get(f + pd.Timedelta(days=2, hours=18))
    if i_f is None or i_s is None:
        continue
    ev.append((f, cl[i_f], i_s, op[i_s]))
print(f"{len(ev)} weekends")

# fill rate vs mirror level (within the next 119 hours)
fill, mirror, gaps = [], [], []
for f, pf, i_s, ps in ev:
    g = ps / pf - 1
    end = min(i_s + 119 * 60, len(d) - 1)
    hmax, lmin = hi[i_s:end].max(), lo[i_s:end].min()
    mir = ps + (ps - pf)
    if g > 0:
        fill.append(lmin <= pf); mirror.append(hmax >= mir)
    else:
        fill.append(hmax >= pf); mirror.append(lmin <= mir)
    gaps.append(g)
gaps = np.array(gaps); fill = np.array(fill); mirror = np.array(mirror)
for k in (0.0, 0.005, 0.01, 0.02, 0.03):
    m = np.abs(gaps) >= k
    print(f"|gap| >= {k:.1%}: n {m.sum():3d}  gap level touched {fill[m].mean():.0%}   mirror level touched {mirror[m].mean():.0%}")

rows = []
for k in (0.005, 0.01, 0.02, 0.03):
    for mlt in (0.5, 1.0, 2.0):
        for H in (24, 72, 119):
            pnl, dts = [], []
            for f, pf, i_s, ps in ev:
                g = ps / pf - 1
                if abs(g) < k:
                    continue
                side = -1 if g > 0 else 1
                stop = ps * (1 + np.sign(g) * mlt * abs(g))
                end = min(i_s + H * 60, len(d) - 1)
                px, jx, why = run_trade(hi, lo, op, cl, i_s, ps, side, stop, pf, end)
                pnl.append(100 * (side * (px / ps - 1) - BTC_COST)); dts.append(f.tz_localize(None))
            r = stats(pnl, dts); r.update(k=k, m=mlt, H=H); rows.append(r)
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print("\nFade the weekend gap, %/trade net (0.10% round trip):")
print(res[["k", "m", "H", "n_A", "avg_A", "t_A", "n_B", "avg_B", "t_B", "years_pos", "total"]].round(3).to_string(index=False))
print(f"\nSettings positive in A: {(res.avg_A > 0).sum()}/36, in B: {(res.avg_B > 0).sum()}/36, both: {((res.avg_A > 0) & (res.avg_B > 0)).sum()}/36")
res.to_csv("s4_btc_cme_gap_results.csv", index=False)
