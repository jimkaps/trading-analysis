import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from pots import P, H, live
BL, OR, INK, MUT, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10.5, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUT, "ytick.color": MUT})
f = plt.figure(figsize=(12, 14), facecolor="white"); g = f.add_gridspec(5, 3, height_ratios=[1, 1, 1, 1, 1], hspace=.55, wspace=.28)
def style(x):
    x.grid(axis="y", color=GRID, lw=.8); x.set_axisbelow(True); x.xaxis.set_major_locator(mdates.YearLocator()); x.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); x.yaxis.set_major_formatter(lambda v, _: f"£{v:,.0f}".replace("£-", "−£")); x.tick_params(length=0)
    for k in ("top", "right", "left"): x.spines[k].set_visible(False)
a = f.add_subplot(g[:2, :]); style(a)
for s, c, n in ((P.sum(axis=1), BL, "All 9 strategies (£9,000 in)"), (P[live].sum(axis=1), OR, "3 live strategies (£3,000 in)")):
    q = s.cumsum(); a.plot(q.index, q, color=c, lw=2, label=n); a.annotate(f"+£{q.iloc[-1]:,.0f}", (q.index[-1], q.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", weight="bold")
a.legend(frameon=False, loc="upper left", fontsize=11); a.set_title("Combined profit", loc="left", weight="bold", fontsize=14)
C = P.cumsum(); lo, hi = C.min().min() - 40, C.max().max() * 1.05
for i, k in enumerate(C.iloc[-1].sort_values(ascending=False).index):
    x = f.add_subplot(g[2 + i // 3, i % 3]); style(x); x.plot(C.index, C[k], color=OR if k in live else BL, lw=1.6); x.set_ylim(lo, hi); x.set_yticks([0, 500, 1000])
    x.set_title(f"{k}{' (live)' if k in live else ''}: +£{C[k].iloc[-1]:,.0f}", loc="left", fontsize=11, weight="bold")
f.text(.125, .075, "£1,000 in each, same scale in the small charts. Backtest, Jan 2023 to Nov 2026, after costs, profits not reinvested. Open losses on BTC and wick trades not shown. Lucid not included.", color=MUT, fontsize=9)
f.savefig(H + "/pnl_curves.png", dpi=150, bbox_inches="tight", facecolor="white")
