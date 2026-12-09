"""Idea 3: options-expiry (opex) week effects on the Nasdaq-100 (9 Dec 2026).

Anchor  monthly opex = third Friday of the month (the trading day before it when that Friday is a
        market holiday, e.g. Good Friday). Quarterly = Mar/Jun/Sep/Dec ("triple witching").
Trade   ^NDX price (US Tech 100 CFD proxy), ^GSPC as a second market. Enter at the close of
        anchor + e trading days, exit at the close h trading days later, long or short.
Grid    e -10..+5, h 1/2/3/5/10, side long/short, months all/quarterly/other = 480 cells.
Costs   Trading 212 CFD (as month_end_rebalance.py): 0.03% a round trip, financing per night
        (longs T-bill + 2.5%/yr, shorts 2.5%/yr), 0.5% FX on P&L.
Periods IS 1986-2005, OOS1 2006-2015, OOS2 2016-2026. Pick = best IS t (>= 40 IS trades).
Luck    200 placebo calendars: each month's anchor moved to a random trading day of that month,
        full grid re-run. This also absorbs plain index drift (long cells win just by being long).

Usage: python opex.py YF_DIR OUT_DIR
"""
import sys, itertools, os
import numpy as np
import pandas as pd
from common import trade_stats, flatten, summarise_grid, tstat, pct

YF, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PER = [("1986-01-01", "2005-12-31", "IS"), ("2006-01-01", "2015-12-31", "OOS1"), ("2016-01-01", "2026-12-31", "OOS2")]
COST, FX = 0.0003, 0.005
rng = np.random.default_rng(11)
GRID = list(itertools.product(range(-10, 6), [1, 2, 3, 5, 10], [1, -1], ["all", "quarterly", "other"]))


def yf(name, col="Close"):
    d = pd.read_csv(f"{YF}/{name}.csv", header=[0, 1], index_col=0, parse_dates=True)
    return d[col].iloc[:, 0].dropna()


irx = yf("IRX")


def opex_anchors(days):
    """Trading-day index of each month's opex."""
    out = []
    s = pd.Series(np.arange(len(days)), index=days)
    for m, grp in s.groupby(days.to_period("M")):
        first = m.to_timestamp()
        fri = first + pd.offsets.Week(weekday=4) if first.weekday() != 4 else first
        third = fri + pd.Timedelta(days=14)
        cand = grp[grp.index <= third]
        if len(cand) and (third - cand.index[-1]).days < 4:
            out.append((m, cand.iloc[-1]))
    return out


def tables(px):
    days = px.index
    v = px.values
    rate = (irx.reindex(days).ffill() / 100).fillna(0.03).values
    return days, v, rate


def cell_returns(days, v, rate, anchors, e, h, side, mon):
    """Net returns (Series indexed by exit date) for one cell, given anchors [(period, idx)]."""
    ent, ext = [], []
    for m, a in anchors:
        if mon == "quarterly" and m.month % 3: continue
        if mon == "other" and not m.month % 3: continue
        i, j = a + e, a + e + h
        if i < 0 or j >= len(v): continue
        ent.append(i); ext.append(j)
    ent, ext = np.array(ent, int), np.array(ext, int)
    if len(ent) == 0:
        return np.array([]), np.array([], dtype="datetime64[ns]")
    g = (v[ext] / v[ent] - 1) * side
    nights = (days[ext] - days[ent]).days.values
    fin = np.where(side > 0, (rate[ent] + 0.025), 0.025) / 365 * nights
    return g - COST - fin - FX * np.abs(g), days[ext].values


def grid(days, v, rate, anchors, full=True):
    out = []
    per_masks = None
    for e, h, side, mon in GRID:
        r, ex = cell_returns(days, v, rate, anchors, e, h, side, mon)
        if full:
            st = trade_stats(pd.Series(r, index=pd.DatetimeIndex(ex)), PER)
            out.append(dict(e=e, h=h, side="long" if side > 0 else "short", months=mon, **flatten(st)))
        else:
            row = []
            for lo, hi, _ in PER:
                x = r[(ex >= np.datetime64(lo)) & (ex <= np.datetime64(hi))]
                row += [len(x), tstat(x), x.mean() if len(x) else np.nan]
            out.append(row)
    return pd.DataFrame(out) if full else np.array(out)


def placebo(days, v, rate, real, reps=200):
    s = pd.Series(np.arange(len(days)), index=days)
    groups = {m: g.values for m, g in s.groupby(days.to_period("M"))}
    best = []
    for _ in range(reps):
        anchors = [(m, rng.choice(groups[m])) for m, _ in real]
        a = grid(days, v, rate, anchors, full=False)
        a = a[a[:, 0] >= 40]
        b = a[np.argmax(a[:, 1])]
        best.append((b[1], b[4], b[7], b[5], b[8]))
    return pd.DataFrame(best, columns=["IS_t", "OOS1_t", "OOS2_t", "OOS1_mean", "OOS2_mean"])


if __name__ == "__main__":
    lines = []
    for name in ["NDX", "GSPC"]:
        px = yf(name).loc["1985-12-01":]
        days, v, rate = tables(px)
        anchors = opex_anchors(days)
        res = grid(days, v, rate, anchors)
        res.to_csv(f"{OUT}/opex_grid_{name}.csv", index=False)
        best, rob = summarise_grid(res, "IS", ["OOS1", "OOS2"], min_n=40)
        lines.append(f"\n=== {name}: {len(res)} cells, {len(anchors)} opex months ===")
        lines.append(f"Best IS cell: e={best.e} h={best.h} side={best.side} months={best.months}")
        for p in ["IS", "OOS1", "OOS2"]:
            lines.append(f"  {p}: n={best[p+'_n']:.0f} mean={pct(best[p+'_mean'])} t={best[p+'_t']:.2f} "
                         f"win={best[p+'_win']:.2f} £/yr(£10k)={best[p+'_pnl_yr']:.0f} dd=£{best[p+'_dd']:.0f} yrs_up={best[p+'_yrs_up']}")
        lines.append("  robustness: " + ", ".join(f"{k}={v_:.2f}" if isinstance(v_, float) else f"{k}={v_}" for k, v_ in rob.items()))
        top = res[res.IS_n >= 40].sort_values("IS_t", ascending=False).head(10)
        lines.append("  top-10 IS cells:\n" + top[["e", "h", "side", "months", "IS_n", "IS_t", "OOS1_t", "OOS2_t", "OOS1_mean", "OOS2_mean"]].round(4).to_string(index=False))
        # the folk claim: week after quarterly opex is weak (short e=0, h=5, quarterly)
        f = res[(res.e == 0) & (res.h == 5) & (res.side == "short") & (res.months == "quarterly")].iloc[0]
        lines.append(f"  folk rule 'short the week after triple witching': IS t {f.IS_t:.2f}, OOS1 t {f.OOS1_t:.2f}, OOS2 t {f.OOS2_t:.2f}")
        if name == "NDX":
            pl = placebo(days, v, rate, anchors)
            pl.to_csv(f"{OUT}/opex_placebo_NDX.csv", index=False)
            lines.append(f"  LUCK (200 random-anchor calendars): best-IS t real={best.IS_t:.2f} vs placebo median {pl.IS_t.median():.2f}, "
                         f"95th pct {pl.IS_t.quantile(.95):.2f}; share placebos >= real {(pl.IS_t >= best.IS_t).mean():.2f}")
            lines.append(f"  placebo picks OOS1 t median {pl.OOS1_t.median():.2f}, OOS2 t median {pl.OOS2_t.median():.2f}; "
                         f"real pick OOS1 t {best.OOS1_t:.2f}, OOS2 t {best.OOS2_t:.2f}")
    txt = "\n".join(lines)
    print(txt)
    open(f"{OUT}/opex_output.txt", "w").write(txt)
