"""P&L curves for BTC 4h SFP+VOL: market entries vs maker entries with market fallback (60 s).

1. Rebuilt strategy (strategies.py) on Binance perp, Jan 2023 - Oct 2026, every entry replayed on 1-second
   data (maker_vs_taker.py fills). Sizing like the bot: risk 1% of a fixed $10k per half (stop = k x ATR),
   notional capped at 3x; SFP and VOL can be open together. Fees Phemex 0.01% maker / 0.06% taker;
   funding paid/received while open. Exits identical in both versions.
2. The real TradingView SFP+VOL trades (sfp_vol_trades.csv, exit date and P&L), with the maker gain added
   as an estimate: average gain per trade from (1) in $ per trade.
Output: pnl_rebuild.png, pnl_tradingview.png, pnl_curves_by_year.csv
Usage: python pnl_curves.py [path/to/sfp_vol_trades.csv]
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import strategies as s
from fetch_perp_1s import DATA

EQ, RISK, CAP = 10_000, 0.01, 3.0
MAKER, TAKER = 0.01, 0.06
K = {"SFP": 2.0, "VOL": 2.5}
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def rebuild():
    t = pd.read_parquet(f"{DATA}/fills.parquet")
    t = t[t.strategy.isin(["SFP", "VOL"])].copy()
    m1 = pd.read_parquet(f"{DATA}/perp_1m.parquet")
    b = s.bars(m1, 240)
    atr = s.atr(b)
    atr.index = atr.index + pd.Timedelta(minutes=240)                 # keyed by bar close = signal time
    t["atr"] = atr.reindex(t.signal).to_numpy()
    t["stop %"] = t.strategy.map(K) * t.atr / t.P0 * 100
    t["notional"] = np.minimum(EQ * RISK / (t["stop %"] / 100), CAP * EQ)
    # funding while open
    f = pd.read_parquet(f"{DATA}/funding.parquet").rate
    cv, ci = np.r_[0.0, f.cumsum().to_numpy()], f.index.values
    c = lambda ts: cv[np.searchsorted(ci, pd.DatetimeIndex(ts).values, side="left")]
    t["fund %"] = -t.dir * (c(t.exit_time) - c(t.signal)) * 100
    ret = lambda px: t.dir * (t.exit_px / px - 1) * 100
    t["net taker %"] = ret(t.taker_px) - 2 * TAKER + t["fund %"]
    filled = t["fill_through_0.0"].between(0, 59)
    t["maker filled"] = filled
    t["net maker %"] = np.where(filled, ret(t["L_0.0"]) - MAKER - TAKER, ret(t["chase_60"]) - 2 * TAKER) + t["fund %"]
    t["$ taker"] = t.notional * t["net taker %"] / 100
    t["$ maker"] = t.notional * t["net maker %"] / 100
    return t.sort_values("exit_time")


def style(ax, title, sub):
    ax.set_title(title, loc="left", fontsize=13, color=INK, fontweight="bold", pad=22)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9.5, color=INK2)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.axhline(0, color="#bdbdbd", lw=0.8)


def end_label(ax, x, y, text, color, dy=0):
    ax.plot([x], [y], "o", ms=5, color=color, mec="white", mew=1.5, zorder=5)
    ax.annotate(text, (x, y), xytext=(8, dy), textcoords="offset points", va="center", fontsize=9.5, color=INK)


def main():
    t = rebuild()
    cum_t, cum_m = t["$ taker"].cumsum(), t["$ maker"].cumsum()
    x = t.exit_time
    gain = t["$ maker"] - t["$ taker"]

    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 7.2), height_ratios=[3, 1.25], sharex=True,
                                  gridspec_kw={"hspace": 0.32})
    ax.step(x, cum_t, where="post", color=ORANGE, lw=2, label="Market entry (current)")
    ax.step(x, cum_m, where="post", color=BLUE, lw=2, label="Maker entry, market fallback after 60 s")
    end_label(ax, x.iloc[-1], cum_m.iloc[-1], f"Maker  ${cum_m.iloc[-1]:,.0f}", BLUE, 8)
    end_label(ax, x.iloc[-1], cum_t.iloc[-1], f"Market  ${cum_t.iloc[-1]:,.0f}", ORANGE, -8)
    style(ax, "BTC 4h SFP+VOL (rebuilt): cumulative P&L, $10k account, 1% risk per trade",
          f"Binance perp, Jan 2023 – Oct 2026, {len(t)} trades, entries replayed on 1-second data; "
          f"Phemex fees, funding included")
    ax.legend(loc="lower right", frameon=False, fontsize=9.5, labelcolor=INK)
    ax2.step(x, gain.cumsum(), where="post", color=BLUE, lw=2)
    ax2.fill_between(x, 0, gain.cumsum(), step="post", color=BLUE, alpha=0.12, lw=0)
    end_label(ax2, x.iloc[-1], gain.cumsum().iloc[-1], f"+${gain.sum():,.0f}", BLUE)
    style(ax2, "Extra P&L from maker entries (cumulative)",
          f"{100 * t['maker filled'].mean():.0f}% of entries filled as maker; "
          f"+${gain.mean():.2f} a trade on average")
    ax2.set_xlim(x.iloc[0], x.iloc[-1] + pd.Timedelta(days=150))
    fig.savefig("pnl_rebuild.png", dpi=200, bbox_inches="tight", facecolor="white")

    # by year
    yr = t.exit_time.dt.year
    by = pd.DataFrame({"trades": t.groupby(yr).size(), "market entry $": t.groupby(yr)["$ taker"].sum(),
                       "maker entry $": t.groupby(yr)["$ maker"].sum()})
    by["gain $"] = by["maker entry $"] - by["market entry $"]
    dd = lambda c: (c.cummax() - c).max()
    by.loc["total"] = [len(t), t["$ taker"].sum(), t["$ maker"].sum(), gain.sum()]
    print(by.round(0).to_string())
    print(f"max drawdown: market ${dd(cum_t):,.0f}, maker ${dd(cum_m):,.0f}; "
          f"median notional ${t.notional.median():,.0f}; gain/trade ${gain.mean():.2f} "
          f"({(t['net maker %'] - t['net taker %']).mean():.3f}%)")
    by.round(1).to_csv("pnl_curves_by_year.csv")

    # TradingView trades + estimate
    path = sys.argv[1] if len(sys.argv) > 1 else "../sfp_vol_trades.csv"
    tv = pd.read_csv(path, parse_dates=["date"]).sort_values("date")
    est = gain.mean()
    c0, c1 = tv.pnl.cumsum(), (tv.pnl + est).cumsum()
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.step(tv.date, c0, where="post", color=ORANGE, lw=2, label="TradingView backtest (market entries)")
    ax.step(tv.date, c1, where="post", color=BLUE, lw=2, label=f"Same trades + estimated maker gain (+${est:.2f}/trade)")
    end_label(ax, tv.date.iloc[-1], c1.iloc[-1], f"${c1.iloc[-1]:,.0f}", BLUE, 8)
    end_label(ax, tv.date.iloc[-1], c0.iloc[-1], f"${c0.iloc[-1]:,.0f}", ORANGE, -8)
    style(ax, "BTC 4h SFP+VOL, your TradingView trades: cumulative P&L, $10k",
          f"PHEMEX:BTCUSDT.P 4h, {tv.date.iloc[0]:%b %Y} – {tv.date.iloc[-1]:%b %Y}, {len(tv)} trades; "
          "maker gain is the rebuild's average, not replayed trade by trade")
    ax.legend(loc="upper left", frameon=False, fontsize=9.5, labelcolor=INK)
    ax.set_xlim(tv.date.iloc[0], tv.date.iloc[-1] + pd.Timedelta(days=150))
    fig.savefig("pnl_tradingview.png", dpi=200, bbox_inches="tight", facecolor="white")
    tvy = tv.groupby(tv.date.dt.year).pnl.agg(["size", "sum"])
    tvy["+ maker est."] = tvy["sum"] + tvy["size"] * est
    print("\nTradingView trades by exit year:\n" + tvy.round(0).to_string())
    print(f"TradingView total ${tv.pnl.sum():,.0f} -> ${tv.pnl.sum() + len(tv) * est:,.0f} with maker entries (est.)")


if __name__ == "__main__":
    main()
