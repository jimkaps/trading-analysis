"""Idea 2: month-end pension / balanced-fund rebalancing flow (9 Dec 2026).

Hypothesis (Harvey et al. style): when stocks have beaten bonds month-to-date, balanced funds sell
stocks in the last days of the month (stocks weak), and buy when stocks lagged (stocks strong).

Signal  rel = stocks MTD total return - bonds MTD total return, using closes up to the day BEFORE
        entry (strict: nothing from the entry day). Stocks = VFINX (S&P 500 fund), bonds = VUSTX
        (long Treasury fund), both Yahoo adjusted closes, 1986-2026.
Trade   Nasdaq-100 (^NDX price, the US Tech 100 CFD proxy); ^GSPC as a second market.
        Enter at the close N trading days before the last trading day of the month, exit at the
        close of last day + off. rel > +thr -> short; rel < -thr -> long (side = both / long / short).
Grid    N 1..8, off -3..+3 (exit after entry), thr 0/1/2/3/5%, side 3, months all / quarter-ends.
Costs   Trading 212 CFD: 0.03% a round trip (spread + manual slippage), financing per calendar
        night: longs 3-month T-bill + 2.5%/yr, shorts 2.5%/yr; 0.5% FX on each trade's P&L.
Periods IS 1986-06..2005, OOS1 2006-2015, OOS2 2016-2026. Pick = best IS t with >= 40 IS trades.
Luck    200 shuffles of the monthly signal across months (keeps every month-end return, breaks the
        link to the stock-vs-bond signal); full grid re-run on each.

Usage: python month_end_rebalance.py YF_DIR OUT_DIR
"""
import sys, itertools, os
import numpy as np
import pandas as pd
from common import trade_stats, flatten, summarise_grid, tstat, pct

YF, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PER = [("1986-06-01", "2005-12-31", "IS"), ("2006-01-01", "2015-12-31", "OOS1"), ("2016-01-01", "2026-12-31", "OOS2")]
COST, FX = 0.0003, 0.005
rng = np.random.default_rng(9)


def yf(name, col="Adj Close"):
    d = pd.read_csv(f"{YF}/{name}.csv", header=[0, 1], index_col=0, parse_dates=True)
    return d[col].iloc[:, 0].dropna()


stk, bnd, irx = yf("VFINX"), yf("VUSTX"), yf("IRX", "Close")


def build(trade_px):
    px = trade_px.loc["1986-05-01":]
    days = px.index
    s = stk.reindex(days).ffill(); b = bnd.reindex(days).ffill()
    rate = (irx.reindex(days).ffill() / 100).fillna(0.03)
    month = days.to_period("M")
    rows = []
    for m, grp in pd.Series(np.arange(len(days)), index=days).groupby(month):
        last = grp.iloc[-1]
        prev_end = grp.iloc[0] - 1                          # last day of the previous month
        if prev_end < 0 or last + 3 >= len(days):
            continue
        for N in range(1, 9):
            e = last - N
            if e <= prev_end + 1:
                continue
            sig_day = e - 1                                  # strict: signal from the day before entry
            rel = (s.iloc[sig_day] / s.iloc[prev_end] - 1) - (b.iloc[sig_day] / b.iloc[prev_end] - 1)
            for off in range(-3, 4):
                x = last + off
                if x <= e:
                    continue
                g = px.iloc[x] / px.iloc[e] - 1
                nights = (days[x] - days[e]).days
                fl = (rate.iloc[e] + 0.025) / 365 * nights
                fs = 0.025 / 365 * nights
                rows.append((m, N, off, days[x], rel, g, fl, fs, m.month % 3 == 0))
    return pd.DataFrame(rows, columns=["m", "N", "off", "exit", "rel", "g", "fl", "fs", "qend"])


def net(df, sidesign):
    g = df.g * sidesign
    fin = np.where(sidesign > 0, df.fl, df.fs)
    return g - COST - fin - FX * np.abs(g)


GRID = list(itertools.product(range(1, 9), range(-3, 4), [0, .01, .02, .03, .05], ["both", "long", "short"], ["all", "qend"]))


def run_grid(T, rel):
    """T: trades table; rel: signal array aligned with T rows (allows shuffles)."""
    out = []
    key = T.groupby(["N", "off"]).indices
    for N, off, thr, side, mon in GRID:
        if (N, off) not in key:
            continue
        ix = key[(N, off)]
        d = T.iloc[ix]; r = rel[ix]
        sign = np.where(r < -thr, 1, np.where(r > thr, -1, 0))
        if side == "long": sign = np.where(sign > 0, 1, 0)
        if side == "short": sign = np.where(sign < 0, -1, 0)
        if mon == "qend": sign = np.where(d.qend.values, sign, 0)
        m = sign != 0
        if m.sum() < 5:
            continue
        rr = pd.Series(net(d[m], sign[m]).values, index=pd.DatetimeIndex(d.exit[m].values))
        st = trade_stats(rr.sort_index(), PER)
        out.append(dict(N=N, off=off, thr=thr, side=side, months=mon, **flatten(st)))
    return pd.DataFrame(out)


def fast_grid(T, rel, key, per_ix):
    """Same cells as run_grid, only n / t / mean per period (for the placebo loop)."""
    out = []
    for N, off, thr, side, mon in GRID:
        if (N, off) not in key:
            continue
        ix = key[(N, off)]; r = rel[ix]
        sign = np.where(r < -thr, 1, np.where(r > thr, -1, 0))
        if side == "long": sign = np.where(sign > 0, 1, 0)
        if side == "short": sign = np.where(sign < 0, -1, 0)
        if mon == "qend": sign = np.where(T.qend.values[ix], sign, 0)
        g = T.g.values[ix] * sign
        n_ = g - COST - np.where(sign > 0, T.fl.values[ix], T.fs.values[ix]) - FX * np.abs(g)
        row = []
        for p in per_ix:
            x = n_[(sign != 0) & p[ix]]
            row += [len(x), tstat(x), x.mean() if len(x) else np.nan]
        out.append(row)
    return np.array(out)


def placebo_best(T, reps=200):
    """Shuffle the signal across months: each month gets another month's rel values."""
    months = T.m.unique()
    key = T.groupby(["N", "off"]).indices
    ex = pd.DatetimeIndex(T.exit)
    per_ix = [np.asarray((ex >= lo) & (ex <= hi)) for lo, hi, _ in PER]
    rel_by = T.set_index(["m", "N"]).rel.groupby(level=[0, 1]).first()
    best = []
    for _ in range(reps):
        perm = dict(zip(months, rng.permutation(months)))
        rel = np.array([rel_by.get((perm[m], N), np.nan) for m, N in zip(T.m, T.N)])
        rel = np.where(np.isnan(rel), 0.0, rel)
        a = fast_grid(T, rel, key, per_ix)
        a = a[a[:, 0] >= 40]
        b = a[np.argmax(a[:, 1])]
        best.append((b[1], b[4], b[7], b[5], b[8]))
    return pd.DataFrame(best, columns=["IS_t", "OOS1_t", "OOS2_t", "OOS1_mean", "OOS2_mean"])


if __name__ == "__main__":
    lines = []
    for name, px in [("NDX", yf("NDX", "Close")), ("GSPC", yf("GSPC", "Close"))]:
        T = build(px)
        res = run_grid(T, T.rel.values)
        res.to_csv(f"{OUT}/month_end_grid_{name}.csv", index=False)
        best, rob = summarise_grid(res, "IS", ["OOS1", "OOS2"], min_n=40)
        lines.append(f"\n=== {name}: {len(res)} cells ===")
        lines.append(f"Best IS cell: N={best.N} off={best.off} thr={best.thr} side={best.side} months={best.months}")
        for p in ["IS", "OOS1", "OOS2"]:
            lines.append(f"  {p}: n={best[p+'_n']:.0f} mean={pct(best[p+'_mean'])} t={best[p+'_t']:.2f} "
                         f"win={best[p+'_win']:.2f} £/yr(£10k)={best[p+'_pnl_yr']:.0f} dd=£{best[p+'_dd']:.0f} yrs_up={best[p+'_yrs_up']}")
        lines.append("  robustness: " + ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in rob.items()))
        top = res[res.IS_n >= 40].sort_values("IS_t", ascending=False).head(10)
        lines.append("  top-10 IS cells:\n" + top[["N", "off", "thr", "side", "months", "IS_n", "IS_t", "OOS1_t", "OOS2_t", "OOS1_mean", "OOS2_mean"]].round(4).to_string(index=False))
        # also: best cell in each OOS period on its own (shows how much hindsight would find)
        for p in ["OOS1", "OOS2"]:
            hb = res[res[p + "_n"] >= 20].sort_values(p + "_t", ascending=False).iloc[0]
            lines.append(f"  hindsight best in {p}: t={hb[p+'_t']:.2f} (its IS t={hb.IS_t:.2f})")
        if name == "NDX":
            pl = placebo_best(T)
            pl.to_csv(f"{OUT}/month_end_placebo_NDX.csv", index=False)
            lines.append(f"  LUCK (200 signal shuffles): best-IS t real={best.IS_t:.2f} vs placebo median {pl.IS_t.median():.2f}, "
                         f"95th pct {pl.IS_t.quantile(.95):.2f}; share of placebos >= real: {(pl.IS_t >= best.IS_t).mean():.2f}")
            lines.append(f"  placebo picks OOS1 t median {pl.OOS1_t.median():.2f}, OOS2 t median {pl.OOS2_t.median():.2f}; "
                         f"real pick OOS1 t {best.OOS1_t:.2f}, OOS2 t {best.OOS2_t:.2f}; share placebo OOS2 t >= real {(pl.OOS2_t >= best.OOS2_t).mean():.2f}")
    txt = "\n".join(lines)
    print(txt)
    open(f"{OUT}/month_end_output.txt", "w").write(txt)
