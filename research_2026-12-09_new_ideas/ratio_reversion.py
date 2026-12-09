"""Idea 5: ETH/BTC (and other coin/BTC) ratio mean reversion, and its opposite, ratio breakout (9 Dec 2026).

Data    Binance spot X/BTC 4h bars (ETHBTC from Aug 2017; 14 more pairs as an out-of-market check),
        fetch_crypto.py pairs. 1d bars = the 4h bars resampled.
Signal  z = (log ratio - mean of last n bars) / sd of last n bars, at each bar close.
        revert: z > z_in -> short the coin / long BTC; z < -z_in -> long the coin / short BTC.
        follow: the opposite side (ratio breakout / relative trend).
        Exit at the close when z is back inside +-z_out (revert) or falls back inside +-z_out
        (follow), or after max_hold bars.
Grid    tf 4h/1d, n 20/50/100/200, z_in 1.5/2/2.5/3, z_out 0/0.5/1, max_hold 6/18/42/90 bars,
        mode revert/follow = 768 cells per pair.
Costs   two perp legs, dollar-neutral: ETH 0.32% a round trip (0.06% taker + 0.02% slip per leg per
        side), other coins 0.38% (0.05% slippage on the coin leg). Funding of the two legs assumed to net out.
Periods IS Aug 2017 - 2021, OOS 2022 - Nov 2026 on ETHBTC. Pick = best IS t with >= 30 IS trades;
        then checked on OOS and on the 14 other pairs (OOS period).
Luck    the full ETHBTC grid on 50 random-walk copies of the ratio (the 4h log changes shuffled in
        time, which keeps their size distribution and removes any mean reversion or trend).

Usage: python ratio_reversion.py PAIRS_DIR OUT_DIR
"""
import sys, os, glob, itertools
import numpy as np
import pandas as pd
from numba import njit
from common import trade_stats, flatten, summarise_grid, tstat, pct

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PER = [("2017-08-01", "2021-12-31", "IS"), ("2022-01-01", "2026-11-30", "OOS")]
GRID = list(itertools.product(["4h", "1d"], [20, 50, 100, 200], [1.5, 2.0, 2.5, 3.0], [0.0, 0.5, 1.0], [6, 18, 42, 90], ["revert", "follow"]))
rng = np.random.default_rng(21)


def load(sym):
    d = pd.read_csv(f"{SRC}/{sym}_4h.csv", index_col=0)
    d.index = pd.to_datetime(d.index, utc=True, format="ISO8601").floor("4h")
    return d[~d.index.duplicated()].close


@njit(cache=True)
def sim(lr, z, z_in, z_out, max_hold, follow, cost):
    n = len(lr)
    rets = np.empty(n); exits = np.empty(n, np.int64); k = 0
    pos = 0; ent = 0
    for i in range(n):
        if np.isnan(z[i]):
            continue
        if pos != 0:
            held = i - ent
            done = held >= max_hold
            if not done:
                if follow:
                    done = (pos > 0 and z[i] < z_out) or (pos < 0 and z[i] > -z_out)
                else:
                    done = (pos > 0 and z[i] > -z_out) or (pos < 0 and z[i] < z_out)
            if done:
                rets[k] = pos * (np.exp(lr[i] - lr[ent]) - 1) - cost
                exits[k] = i; k += 1; pos = 0
        if pos == 0:
            if z[i] > z_in:
                pos = 1 if follow else -1; ent = i
            elif z[i] < -z_in:
                pos = -1 if follow else 1; ent = i
    return rets[:k], exits[:k]


def zscore(lr, n):
    s = pd.Series(lr)
    m, sd = s.rolling(n).mean(), s.rolling(n).std()
    return ((s - m) / sd).values


def series(close, tf):
    c = close if tf == "4h" else close.resample("1D").last().dropna()
    return np.log(c.values), c.index


def grid(close, cost, full=True, lr_override=None):
    out = []
    cache = {}
    for tf, n, zi, zo, mh, mode in GRID:
        if tf not in cache:
            lr, idx = series(close, tf)
            if lr_override is not None:
                lr = lr_override[tf]
            cache[tf] = (lr, idx, {})
        lr, idx, zc = cache[tf]
        if n not in zc:
            zc[n] = zscore(lr, n)
        r, ex = sim(lr, zc[n], zi, zo, mh, mode == "follow", cost)
        if full:
            st = trade_stats(pd.Series(r, index=idx[ex]), PER)
            out.append(dict(tf=tf, n=n, z_in=zi, z_out=zo, max_hold=mh, mode=mode, **flatten(st)))
        else:
            t_ = idx[ex]
            row = []
            for lo, hi, _ in PER:
                m = (t_ >= pd.Timestamp(lo, tz="UTC")) & (t_ <= pd.Timestamp(hi, tz="UTC"))
                x = r[m]; row += [len(x), tstat(x), x.mean() if len(x) else np.nan]
            out.append(row)
    return pd.DataFrame(out) if full else np.array(out)


if __name__ == "__main__":
    eth = load("ETHBTC")
    res = grid(eth, 0.0032)
    res.to_csv(f"{OUT}/ratio_grid_ETHBTC.csv", index=False)
    best, rob = summarise_grid(res, "IS", ["OOS"], min_n=30)
    lines = [f"=== ETHBTC: {len(res)} cells, {eth.index[0].date()} - {eth.index[-1].date()} ==="]
    lines.append(f"Best IS cell: tf={best.tf} n={best.n} z_in={best.z_in} z_out={best.z_out} max_hold={best.max_hold} mode={best['mode']}")
    for p in ["IS", "OOS"]:
        lines.append(f"  {p}: n={best[p+'_n']:.0f} mean={pct(best[p+'_mean'])} t={best[p+'_t']:.2f} win={best[p+'_win']:.2f} "
                     f"$/yr on $10k={best[p+'_pnl_yr']:.0f} dd=${best[p+'_dd']:.0f} yrs_up={best[p+'_yrs_up']}")
    lines.append("  robustness: " + ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in rob.items()))
    for md in ["revert", "follow"]:
        sub = res[(res["mode"] == md) & (res.IS_n >= 30)]
        lines.append(f"  {md}: cells positive IS {(sub.IS_mean > 0).mean():.0%}, OOS {(sub.OOS_mean > 0).mean():.0%}; median t IS {sub.IS_t.median():.2f}, OOS {sub.OOS_t.median():.2f}")
    top = res[res.IS_n >= 30].sort_values("IS_t", ascending=False).head(10)
    lines.append("  top-10 IS cells:\n" + top[["tf", "n", "z_in", "z_out", "max_hold", "mode", "IS_n", "IS_t", "IS_mean", "OOS_n", "OOS_t", "OOS_mean"]].round(4).to_string(index=False))
    # other pairs: the ETH pick, and the share of the grid positive per pair (OOS)
    lines.append("\nOther pairs (cost 0.38%): the ETHBTC pick on each pair, and the share of all cells positive")
    picks = []
    for f in sorted(glob.glob(f"{SRC}/*_4h.csv")):
        sym = os.path.basename(f)[:-7]
        if sym == "ETHBTC":
            continue
        c = load(sym)
        g = grid(c, 0.0038)
        g.to_csv(f"{OUT}/ratio_grid_{sym}.csv", index=False)
        row = g[(g.tf == best.tf) & (g.n == best.n) & (g.z_in == best.z_in) & (g.z_out == best.z_out) & (g.max_hold == best.max_hold) & (g["mode"] == best["mode"])].iloc[0]
        allp = pd.concat([g.IS_mean, g.OOS_mean]).dropna()
        picks.append(row.OOS_mean)
        lines.append(f"  {sym:8s} from {c.index[0].date()}: pick OOS n={row.OOS_n:.0f} mean={pct(row.OOS_mean)} t={row.OOS_t:.2f} | IS n={row.IS_n:.0f} t={row.IS_t:.2f} | "
                     f"cells positive IS {(g.IS_mean > 0).mean():.0%} OOS {(g.OOS_mean > 0).mean():.0%}")
    lines.append(f"  pick positive OOS on {np.sum(np.array(picks) > 0)}/{len(picks)} other pairs")
    # luck
    lr4, idx4 = series(eth, "4h")
    d = np.diff(lr4)
    pl = []
    for _ in range(50):
        sh = np.concatenate([[lr4[0]], lr4[0] + np.cumsum(rng.permutation(d))])
        s4 = pd.Series(np.exp(sh), index=idx4)
        lr1 = np.log(s4.resample("1D").last().dropna().values)
        a = grid(eth, 0.0032, full=False, lr_override={"4h": sh, "1d": lr1})
        a = a[a[:, 0] >= 30]
        b_ = a[np.argmax(a[:, 1])]
        pl.append((b_[1], b_[4], b_[5]))
    pl = pd.DataFrame(pl, columns=["IS_t", "OOS_t", "OOS_mean"])
    pl.to_csv(f"{OUT}/ratio_placebo_ETHBTC.csv", index=False)
    lines.append(f"\nLUCK (50 random-walk copies of ETHBTC): best-IS t real={best.IS_t:.2f} vs placebo median {pl.IS_t.median():.2f}, "
                 f"95th pct {pl.IS_t.quantile(.95):.2f}; share >= real {(pl.IS_t >= best.IS_t).mean():.2f}; placebo picks OOS t median {pl.OOS_t.median():.2f} vs real {best.OOS_t:.2f}")
    txt = "\n".join(lines)
    print(txt)
    open(f"{OUT}/ratio_output.txt", "w").write(txt)
