import matplotlib; matplotlib.use("Agg")
import numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib.dates as mdates
from pots import P, H, w, ix
INK, MUT, GRID, BL = "#191919", "#666666", "#e4e4e4", "#257de0"; plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.edgecolor": GRID, "xtick.color": MUT, "ytick.color": MUT})
five = ["IBS", "BTC SFP+VOL", "ORB E", "T3 trend", "Wick catcher"]; q = P[five].sum(axis=1).cumsum()
cl = pd.Series(w["c"], ix).reindex(P.index) / 4; op = (cl.cummax().clip(lower=0) + pd.Series(w["o"], ix).reindex(P.index) / 4 - cl).clip(upper=0)
dd = q + op - q.cummax().clip(lower=0); q4 = P[five[:4]].sum(axis=1).cumsum(); pk = q.cummax(); new = pk.diff().fillna(1) > 0
flat = pd.Series(q.index[new]).diff().max().days; print("total", round(q.iloc[-1]), "without wick", round(q4.iloc[-1]), "worst drop", round(dd.min()), dd.idxmin().date(), "longest flat days", flat, "closed dd", round((q - pk.clip(lower=0)).min()))
f, (a, b) = plt.subplots(2, 1, figsize=(12, 8), sharex=True, gridspec_kw=dict(height_ratios=[3, 1], hspace=.16), facecolor="white")
for s, c, n in ((q, BL, "Suggested 5 (£5,000 in)"), (q4, "#f47230", "Without the wick catcher (£4,000 in)")):
    a.plot(s.index, s, color=c, lw=2, label=n); a.annotate(f"+£{s.iloc[-1]:,.0f}", (s.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", weight="bold")
a.legend(frameon=False, loc="upper left"); a.set_title("Profit, £1,000 in each strategy", loc="left", weight="bold", fontsize=14)
b.fill_between(dd.index, dd, 0, color=BL, alpha=.35, lw=0); b.plot(dd.index, dd, color=BL, lw=1); b.set_title("How far below its best point (Suggested 5, with open wick trades)", loc="left", weight="bold")
b.annotate(f"−£{-dd.min():.0f}, {dd.idxmin():%-d %b %Y}", (dd.idxmin(), dd.min()), xytext=(8, 2), textcoords="offset points")
for x in (a, b):
    x.grid(axis="y", color=GRID, lw=.8); x.xaxis.set_major_locator(mdates.YearLocator()); x.xaxis.set_major_formatter(mdates.DateFormatter("%Y")); x.yaxis.set_major_formatter(lambda v, _: f"{'−' if v < 0 else ''}£{abs(v):,.0f}"); x.tick_params(length=0); [x.spines[k].set_visible(False) for k in ("top", "right", "left")]
f.text(.125, .045, "Backtest, Jan 2023 to Nov 2026, after costs, profits not reinvested. Open losses on BTC trades not shown.", color=MUT, fontsize=9.5); f.savefig(H + "/five_curve.png", dpi=150, bbox_inches="tight", facecolor="white")
