"""Which IBS method is best? The app rule against the textbook / published IBS rules, like for like.

Every variant: long only, Trading 212 US Tech 100 CFD costs (0.02% round trip, 6.5%/yr overnight fee per
calendar night, 0.5% FX on P&L), GBP 2,000 per trade, no compounding.

Two data sets:
  A. QQQ daily (Yahoo), decide and fill at the 16:00 close; train 2001-14 / test 2015-26 (as research/ibs_v2).
  B. Nasdaq-100 1-minute (Dukascopy, fetch_data.py), decide and fill at 15:50 New York like the app;
     2013-19 / 2020-26.

Rules are replayed by ibs-trader (kernel repo branch ccr-3c4dd6ba-sxhvbp, folder ibs-trader/), the same code
that runs live, whose app rule is checked against the Android app's test fixture.

Usage:
  pip install -e /path/to/android_kernel_samsung_crespo/ibs-trader
  python ibs_method_compare.py ndx_1m.parquet      # python fetch_data.py 2012-12-01 2026-11-30 ndx_1m.parquet
"""
import logging
import sys
import warnings
from dataclasses import replace

import pandas as pd

from ibs_trader.backtest import run_backtest
from ibs_trader.config import BacktestConfig, StrategyConfig
from ibs_trader.data import YahooData, decision_bars, load_minutes

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

APP = StrategyConfig()  # rule="app"
OFF = dict(double_ibs_below=0.0, single_ibs_below=0.0, rsi_below=0.0)  # every app-style trigger off
CLASSIC = StrategyConfig(rule="classic")

VARIANTS = {
    "App rule (current): 2xIBS<.3 | IBS<.1 | RSI2<10, no Fri": APP,
    "Old app rule: 2xIBS<.3 | IBS<.1 (no RSI, Fridays ok)": replace(APP, rsi_below=0.0, no_friday=False),
    "IBS<.2, sell next close": replace(APP, **{**OFF, "single_ibs_below": 0.2}, no_friday=False),
    "Textbook: IBS<.2, sell IBS>.8 or close>prev high": CLASSIC,
    "Textbook, sell only when IBS>.8": replace(CLASSIC, exit_on_close_above_prev_high=False),
    "Band rule: IBS<.3 & close<10d high-2.5x avg range, sell close>prev high":
        replace(CLASSIC, band_filter=True, entry_ibs_below=0.3, exit_ibs_above=1.0),
    "RSI(2)<10 alone, sell next close": replace(APP, **{**OFF, "rsi_below": 10.0}, no_friday=False),
}
B = BacktestConfig(start=None, exposure=2000.0)


def row(name, period, r):
    m, g = r.metrics, r.money
    dd = g["max_drawdown"]
    return {"variant": name, "period": period, "trades/yr": round(m["trades_per_year"], 1),
            "win %": round(m["win_rate"] * 100), "net/trade %": round(m["avg_trade"] * 100, 3),
            "t": round(m["t_stat"], 1), "£/yr": round(g["per_year_avg"]), "worst DD £": round(dd),
            "score": round(g["per_year_avg"] / -dd * 1000) if dd < 0 else None,
            "years +": g["years_positive"], "in market %": round(m["exposure"] * 100)}


def main():
    rows = []
    qqq = YahooData().daily_bars("QQQ", auto_adjust=False)
    for name, s in VARIANTS.items():
        for label, a, b in [("A QQQ close 2001-14", "2001-01-01", "2014-12-31"), ("A QQQ close 2015-26", "2015-01-01", None)]:
            rows.append(row(name, label, run_backtest(qqq, s, B, start=a, end=b)))
    if len(sys.argv) > 1:
        full, snap = decision_bars(load_minutes(sys.argv[1]), "XNYS", 10)
        for name, s in VARIANTS.items():
            for label, a, b in [("B NDX 15:50 2013-19", "2013-06-01", "2019-12-31"), ("B NDX 15:50 2020-26", "2020-01-01", None),
                                ("B NDX 15:50 2013-26", "2013-06-01", None)]:
                rows.append(row(name, label, run_backtest(full, s, B, start=a, end=b, snap=snap)))
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250, "display.max_colwidth", 80, "display.max_rows", 200)
    print("score = £ a year per £1,000 of worst drawdown (higher is better)\n")
    for period, g in df.groupby("period", sort=False):
        print(f"=== {period}")
        print(g.drop(columns="period").to_string(index=False))
        print()


if __name__ == "__main__":
    main()
