"""Gate evaluation, sensitivity, per-year and diagnostics for gap 8 (PREREG.md). Writes analysis.txt."""
import io
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
buf = io.StringIO()
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)


def out(*a):
    print(*a)
    print(*a, file=buf)


def stats(d):
    n = len(d)
    m = d.mean()
    s = d.std(ddof=1)
    t = m / s * math.sqrt(n) if s > 0 else float("nan")
    p = 0.5 * math.erfc(t / math.sqrt(2))  # one-sided, normal approx
    return n, m, t, p


PRIMARY = {"E": "k0_T1", "U": "k0_T1", "I": "k0_W1600"}
NAMES = {"E": "(a) preset E", "U": "(b) user's London ORB", "I": "(c) IBS-both"}

T = pd.read_csv(f"{HERE}/trades_thr1_fb1.csv", parse_dates=["date"])
T["diff"] = T.pnl - T.base
T["skip"] = T["var"].str.contains("skip")
D = T[T.win == "D_2020_22"]
V = T[T.win.isin(["V1_2014_19", "V2_2023"])]

for s in "EUI":
    out(f"\n==================== {NAMES[s]} ====================")
    base = T[(T.strat == s) & (T["var"] == "base")]
    for w, g in base.groupby("win"):
        out(f"baseline {w}: n {len(g)}, mean ${g.base.mean():.2f}/trade per MNQ, total ${g.base.sum():,.0f}")
    dm = D[(D.strat == s) & (~D.skip) & (D["var"] != "base")].groupby("var")["diff"].mean()
    sec = dm.idxmax()
    dms = D[(D.strat == s) & (D.skip)].groupby("var")["diff"].mean()
    for label, v in [("PRIMARY", PRIMARY[s]), ("SECONDARY (best never-skip on design)", sec),
                     ("best SKIP variant on design (report only)", dms.idxmax())]:
        g = T[(T.strat == s) & (T["var"] == v)]
        nd, md, td, _ = stats(g[g.win == "D_2020_22"]["diff"])
        nv, mv, tv, pv = stats(g[g.win.isin(["V1_2014_19", "V2_2023"])]["diff"])
        m1 = g[g.win == "V1_2014_19"]["diff"].mean()
        m2 = g[g.win == "V2_2023"]["diff"].mean()
        if md <= 0 or mv <= 0:
            verdict = "DON'T"
        elif pv <= 0.05 and mv >= 0.5 * md and m1 > 0 and m2 > 0:
            verdict = "ADOPT (gate passed)"
        else:
            verdict = "INCONCLUSIVE"
        fr = (g[g.win == "D_2020_22"].status == "filled").mean()
        out(f"{label}: {v} | design fill {fr:.0%} diff ${md:+.2f} (t {td:+.2f}) | validation pooled n {nv} "
            f"diff ${mv:+.2f} (t {tv:+.2f}, p1 {pv:.3f}); V1 ${m1:+.2f}, V2 ${m2:+.2f} -> {verdict}")
        g2 = g.assign(year=g.date.dt.year)
        out("   diff by year: " + ", ".join(f"{y}: {x:+.2f}" for y, x in g2.groupby("year")["diff"].mean().items()))

# missed-winner effect (all windows pooled, primary + skip variants)
out("\n==================== missed-winner / adverse-selection detail (all windows) ====================")
for s in "EUI":
    for v in [PRIMARY[s], PRIMARY[s].replace("T1", "Tskip").replace("W1600", "Wskip")]:
        g = T[(T.strat == s) & (T["var"] == v)]
        f = g.status == "filled"
        out(f"{NAMES[s]} {v}: filled {f.mean():.0%}: baseline P&L of filled trades ${g.base[f].mean():+.2f}, "
            f"of unfilled ${g.base[~f].mean():+.2f}; variant gain on filled ${g['diff'][f].mean():+.2f}, "
            f"on unfilled ${g['diff'][~f].mean():+.2f}"
            + (f"; fallback paid {g.adverse_pts[g.status == 'fallback'].mean():.2f} pts above the limit"
               if (g.status == "fallback").any() else ""))

# sensitivity
out("\n==================== sensitivity: mean diff $/trade, design | validation pooled ====================")
rows = []
for tag, lab in [("thr0_fb1", "touch fill (optimistic, not prereg)"), ("thr1_fb1", "1 tick through (main)"),
                 ("thr4_fb1", "4 ticks through"), ("thr1_fb2", "1 tick through, fallback 2 ticks")]:
    X = pd.read_csv(f"{HERE}/trades_{tag}.csv")
    X["diff"] = X.pnl - X.base
    for s in "EUI":
        xs = X[(X.strat == s) & (X["var"] != "base") & ~X["var"].str.contains("skip")]
        best_d = xs[xs.win == "D_2020_22"].groupby("var")["diff"].mean()
        best_v = xs[xs.win != "D_2020_22"].groupby("var")["diff"].mean()
        p = xs[xs["var"] == PRIMARY[s]]
        rows.append(dict(model=lab, strat=s,
                         primary_D=p[p.win == "D_2020_22"]["diff"].mean(), primary_V=p[p.win != "D_2020_22"]["diff"].mean(),
                         best_never_skip_D=f"{best_d.idxmax()} {best_d.max():+.2f}",
                         its_V=best_v[best_d.idxmax()], max_V_any_never_skip=best_v.max()))
out(pd.DataFrame(rows).round(2).to_string(index=False))

# diagnostic 1: last-minute drift on IBS days
out("\n==================== diagnostic: IBS days, price path around the close (points) ====================")
IDX = "C:/Users/jimka/work/nq-es-edge-search/data/idx"
m1 = pd.concat([pd.read_pickle(f"{IDX}/USATECHIDXUSD_{y}_m1.pkl") for y in range(2014, 2024)])
ny = m1.index.tz_convert("America/New_York")
m1["nmin"] = ny.hour * 60 + ny.minute
m1["ndate"] = pd.to_datetime(ny.date)
cl = m1[m1.nmin.isin([945, 958, 959, 974])].pivot_table(index="ndate", columns="nmin", values="c")
ib = T[(T.strat == "I") & (T["var"] == "base")].date
sig = cl.index.isin(ib)
for lab, msk in [("IBS signal days", sig), ("all other days", ~sig)]:
    c = cl[msk]
    out(f"{lab} (n {msk.sum()}): 15:45->15:58 {(c[958]-c[945]).mean():+.2f}, 15:58->15:59 close "
        f"{(c[959]-c[958]).mean():+.2f}, 16:00->16:14 {(c[974]-c[959]).mean():+.2f}")

# diagnostic 2: CFD vs NQ futures 5-minute ranges, 2022-2023 (only ranges compared; futures file back-adjusted)
fut = pd.read_csv("C:/Users/jimka/work/nq-es-edge-search/data/nq5m_fut.cv", sep=r"\s+", header=None,
                  names=["t", "o", "h", "l", "c", "x"])
fut.index = pd.to_datetime(fut.t, unit="s", utc=True)
fut = fut[(fut.index >= "2022-01-01") & (fut.index < "2024-01-01")]
cfd = m1[(m1.index >= "2022-01-01") & (m1.index < "2024-01-01")]
c5 = cfd.resample("5min", label="left", closed="left").agg({"h": "max", "l": "min", "c": "last"}).dropna()
j = c5.join(fut[["h", "l", "c"]], rsuffix="_f", how="inner")
nyj = j.index.tz_convert("America/New_York")
tod = nyj.hour * 60 + nyj.minute
for lab, msk in [("London 03:00-09:30 NY", (tod >= 180) & (tod < 570)), ("NY 09:30-16:00", (tod >= 570) & (tod < 960))]:
    x = j[msk]
    rc, rf = (x.h - x.l), (x.h_f - x.l_f)
    out(f"5m range {lab}: CFD median {rc.median():.2f} pts, NQ futures median {rf.median():.2f} pts, "
        f"ratio {(rc / rf).median():.2f}; corr of 5m close changes {x.c.diff().corr(x.c_f.diff()):.3f} (n {len(x)})")

open(f"{HERE}/analysis.txt", "w").write(buf.getvalue())
