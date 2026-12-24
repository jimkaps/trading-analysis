import matplotlib; matplotlib.use("Agg")
import numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib.dates as mdates
from pots import H; from worst_case import P, five, X, low
INK, MUT, GRID, BL, OR = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"; plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUT, "ytick.color": MUT})
f, (a, b) = plt.subplots(2, 1, figsize=(12, 8.4), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.2], hspace=.16), facecolor="white")
for W, c, n in ((np.array([1.125] * 4 + [.5]), BL, "Recommended split (£500 in the wick catcher)"), (np.ones(5), OR, "Equal split (£1,000 in each)")):
    s = pd.Series(X @ W, P.index); q = s.cumsum(); pk = q.cummax().clip(lower=0); d = q + low * W[4] - pk; m = s.resample("MS").sum(); new = q.index[q.cummax().diff().fillna(1) > 0]
    print(n, "total", round(q.iloc[-1]), "years", s.groupby(s.index.year).sum().round().to_dict(), "months up", (m > 0).sum(), "of", len(m), "worst month", round(m.min()), m.idxmin().date(), "worst drop", round(d.min()), d.idxmin().date(), "longest wait", pd.Series(new).diff().max().days, "now below high", round(q.iloc[-1] - pk.iloc[-1]), "by strategy", dict(zip(five, (X.sum(0) * W).round())))
    z = 3 if c == BL else 2; a.plot(q.index, q, color=c, lw=2, label=n, zorder=z); a.annotate(f"+£{q.iloc[-1]:,.0f}", (q.index[-1], q.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", weight="bold"); b.plot(d.index, d, color=c, lw=1.2, zorder=z)
    b.annotate(f"−£{-d.min():.0f}", (d.idxmin(), d.min()), xytext=(6 if c == OR else -6, 0), textcoords="offset points", ha="left" if c == OR else "right")
a.legend(frameon=False, loc="upper left"); a.set_title("Profit on £5,000", loc="left", weight="bold", fontsize=14); b.set_title("How far below its best point (with open wick trades)", loc="left", weight="bold")
for x in (a, b):
    x.grid(axis="y", color=GRID, lw=.8); x.xaxis.set_major_locator(mdates.YearLocator()); x.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); x.yaxis.set_major_formatter(lambda v, _: f"{'−' if v < 0 else ''}£{abs(v):,.0f}"); x.tick_params(length=0); [x.spines[k].set_visible(False) for k in ("top", "right", "left")]
f.text(.125, .045, "Backtest, Jan 2023 to Nov 2026, after costs, profits not reinvested. Open losses on BTC trades not shown.", color=MUT, fontsize=9.5); f.savefig(H + "/split_curve.png", dpi=150, bbox_inches="tight", facecolor="white")
