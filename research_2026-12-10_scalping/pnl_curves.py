"""P&L curves of every strategy that has passed testing (10 Dec 2026), for the summary chart.

Each curve is in the strategy's own natural size, after costs:
  ORB preset E         1 MNQ, $ (futures_test.daily_pnl on Dukascopy Nasdaq-100 1-min, Dec 2016 - Nov 2026)
  IBS app rule         £2,000 a trade on the US Tech 100 CFD, decided and filled at 15:50 (ibs-trader)
  Month-end (U1)       £2,000 unit on the US 500 CFD, paper rule, 15:50 (u1_ibs_overlap)
  IBS + month-end      final combined rule (skip U1 shorts while IBS long), £2,000 a unit each
  T3 trend sleeve      £2,000 split 1/3 QQQ, TLT, GLD, each held while its 12-month return > 0, monthly,
                       ISA costs (0.15% FX + 0.02% a side on traded value)
  BTC SFP+VOL          TradingView backtest trades on PHEMEX:BTCUSDT.P 4h (sfp_vol_trades.csv), $10k account
  BTC BB-B + VOL       Pine twin on Binance 4h (research_2026-12-09_gaps), $1,000 start, Sep 2020 - Oct 2026
Writes pnl_curves.csv (daily cumulative P&L) and pnl_curves_stats.csv.
"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf

ROOT = "/home/user/trading-analysis/"
sys.path.insert(0, ROOT)
sys.path.insert(0, ROOT + "ibs-trader")
import futures_test  # noqa: E402
from ibs_trader.backtest import run_backtest  # noqa: E402
from ibs_trader.config import BacktestConfig, StrategyConfig  # noqa: E402
from ibs_trader.data import decision_bars  # noqa: E402
from u1_ibs_overlap import u1_positions, pnl_series  # noqa: E402

S = {}
e, _ = futures_test.daily_pnl(ROOT + "data/nq_1m_2016.parquet")
e.index = pd.DatetimeIndex(e.index).tz_localize(None)
S["ORB preset E"] = e[e.index >= "2016-12-01"]

snaps, fulls = {}, {}
for k, f in (("nq", "nq_1m_2016.parquet"), ("spx", "es_1m_2016.parquet")):
    m = pd.read_parquet(ROOT + "data/" + f)
    m.columns = [c.capitalize() for c in m.columns]
    fulls[k], snaps[k] = decision_bars(m)
res = run_backtest(fulls["nq"], StrategyConfig(), BacktestConfig(), start="2016-12-01", snap=snaps["nq"])
dates = res.position.index.intersection(snaps["spx"].index)
ibs = res.position.reindex(dates).fillna(0.0)
u1 = u1_positions(dates)
nq, spx = snaps["nq"]["Close"].reindex(dates), snaps["spx"]["Close"].reindex(dates)
p_ibs = pnl_series(ibs, nq, dates)
p_u1 = pnl_series(u1, spx, dates)
skip = u1.where(~((u1 < 0) & (ibs > 0)), 0.0)
S["IBS app rule"] = p_ibs
S["Month-end rebalancing"] = p_u1
S["IBS + month-end"] = p_ibs + pnl_series(skip, spx, dates)

# T3 trend sleeve
px = yf.download(["QQQ", "TLT", "GLD"], start="2015-01-01", end="2026-12-01", auto_adjust=True, progress=False)["Close"].dropna()
px.index = pd.DatetimeIndex(px.index).tz_localize(None)
me = px.groupby(px.index.to_period("M")).tail(1)
mom = me / me.shift(12) - 1
w = (mom > 0).astype(float) / 3  # weights decided at month-end close, held next month
w.index = me.index
wd = w.reindex(px.index).ffill().shift(1).fillna(0.0)
ret = px.pct_change().fillna(0.0)
turn = w.diff().abs().fillna(w.abs()).sum(axis=1).reindex(px.index).fillna(0.0)
t3 = 2000 * ((wd * ret).sum(axis=1) - turn * (0.0015 + 0.0002))
S["T3 trend sleeve"] = t3[t3.index >= "2016-12-01"]

sfp = pd.read_csv(ROOT + "sfp_vol_trades.csv", parse_dates=["date"]).groupby("date").pnl.sum()
S["BTC SFP+VOL"] = sfp
bbb = pd.read_csv(ROOT + "research_2026-12-09_gaps/bbb_vol_4h_trades_binance.csv", parse_dates=["exit_t"])
S["BTC BB-B + VOL"] = bbb.groupby(bbb.exit_t.dt.normalize()).pnl.sum()

UNIT = {"ORB preset E": "$ on 1 MNQ", "IBS app rule": "£ at £2,000 a trade", "Month-end rebalancing": "£ at £2,000",
        "IBS + month-end": "£ at £2,000 each", "T3 trend sleeve": "£ on £2,000", "BTC SFP+VOL": "$ on a $10k account",
        "BTC BB-B + VOL": "$ from $1,000"}
rows, curves = [], {}
for k, v in S.items():
    v = v.sort_index()
    eq = v.cumsum()
    dd = (eq - eq.cummax()).min()
    yrs = (v.index[-1] - v.index[0]).days / 365.25
    yr = v.groupby(v.index.year).sum()
    rows.append(dict(strategy=k, unit=UNIT[k], start=v.index[0].date(), end=v.index[-1].date(), total=round(v.sum()),
                     per_year=round(v.sum() / yrs), worst_dd=round(dd), years_pos=f"{(yr > 0).sum()}/{len(yr)}"))
    curves[k] = eq
st = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(st.to_string(index=False))
st.to_csv("pnl_curves_stats.csv", index=False)
pd.DataFrame(curves).ffill().to_csv("pnl_curves.csv")
for k in ("ORB preset E", "IBS + month-end", "BTC SFP+VOL", "BTC BB-B + VOL"):
    v = S[k]
    print(k, "by year:", v.groupby(v.index.year).sum().round(0).to_dict())
