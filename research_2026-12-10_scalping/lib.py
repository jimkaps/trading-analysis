"""Shared helpers for the 10 Dec 2026 scalping tests.

Periods: A = Dec 2016 - Dec 2021 (pick settings), B = Jan 2022 - Nov 2026 (check).
Fills: entries at a known price (limit level, stop level or next-bar open); when stop and target fall in
the same 1-minute bar, the stop counts first.
"""
import numpy as np
import pandas as pd
from numba import njit

DATA = "/home/user/trading-analysis/data/"
SPLIT = pd.Timestamp("2022-01-01")

# MNQ: 2 ticks slippage a side (0.5 pt) + $1.24 round trip ($2/pt) = 1.62 index points a round trip
NQ_COST_PTS = 1.62
# MES: 2 ticks a side (0.25 pt each) + $1.24 / $5 = 0.75 pt a round trip
ES_COST_PTS = 0.75
BTC_COST = 0.0010  # 0.10% round trip, taker
BTC_COST_MAKER = 0.0004


def load_ny(name):
    import os
    name = os.environ.get("NQ_OVERRIDE", name) if name.startswith("nq") else name
    d = pd.read_parquet(DATA + name)
    d.index = d.index.tz_convert("America/New_York")
    # Dukascopy pads closed hours with flat zero-volume candles; drop exact flat repeats
    flat = (d.high == d.low) & (d.close == d.close.shift()) & (d.volume == 0)
    return d[~flat]


@njit(cache=True)
def run_trade(hi, lo, op, cl, i0, entry, side, stop, target, last):
    """Simulate from bar i0 (entry bar, entry assumed inside it) to bar `last` inclusive.
    side +1 long / -1 short. stop/target are prices (nan = none). Returns (exit_price, exit_bar, reason)
    reason 0 time, 1 stop, 2 target. Bar i0 is checked for the stop only after entry (stop first)."""
    for j in range(i0, last + 1):
        if side == 1:
            if not np.isnan(stop) and lo[j] <= stop:
                px = stop if (j == i0 or op[j] > stop) else op[j]
                return px, j, 1
            if not np.isnan(target) and hi[j] >= target and j > i0:
                px = target if op[j] < target else op[j]
                return px, j, 2
        else:
            if not np.isnan(stop) and hi[j] >= stop:
                px = stop if (j == i0 or op[j] < stop) else op[j]
                return px, j, 1
            if not np.isnan(target) and lo[j] <= target and j > i0:
                px = target if op[j] > target else op[j]
                return px, j, 2
    return cl[last], last, 0


def stats(pnl, dates, label=""):
    """pnl: per-trade net result (any unit). Returns dict with A/B split."""
    pnl = np.asarray(pnl, float)
    dates = pd.DatetimeIndex(dates)
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    out = {"label": label, "n": len(pnl), "years_pos": "0/0", "maxdd": 0.0, "total": 0.0}
    for k, m in (("A", dates < SPLIT), ("B", dates >= SPLIT), ("all", np.ones(len(pnl), bool))):
        x = pnl[m]
        out[f"n_{k}"] = len(x)
        out[f"avg_{k}"] = x.mean() if len(x) else np.nan
        out[f"t_{k}"] = x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else np.nan
    if len(pnl):
        yr = pd.Series(pnl, index=dates).groupby(dates.year).sum()
        out["years_pos"] = f"{(yr > 0).sum()}/{len(yr)}"
        eq = np.cumsum(pnl)
        out["maxdd"] = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
        out["total"] = pnl.sum()
    return out


def yearly(pnl, dates):
    dates = pd.DatetimeIndex(dates)
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    return pd.Series(np.asarray(pnl, float), index=dates).groupby(dates.year).agg(["count", "sum", "mean"])
