"""Chart: volatility breakout on own money, 3 MNQ, all days vs only after a narrower-than-average day.
Top: cumulative profit. Bottom: how far below its last high each one is (the 'down time')."""
import numpy as np, pandas as pd
import matplotlib, matplotlib.ticker; matplotlib.use("Agg"); import matplotlib.pyplot as plt
C = pd.read_csv("results/vb_narrow_curves.csv", index_col=0, parse_dates=True)
S = {"All days": (C["Own money 3 MNQ, all days"], "#8a8a8a"), "Narrow-day filter": (C["Own money 3 MNQ, narrow-day filter"], "#257de0")}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c8c8c8", "axes.labelcolor": "#555", "xtick.color": "#555", "ytick.color": "#555"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9.5, 6.4), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.12))
for nm, (s, col) in S.items():
    a1.plot(s.index, s, color=col, lw=2, label=nm)
    a1.annotate(f"{nm}  ${s.iloc[-1]/1000:,.1f}k", (s.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color="#191919")
    uw = s - s.cummax(); a2.plot(uw.index, uw, color=col, lw=1.6, label=nm)
for a in (a1, a2):
    a.grid(axis="y", color="#ececec", lw=0.8); a.spines[["top", "right"]].set_visible(False)
    a.axvline(pd.Timestamp("2023-01-01"), color="#999", ls="--", lw=1)
a1.text(pd.Timestamp("2023-01-20"), a1.get_ylim()[1] * 0.92, "unseen 2023–26 →", color="#666", fontsize=8.5)
a1.yaxis.set_major_formatter(lambda v, _: f"${v/1000:,.0f}k"); a2.yaxis.set_major_formatter(lambda v, _: ("−" if v < 0 else "") + f"${abs(v)/1000:,.0f}k")
a2.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(2000))
a1.set_ylabel("Cumulative profit"); a2.set_ylabel("Below last high")
a1.legend(frameon=False, loc="upper left")
a1.set_title("Volatility breakout, own money 3 MNQ: trading only after a quieter-than-usual day", loc="left", fontsize=11)
a2.annotate("longest flat: 634 days (all) vs 359 days (filter)", (0.01, 0.08), xycoords="axes fraction", fontsize=8.5, color="#444")
a2.set_xticks(pd.to_datetime([f"{y}-01-01" for y in range(2019, 2027)])); a2.set_xticklabels([str(y) for y in range(2019, 2027)])
a2.set_xlim(C.index[0], C.index[-1] + pd.Timedelta(days=420))
fig.text(0.01, 0.005, "Backtest, NQ data 2018–Nov 2026, 1 pt slippage + $1.24 per MNQ. Filter: trade only if the prior session's range was below its 20-day average.", fontsize=7.5, color="#666")
fig.savefig("results/vb_downtime.png", dpi=200, bbox_inches="tight")
