"""Mark-to-market 4h equity paths of the BTC strategies, for crypto prop-firm simulations.

Strategies (Binance BTCUSDT perp 4h, Jan 2020 - Oct 2026, data in research_2026-12-09_gaps/):
  SFP+VOL : the live TradingView rules (sfp_vol_live.py: EMA trend + close vs EMA200, stop ratcheted to
            close -/+ k*ATR each 4h close). Both legs at the same risk.
  BB-B+VOL: bbb_vol_4h.py trades (Pine twin), longs full risk, shorts half risk.
Each trade is converted to risk units: P&L of 1 unit = side*(price-entry)/stop_distance, so 1.0 = one full
risk amount. Fees 0.06% a side are charged in the same units (fee * price / dist).
Output: crypto_prop_paths.csv with, for every 4h bar, the open-P&L-inclusive equity in risk units at the
bar's close ('close'), and the worst equity inside the bar ('worst', using each open trade's adverse
extreme), cumulative from 0, for each strategy.
"""
import os
import sys
import numpy as np
import pandas as pd

G = "/home/user/trading-analysis/research_2026-12-09_gaps/"
sys.path.insert(0, G)
import sfp_vol_live as sv  # noqa: E402

FEE = 0.0006
bars = pd.read_csv(G + "binance_perp_4h.csv", index_col=0, parse_dates=True)


def sfp_vol_trades():
    b = sv.load("binance_perp_4h.csv")
    sig = sv.signals(b, ema200=True)
    out = []
    for leg, (s, k) in sig.items():
        t = sv.trades(b, s, k, trail="close")
        t["leg"], t["w"] = leg, 1.0
        out.append(t)
    return pd.concat(out)[["leg", "entry_t", "exit_t", "side", "entry", "exit", "dist", "w"]]


def bbb_trades():
    t = pd.read_csv(G + "bbb_vol_4h_trades_binance.csv", parse_dates=["entry_t", "exit_t"])
    t["dist"] = t.side * (t.exit - t.entry) / t.R
    t = t[np.isfinite(t.dist) & (t.dist > 0)].copy()
    t["w"] = np.where(t.side > 0, 1.0, 0.5)
    return t[["leg", "entry_t", "exit_t", "side", "entry", "exit", "dist", "w"]]


def path(tr):
    idx = bars.index
    o, h, l, c = (bars[x].values for x in ("open", "high", "low", "close"))
    pos = {t: i for i, t in enumerate(idx)}
    realised = np.zeros(len(idx))        # realised units booked at the exit bar
    open_close = np.zeros(len(idx))      # open P&L at bar close
    open_worst = np.zeros(len(idx))      # open P&L at the bar's adverse extreme
    for r in tr.itertuples():
        if r.entry_t not in pos or r.exit_t not in pos:
            continue
        i0, i1 = pos[r.entry_t], pos[r.exit_t]
        fee_in = FEE * r.entry / r.dist
        # bars fully held: from entry bar to the bar before the exit bar
        for j in range(i0, i1):
            open_close[j] += r.w * (r.side * (c[j] - r.entry) / r.dist - fee_in)
            adverse = l[j] if r.side > 0 else h[j]
            open_worst[j] += r.w * (r.side * (adverse - r.entry) / r.dist - fee_in)
        # exit bar: worst = the exit price at worst (stop/time exit happen inside or at the open of it)
        res = r.w * (r.side * (r.exit - r.entry) / r.dist - fee_in - FEE * r.exit / r.dist)
        realised[i1] += res
        open_worst[i1] += min(0.0, res) - 0.0  # booked below via realised; keep worst for the exit bar
        open_worst[i1] -= min(0.0, res)        # (no extra adverse beyond the exit price)
    cum_real = np.cumsum(realised)
    close_eq = cum_real + open_close
    prev_real = np.r_[0.0, cum_real[:-1]]
    worst_eq = np.minimum(np.minimum(prev_real + open_worst, close_eq), prev_real + open_close * 0 + open_worst)
    return pd.DataFrame({"close": close_eq, "worst": np.minimum(worst_eq, close_eq)}, index=idx)


if __name__ == "__main__":
    a = path(sfp_vol_trades())
    b = path(bbb_trades())
    out = pd.concat({"sfpvol": a, "bbb": b}, axis=1)
    out.columns = [f"{x}_{y}" for x, y in out.columns]
    out = out[out.index >= "2020-09-01"]
    out = out - out.iloc[0]
    out.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "crypto_prop_paths.csv"))
    for k in ("sfpvol", "bbb"):
        s = out[f"{k}_close"]
        d = s.resample("1D").last()
        print(f"{k}: total {s.iloc[-1]:+.1f} risk units since Sep 2020, worst DD (close) {(s - s.cummax()).min():.1f}, "
              f"worst DD (intrabar) {(out[f'{k}_worst'] - s.cummax()).min():.1f}, worst day {d.diff().min():.2f}")
        print("   by year (units):", d.groupby(d.index.year).last().diff().fillna(d.groupby(d.index.year).last()).round(1).to_dict())
