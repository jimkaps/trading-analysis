"""IBS QQQ sized at 0.5x-3x of the CFD account (and the 4-index split for comparison), 2001-26.
Non-compounded, per GBP 10k. Usage: python ibs_sizing.py DATA_DIR"""
import sys
sys.argv = [sys.argv[0], sys.argv[1]]
import cfd_capital_sim as s
import pandas as pd
rows = []
for name, pnl in [("IBS QQQ", s.U["QQQ"]), ("IBS 4-index split", s.options["B-split  IBS on QQQ+SPY+IWM+DIA"])]:
    for k in [0.5, 1, 1.5, 2, 3]:
        p = pnl * s.ACC * k
        for lo, hi, lab in [("2001-01-01", "2026-12-31", "2001-26"), ("2015-01-01", "2026-12-31", "2015-26")]:
            st = s.stats(p, lo, hi)
            yearly = p.loc[lo:hi].groupby(p.loc[lo:hi].index.year).sum()
            rows.append(dict(rule=name, size=f"{k}x", period=lab, pct_yr=st["gbp_yr"] / s.ACC * 100,
                             worst_dd_pct=st["worst_dd"] / s.ACC * 100, worst_day_pct=st["worst_day"] / s.ACC * 100,
                             worst_year_pct=yearly.min() / s.ACC * 100, margin_pct=k * 5))
print(pd.DataFrame(rows).round(1).to_string(index=False))
