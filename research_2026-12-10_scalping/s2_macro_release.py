"""S2. Scalping the first minutes after US Tier 1 releases on NQ.

Dates: the repo's verified list (news_dates.py) covers Jan 2020 - Nov 2026 only; bls.gov could not be
reached from this session, so 2016-19 CPI/NFP dates are not used. Split: 2020-22 (A) / 2023-26 (B).
Rules fixed before running:
  Signal bar: the release minute (08:30 for CPI and NFP, 14:00 for FOMC). Direction = sign of that
  bar's close minus the 08:29 (13:59) close.
  Entry at the next bar's open (08:31 / 14:01), either WITH the move (continuation) or AGAINST it (fade).
  Exits: after 4, 14, 29 or 59 minutes (time exit, no stop), plus a stop variant: stop at the release
  bar's extreme on the far side (continuation) / 1 x release-bar range beyond entry (fade).
  Also a delayed fade: enter 15 minutes after the release against the 08:30-08:45 move, exit 09:29 / 14:59.
Costs: 1.62 points a round trip (MNQ, 2 ticks a side + fees); news-time slippage is probably worse.
Luck: random sign on the same bars (1,000 draws), reported as the share of draws that beat the rule.
"""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, "/home/user/trading-analysis")
from news_dates import CPI, NFP, FOMC  # noqa: E402
from lib import load_ny, run_trade, NQ_COST_PTS  # noqa: E402

d = load_ny("nq_1m_2016.parquet")
d = d[d.index >= "2020-01-01"]
hi, lo, op, cl = (d[c].values.astype(float) for c in ("high", "low", "open", "close"))
pos = pd.Series(np.arange(len(d)), index=d.index)
rng = np.random.default_rng(1)
SPLIT = pd.Timestamp("2023-01-01")


def bar(ts):
    ts = pd.Timestamp(ts, tz="America/New_York")
    return pos.get(ts, None)


def report(name, pnl, dates, gross_dir=None):
    pnl = np.array(pnl); dates = pd.DatetimeIndex(dates)
    a, b = pnl[dates < SPLIT], pnl[dates >= SPLIT]
    t = lambda x: x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
    luck = ""
    if gross_dir is not None:
        g = np.array(gross_dir)  # side-free move from entry to exit (for random-sign benchmark)
        sims = np.array([(g * rng.choice([-1, 1], len(g))).mean() - NQ_COST_PTS for _ in range(1000)])
        luck = f"  beats {np.mean(sims < pnl.mean()) * 100:.0f}% of random-sign draws"
    print(f"{name:42s} n {len(a):3d}/{len(b):3d}  A {a.mean():+7.2f} (t {t(a):+.1f})  B {b.mean():+7.2f} (t {t(b):+.1f})"
          f"  all {pnl.mean():+6.2f} pts = ${2 * pnl.sum():+,.0f}/MNQ{luck}")


for evname, dates, hh, mm in (("CPI", CPI, 8, 30), ("NFP", NFP, 8, 30), ("FOMC", FOMC, 14, 0),
                              ("CPI+NFP", CPI + NFP, 8, 30)):
    print(f"\n== {evname} ==")
    for mode in ("cont", "fade"):
        for hold in (4, 14, 29, 59):
            for use_stop in (False, True):
                pnl, dts, gd = [], [], []
                for ds in sorted(set(dates)):
                    i = bar(f"{ds} {hh:02d}:{mm:02d}")
                    p = bar(f"{ds} {hh:02d}:{mm - 1 if mm else 59:02d}") if mm else bar(f"{ds} {hh - 1:02d}:59")
                    if i is None or p is None or i + 1 + hold >= len(d):
                        continue
                    mv = cl[i] - cl[p]
                    if mv == 0:
                        continue
                    side = int(np.sign(mv)) * (1 if mode == "cont" else -1)
                    e = op[i + 1]
                    rngbar = hi[i] - lo[i]
                    stop = np.nan
                    if use_stop:
                        stop = (lo[i] if side == 1 else hi[i]) if mode == "cont" else e - side * rngbar
                    px, jx, why = run_trade(hi, lo, op, cl, i + 1, e, side, stop, np.nan, i + 1 + hold)
                    pnl.append(side * (px - e) - NQ_COST_PTS); dts.append(ds)
                    gd.append(side * (px - e))
                report(f"{mode} hold {hold + 1}m {'stop' if use_stop else 'nostop'}", pnl, dts, gd)
    # delayed fade of the first 15 minutes
    for ex in (59 if hh == 8 else 59,):
        pnl, dts, gd = [], [], []
        for ds in sorted(set(dates)):
            p = bar(f"{ds} {hh:02d}:{mm - 1 if mm else 59:02d}") if mm else bar(f"{ds} {hh - 1:02d}:59")
            i = bar(f"{ds} {hh:02d}:{mm + 15:02d}")
            if i is None or p is None:
                continue
            mv = cl[i - 1] - cl[p]
            side = -int(np.sign(mv))
            if side == 0:
                continue
            e = op[i]
            px = cl[min(i + 44, len(d) - 1)]
            pnl.append(side * (px - e) - NQ_COST_PTS); dts.append(ds); gd.append(side * (px - e))
        report("delayed fade (enter +15m, hold 45m)", pnl, dts, gd)
