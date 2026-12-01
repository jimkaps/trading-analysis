"""Funding paid or received by each BTC strategy trade while it is open (Binance BTCUSDT perp funding).

Funding is settled every 8 h (00/08/16 UTC); a long pays rate x notional, a short receives it.
Usage: python funding_cost.py
"""
import numpy as np
import pandas as pd

from fetch_perp_1s import DATA


def main():
    t = pd.read_parquet(f"{DATA}/trades.parquet")
    f = pd.read_parquet(f"{DATA}/funding.parquet").rate
    f.index = f.index.floor("min")
    cum = f.cumsum()
    cv, ci = np.r_[0.0, cum.to_numpy()], cum.index.values
    c = lambda ts: cv[np.searchsorted(ci, ts.values, side="left")]    # funding settled before ts
    paid = (c(pd.DatetimeIndex(t.exit_time)) - c(pd.DatetimeIndex(t.signal))) * 100   # % of notional
    t["funding %"] = -t.dir * paid
    t["hold h"] = (t.exit_time - t.signal).dt.total_seconds() / 3600
    t["year"] = t.signal.dt.year
    t["side"] = np.where(t.dir > 0, "long", "short")
    pd.set_option("display.width", 200)
    g = t.groupby("strategy")
    print(pd.DataFrame({"trades": g.size(), "hold h (median)": g["hold h"].median(),
                        "gross %/trade (TV)": g.gross_tv.mean(), "funding %/trade": g["funding %"].mean(),
                        "funding as % of gross": 100 * g["funding %"].mean() / g.gross_tv.mean()}).round(3))
    print("\nFunding %/trade by side and year:")
    print(t.pivot_table(index=["strategy", "side"], columns="year", values="funding %", aggfunc="mean").round(3))
    print("\nGross %/trade by side (TV):")
    print(t.pivot_table(index="strategy", columns="side", values="gross_tv", aggfunc=["mean", "count"]).round(3))


if __name__ == "__main__":
    main()
