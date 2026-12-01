"""Do bar-close bots move BTC in the first seconds after an hourly / 4-hourly close?

For each 1h (and 4h) close on Binance perp, Dec 2022 - Oct 2026: the signed price change from the close
(last trade before hh:00:00) to +5 s, +30 s, +60 s, +300 s, and the volume in the first minute vs the
minute before. Signed in the direction a breakout bot would trade: up if the bar closed above its BB(20, 2)
upper band or the prior 20-bar high, down for the mirror; other bars are 'no signal'. Also measured from
10 s before the close (an order placed while the signal is already almost certain).
Usage: python bar_close_flow.py
"""
import numpy as np
import pandas as pd
import polars as pl

from fetch_perp_1s import DATA
from strategies import bars

pd.set_option("display.width", 250)


def states(m1, tf):
    b = bars(m1, tf)
    mid = b.close.rolling(20).mean(); sd = b.close.rolling(20).std(ddof=0)
    up = (b.close > mid + 2 * sd) | (b.close > b.high.rolling(20).max().shift())
    dn = (b.close < mid - 2 * sd) | (b.close < b.low.rolling(20).min().shift())
    s = pd.Series(np.select([up, dn], [1, -1], 0), index=b.index + pd.Timedelta(minutes=tf))   # index = close time
    return s


def main():
    m1 = pd.read_parquet(f"{DATA}/perp_1m.parquet")
    S = {60: states(m1, 60), 240: states(m1, 240)}
    rows = []
    for mth in pd.period_range("2022-12", "2026-10", freq="M").strftime("%Y-%m"):
        d = pl.read_parquet(f"{DATA}/perp_1s_{mth}.parquet")
        ts, cl, vol = d["ts"].to_numpy(), d["close"].to_numpy(), d["vol"].to_numpy()
        lo, hi = ts[0], ts[-1]
        secs = S[60].index.values.astype("datetime64[s]").astype("int64")
        s60 = S[60][(secs >= lo + 600) & (secs <= hi - 600)]
        for t, sig in s60.items():
            T = int(t.timestamp())
            i = np.searchsorted(ts, T)
            px = lambda dt: cl[max(np.searchsorted(ts, T + dt) - 1, 0)]       # last trade before T+dt
            p0 = cl[i - 1]
            v_after = vol[i:np.searchsorted(ts, T + 60)].sum()
            v_before = vol[np.searchsorted(ts, T - 60):i].sum()
            r = {"t": t, "sig": sig, "is4h": t.hour % 4 == 0, "vol ratio": v_after / max(v_before, 1e-9)}
            if r["is4h"]:
                r["sig4h"] = S[240].get(t, 0)
            for dt in (5, 30, 60, 300):
                r[f"+{dt}s"] = (px(dt) / p0 - 1) * 1e4
            r["-10s->+60s"] = (px(60) / px(-10) - 1) * 1e4
            rows.append(r)
    D = pd.DataFrame(rows)
    D["period"] = np.where(D.t.dt.year <= 2024, "2023-24", "2025-26")
    cols = ["+5s", "+30s", "+60s", "+300s", "-10s->+60s"]
    print("Volume in the first minute after the close / minute before (median):")
    print(D.groupby(["is4h", "sig"])["vol ratio"].median().round(2).to_string())
    for lab, sigcol, sel in (("1h bars", "sig", D.index == D.index), ("4h bars (4h signal)", "sig4h", D.is4h)):
        x = D[sel].copy()
        x = x[x[sigcol] != 0]
        signed = x[cols].mul(x[sigcol], axis=0)
        signed["period"] = x.period
        g = signed.groupby("period")
        print(f"\n== {lab}: price change in the breakout direction (bp), n per period:")
        print(pd.concat([g.size().rename("n"), g[cols].mean().round(2),
                         (g[cols].mean() / (g[cols].std() / np.sqrt(g.size().to_numpy()[:, None]))).round(1).add_suffix(" t")], axis=1).to_string())


if __name__ == "__main__":
    main()
