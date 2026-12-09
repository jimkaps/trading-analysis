"""U1-P at 15:50 New York on 1-minute index data (S&P 500 and Nasdaq-100, Dukascopy), Dec 2016 - Nov 2026.
Same paper rule and CFD costs as u1_ibs_overlap.py (signal from SPY/TLT previous close, thirds at the
6th/5th/4th-from-last 15:50, exit at the last day's 15:50). £ per year at £2,000 exposure."""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, "/home/user/trading-analysis/ibs-trader")
from ibs_trader.data import decision_bars  # noqa: E402
import u1_ibs_overlap as o  # noqa: E402  (re-uses u1_positions, pnl_series, score; runs its own report first)

print("\n\n######## U1-P at 15:50, by instrument ########")
for name, f in (("S&P 500 (US 500 CFD / SPY)", "es_1m_2016.parquet"), ("Nasdaq-100 (US Tech 100 / QQQ)", "nq_1m_2016.parquet")):
    m = pd.read_parquet("/home/user/trading-analysis/data/" + f)
    m.columns = [c.capitalize() for c in m.columns]
    full, snap = decision_bars(m)
    snap = snap[snap.index >= "2016-12-01"]
    dates = snap.index
    u1 = o.u1_positions(dates)
    p = o.pnl_series(u1, snap["Close"], dates)
    a, dd, sc = o.score(p)
    yr = p.groupby(p.index.year).sum()
    mm = p.groupby(p.index.to_period("M")).sum(); mm = mm[mm != 0]
    t = mm.mean() / mm.std(ddof=1) * np.sqrt(len(mm))
    print(f"{name}: £{a:+.0f}/yr at £2,000 ({100 * a / 2000:+.2f}%/yr), worst DD £{dd:+.0f}, score {sc:.0f}, month t {t:+.2f}, "
          f"years positive {(yr > 0).sum()}/{len(yr)}")
    print("   " + "  ".join(f"{y}:{v:+.0f}" for y, v in yr.items()))
