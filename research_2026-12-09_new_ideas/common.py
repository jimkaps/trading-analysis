"""Shared helpers for the 9 Dec 2026 new-ideas grid searches.

Method used by every script (written down before running):
  1. Every cell of the grid is run on the whole history with costs.
  2. Periods: IS (pick), OOS1 and OOS2 (check). The pick is the IS cell with the best t-stat
     among cells with enough trades. Its OOS numbers are the headline.
  3. Robustness: share of cells profitable in each period, the rank correlation of cell results
     IS vs OOS (does a good IS cell stay good?), and the mean OOS result of the top-10 IS cells.
  4. Luck: the whole grid is re-run on placebo data (script-specific: fake calendar anchor,
     shuffled signal, random coins, placebo hours). The real best-IS t is compared with the
     distribution of best-IS t on the placebos, and the real OOS result with placebo OOS results.
"""
import numpy as np
import pandas as pd


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return 0.0
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def trade_stats(r, periods, acc=10_000.0):
    """r: Series of net returns per trade (fraction of notional), indexed by exit time.
    Returns {label: dict}. £/yr assumes a fixed acc-sized position (not compounded)."""
    out = {}
    for lo, hi, lab in periods:
        x = r.loc[lo:hi].dropna()
        yrs = (pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365.25
        if len(x) == 0:
            out[lab] = dict(n=0, mean=np.nan, t=0.0, win=np.nan, per_yr=0.0, dd=0.0, yrs_up="0/0", pnl_yr=0.0)
            continue
        eq = (x * acc).cumsum()
        yearly = (x * acc).groupby(x.index.year).sum()
        out[lab] = dict(n=len(x), mean=x.mean(), t=tstat(x), win=(x > 0).mean(), per_yr=len(x) / yrs,
                        dd=float((eq - eq.cummax()).min()), yrs_up=f"{(yearly > 0).sum()}/{len(yearly)}",
                        pnl_yr=x.sum() * acc / yrs)
    return out


def daily_stats(p, periods, acc=10_000.0):
    """p: daily net return of the strategy (fraction of account). Compounded equity."""
    out = {}
    for lo, hi, lab in periods:
        x = p.loc[lo:hi].dropna()
        if len(x) < 20:
            out[lab] = dict(cagr=np.nan, sharpe=0.0, dd=np.nan, t=0.0, yrs_up="0/0")
            continue
        eq = (1 + x).cumprod()
        yrs = (x.index[-1] - x.index[0]).days / 365.25
        yearly = (1 + x).groupby(x.index.year).prod() - 1
        out[lab] = dict(cagr=eq.iloc[-1] ** (1 / yrs) - 1, sharpe=x.mean() / x.std() * np.sqrt(365) if x.std() else 0,
                        dd=float((eq / eq.cummax() - 1).min()), t=tstat(x), yrs_up=f"{(yearly > 0).sum()}/{len(yearly)}")
    return out


def summarise_grid(res, is_lab, oos_labs, key="t", min_n=None, n_col="n"):
    """res: DataFrame, one row per cell, columns like '<period>_<stat>'.
    Returns (best_row, robustness dict)."""
    ok = res if min_n is None else res[res[f"{is_lab}_{n_col}"] >= min_n]
    best = ok.sort_values(f"{is_lab}_{key}", ascending=False).iloc[0]
    top10 = ok.sort_values(f"{is_lab}_{key}", ascending=False).head(10)
    rob = {"cells": len(res), "cells_eligible": len(ok)}
    for lab in [is_lab] + oos_labs:
        col = f"{lab}_mean" if f"{lab}_mean" in ok else f"{lab}_cagr"
        rob[f"{lab}_share_positive"] = float((ok[col] > 0).mean())
    for lab in oos_labs:
        rob[f"rankcorr_IS_{lab}"] = float(ok[f"{is_lab}_{key}"].rank().corr(ok[f"{lab}_{key}"].rank()))
        rob[f"top10_{lab}_{key}_mean"] = float(top10[f"{lab}_{key}"].mean())
    return best, rob


def flatten(stats):
    return {f"{lab}_{k}": v for lab, d in stats.items() for k, v in d.items()}


def pct(x, d=3):
    return "nan" if pd.isna(x) else f"{x * 100:+.{d}f}%"
