"""Small-multiple P&L chart of the strategies that passed testing (reads pnl_curves.csv / _stats.csv)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
import pandas as pd  # noqa: E402

BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
c = pd.read_csv("pnl_curves.csv", index_col=0, parse_dates=True)
st = pd.read_csv("pnl_curves_stats.csv").set_index("strategy")

PANELS = [  # (strategy, currency symbol, note, prop-account verdict)
    ("ORB preset E", "$", "Flat until 2020, then strong", "Prop account: YES (intraday)"),
    ("IBS app rule", "£", "Steadiest edge", "Prop account: no (holds overnight)"),
    ("Month-end rebalancing", "£", "New, paper only; weak since 2023", "Prop account: no (holds 3–6 days)"),
    ("IBS + month-end", "£", "Final combined rule", "Prop account: no (overnight)"),
    ("T3 trend sleeve", "£", "QQQ/TLT/GLD trend, ISA", "Prop account: no (holds months)"),
    ("BTC SFP+VOL", "$", "TradingView trades, live bot", "Prop account: no (futures firms: no BTC perp)"),
    ("BTC BB-B + VOL", "$", "Candidate, compounding", "Prop account: no (holds days)"),
]
UNITLBL = {"ORB preset E": "1 MNQ", "IBS app rule": "£2,000 a trade", "Month-end rebalancing": "£2,000 on US 500",
           "IBS + month-end": "£2,000 each", "T3 trend sleeve": "£2,000 sleeve", "BTC SFP+VOL": "$10k account",
           "BTC BB-B + VOL": "$1,000 start"}

plt.rcParams.update({"text.parse_math": False, "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2})
fig, axes = plt.subplots(4, 2, figsize=(12, 16), sharex=True)
axes = axes.ravel()
for ax, (name, cur, note, prop) in zip(axes, PANELS):
    s = c[name].dropna()
    r = st.loc[name]
    ax.plot(s.index, s.values, color=BLUE, lw=2, solid_capstyle="round")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _, cur=cur: f"{'−' if v < 0 else ''}{cur}{abs(v):,.0f}"))
    ax.set_title(f"{name}  ·  {UNITLBL[name]}", loc="left", fontsize=11, fontweight="bold", color=INK, pad=22)
    ax.text(0, 1.04, f"{cur}{r.per_year:,.0f}/yr  ·  worst drop {cur}{abs(r.worst_dd):,.0f}  ·  {r.years_pos} years up  ·  {note}",
            transform=ax.transAxes, fontsize=8.5, color=INK2)
    ax.text(0.01, 0.92, prop, transform=ax.transAxes, fontsize=8.5, color=INK, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=GRID))
    ax.annotate(f"{cur}{s.iloc[-1]:,.0f}", (s.index[-1], s.iloc[-1]), xytext=(4, 0), textcoords="offset points",
                fontsize=8.5, color=INK, va="center")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(labelbottom=True)
axes[-1].axis("off")
axes[-1].text(0.02, 0.95, "How to read this", transform=axes[-1].transAxes, fontsize=11, fontweight="bold", color=INK, va="top")
axes[-1].text(0.02, 0.82, transform=axes[-1].transAxes, s=
              "Cumulative profit after costs, Dec 2016 – Nov 2026\n(BTC curves start when their data starts).\n\n"
              "Each panel has its own scale and size, so compare\nshapes, not heights.\n\n"
              "Backtests, not live results. BTC SFP+VOL is the\nTradingView backtest of the live bot's rules.\n\n"
              "Only ORB E is intraday, so it is the only one a\nfutures prop account (Lucid, MFFU) allows.",
              fontsize=9, color=INK2, va="top", linespacing=1.5)
fig.suptitle("Strategies that passed testing: cumulative P&L after costs", x=0.04, y=0.975, ha="left", fontsize=14,
             fontweight="bold", color=INK)
fig.subplots_adjust(left=0.09, right=0.93, top=0.93, bottom=0.04, hspace=0.55, wspace=0.28)
fig.savefig("pnl_curves.png", dpi=170)
print("saved")
