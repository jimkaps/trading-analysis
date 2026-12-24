import matplotlib; matplotlib.use("Agg")
import numpy as np, matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.colors import LinearSegmentedColormap
from pots import P, H
INK, MUT, GRID = "#191919", "#666666", "#e4e4e4"; plt.rcParams.update({"font.size": 10.5, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUT, "ytick.color": MUT})
five = ["IBS", "BTC SFP+VOL", "ORB E", "T3 trend", "Wick catcher"]; o = ["IBS", "T3 trend", "ORB E", "BTC SFP+VOL", "BTC BB-B", "Wick catcher", "NQ vol breakout", "NQ event fade", "Month-end"]
C = P[o].resample("W").sum().corr().values; f, (a, b) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw=dict(wspace=.22, width_ratios=[1, 1.15]), facecolor="white")
M = np.where(np.eye(9, dtype=bool) | np.triu(np.ones((9, 9), bool)), np.nan, C); a.imshow(M[1:, :-1], cmap=LinearSegmentedColormap.from_list("d", ["#dc3c3d", "#efefef", "#257de0"]), vmin=-1, vmax=1)
for i in range(1, 9):
    for j in range(i): v = C[i, j]; a.text(j, i - 1, f"{v + 0:.2f}".replace("-0.00", "0.00").replace("-", "−"), ha="center", va="center", color=INK, weight="bold" if abs(v) >= .3 else "normal")
a.set_xticks(range(8), o[:-1], rotation=35, ha="right"); a.set_yticks(range(8), o[1:]); a.tick_params(length=0, labelcolor=INK); [s.set_visible(False) for s in a.spines.values()]
a.set_title("Do they move together? (weekly, 1 = always, 0 = no link)", loc="left", weight="bold")
for c, col, n in ((five, "#257de0", "Suggested 5"), (list(P), "#f47230", "All 9"), (["IBS", "BTC SFP+VOL", "ORB E"], "#00b894", "3 live")):
    q = P[c].sum(axis=1).cumsum() / len(c) / 10; b.plot(q.index, q, color=col, lw=2, label=f"{n}: +{q.iloc[-1]:.0f}%")
b.legend(frameon=False, loc="upper left", fontsize=11); b.grid(axis="y", color=GRID, lw=.8); b.xaxis.set_major_locator(mdates.YearLocator()); b.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); b.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%"); b.tick_params(length=0); [b.spines[s].set_visible(False) for s in ("top", "right", "left")]
b.set_title("Profit as % of the money put in", loc="left", weight="bold")
f.text(.125, -.06, "Backtest, Jan 2023 to Nov 2026, £1,000 in each, after costs, profits not reinvested. Open losses on BTC and wick trades not shown.", color=MUT, fontsize=9.5); f.savefig(H + "/best_mix.png", dpi=150, bbox_inches="tight", facecolor="white")
