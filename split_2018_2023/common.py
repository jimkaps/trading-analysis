"""Shared helpers for the 2018-22 (train) / 2023-26 (test) re-test of every strategy in the repo.

Every strategy produces a trade table with at least:
    time  : entry time (tz-aware UTC or naive date)  -> decides the period
    pnl   : net result of the trade in the strategy's own unit (% of notional, R, $ per 1 MNQ ...)
Periods are fixed before any test is run:
    TRAIN = 2018-01-01 .. 2022-12-31   (settings may be chosen here)
    TEST  = 2023-01-01 .. 2026-12-08   (never used for choosing; "unseen")
"""
import numpy as np
import pandas as pd

TRAIN = ("2018-01-01", "2023-01-01")
TEST = ("2023-01-01", "2026-12-31")
TEST_YEARS = (pd.Timestamp("2026-12-08") - pd.Timestamp("2023-01-01")).days / 365.25
TRAIN_YEARS = 5.0


def _naive(t):
    t = pd.DatetimeIndex(t)
    return t.tz_convert(None) if t.tz is not None else t


def split(tr, period):
    t = _naive(tr["time"])
    m = (t >= period[0]) & (t < period[1])
    return tr[np.asarray(m)]


def stats(tr, years=None, unit_scale=1.0):
    """Summary of a trade table (pnl column). years = length of the period for per-year figures."""
    p = tr["pnl"].to_numpy(float) * unit_scale
    n = len(p)
    if n == 0:
        return dict(n=0, per_yr=0, win=np.nan, avg=np.nan, t=np.nan, total=0.0, yr_avg=0.0,
                    dd=0.0, pf=np.nan, yrs_pos="0/0")
    eq = np.cumsum(p)
    dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    dd = min(dd, 0.0)
    sd = p.std(ddof=1) if n > 1 else np.nan
    t = p.mean() / sd * np.sqrt(n) if n > 1 and sd > 0 else np.nan
    yrs = _naive(tr["time"]).year
    by = pd.Series(p, index=yrs).groupby(level=0).sum()
    years = years or max(len(by), 1)
    gp, gl = p[p > 0].sum(), -p[p < 0].sum()
    return dict(n=n, per_yr=round(n / years, 1), win=round(100 * (p > 0).mean(), 1), avg=p.mean(),
                t=round(t, 2) if t == t else t, total=p.sum(), yr_avg=p.sum() / years, dd=dd,
                pf=round(gp / gl, 2) if gl > 0 else np.inf, yrs_pos=f"{(by > 0).sum()}/{len(by)}")


def both(tr, unit_scale=1.0):
    a = stats(split(tr, TRAIN), TRAIN_YEARS, unit_scale)
    b = stats(split(tr, TEST), TEST_YEARS, unit_scale)
    return a, b


def by_year(tr, unit_scale=1.0):
    return (tr.assign(y=_naive(tr["time"]).year).groupby("y")["pnl"].sum() * unit_scale)


def row(name, tr, unit, unit_scale=1.0, note=""):
    a, b = both(tr, unit_scale)
    r = {"strategy": name, "unit": unit}
    for k, s in (("train", a), ("test", b)):
        for f in ("n", "per_yr", "win", "avg", "t", "yr_avg", "dd", "yrs_pos"):
            r[f"{k}_{f}"] = s[f]
    r["note"] = note
    return r


def fmt_row(r, dec=3):
    def f(x, d=dec):
        return "nan" if x != x else (f"{x:.{d}f}" if isinstance(x, float) else str(x))
    return (f"{r['strategy']:<44} [{r['unit']}] TRAIN n={r['train_n']} avg={f(r['train_avg'])} t={f(r['train_t'],2)} "
            f"yr={f(r['train_yr_avg'],2)} dd={f(r['train_dd'],2)} yrs+={r['train_yrs_pos']} | TEST n={r['test_n']} "
            f"avg={f(r['test_avg'])} t={f(r['test_t'],2)} yr={f(r['test_yr_avg'],2)} dd={f(r['test_dd'],2)} "
            f"yrs+={r['test_yrs_pos']}")


def grid_report(res, key_cols, min_n_train=30, pick="t"):
    """res: DataFrame with one row per setting: key columns + train_t, train_avg, train_n, test_t, test_avg, test_n.
    Pick the setting with the best train t (min trades), report where it lands out of sample,
    plus the rank correlation train vs test over the whole grid."""
    ok = res[res.train_n >= min_n_train].copy()
    if ok.empty:
        return {}, ok
    ok = ok.sort_values(f"train_{pick}", ascending=False)
    best = ok.iloc[0]
    top10 = ok.head(10)
    rc = ok[["train_t", "test_t"]].rank().corr().iloc[0, 1]
    pct = (ok.test_t < best.test_t).mean() * 100
    out = dict(n_settings=len(res), n_eligible=len(ok),
               pick={c: best[c] for c in key_cols},
               pick_train_t=best.train_t, pick_train_avg=best.train_avg,
               pick_test_t=best.test_t, pick_test_avg=best.test_avg, pick_test_n=best.test_n,
               pick_test_pctile=round(pct, 0),
               top10_test_t_median=top10.test_t.median(), top10_test_avg_median=top10.test_avg.median(),
               grid_train_pos=round((ok.train_avg > 0).mean() * 100, 0),
               grid_test_pos=round((ok.test_avg > 0).mean() * 100, 0),
               grid_test_t_gt2=round((ok.test_t > 2).mean() * 100, 1),
               rank_corr=round(rc, 2))
    return out, ok


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x))
