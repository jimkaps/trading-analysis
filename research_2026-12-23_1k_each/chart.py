import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from pots import P, T, H, live
BL, OR, INK, MUT, GRID, BG = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUT, "ytick.color": MUT})
f, (a, b) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw=dict(width_ratios=[1.5, 1], wspace=.42), facecolor=BG)
for s, c, n in ((P.sum(axis=1), BL, "All 9 strategies (£9,000)"), (P[live].sum(axis=1), OR, "3 live strategies (£3,000)")):
    q = s.cumsum(); a.plot(q.index, q, color=c, lw=2, label=n); a.annotate(f"+£{q.iloc[-1]:,.0f}", (q.index[-1], q.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=INK, weight="bold")
a.set_title("Combined profit since January 2023", loc="left", weight="bold"); a.legend(frameon=False, loc="upper left"); a.grid(axis="y", color=GRID, lw=.8); a.set_ylim(-150); a.xaxis.set_major_locator(mdates.YearLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); a.yaxis.set_major_formatter(lambda v, _: f"£{v:,.0f}")
t = P.sum().sort_values(); b.barh(t.index, t, color=[OR if k in live else BL for k in t.index], height=.62)
for i, v in enumerate(t): b.text(v + 20, i, f"£{v:,.0f}", va="center")
b.set_title("Profit from each £1,000 (orange = live)", loc="left", weight="bold"); b.set_xlim(0, t.max() * 1.18); b.set_xticks([]); b.tick_params(axis="y", length=0, labelcolor=INK)
for x in (a, b):
    x.set_facecolor(BG)
    for k in ("top", "right", "left"): x.spines[k].set_visible(False)
f.text(.125, .015, "Backtest, Jan 2023 to Nov 2026, after costs, profits not reinvested, open losses on BTC and wick trades not shown. Lucid not included.", color=MUT, fontsize=9.5)
f.savefig(H + "/combined_pnl.png", dpi=150, bbox_inches="tight", facecolor=BG)
