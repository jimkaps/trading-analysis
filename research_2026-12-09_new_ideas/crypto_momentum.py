"""Idea 1: crypto cross-sectional momentum (relative strength between coins) (9 Dec 2026).

Universe every Binance spot *USDT coin ever listed, delisted ones included (LUNA, FTT, ...), daily
        bars Aug 2017 - Nov 2026 (fetch_crypto.py universe). No survivor bias: at each rebalance the
        eligible coins are the top U by mean daily USDT volume over the previous 30 days, with at
        least L + 30 days of history.
Rule    every R days at the daily close: rank eligible coins by return over L days ending `skip`
        days ago. long = hold the top K equal weight. longshort = top K long, bottom K short,
        0.5 of the account each side. Trend filter: hold only while BTC close > its n-day average
        at the rebalance (n = 0 means no filter). Weights drift between rebalances (marked daily).
        A coin that stops trading is exited at its last close.
Grid    U 20/50, L 7/14/30/60/90/180, skip 0/7, K 3/5/10, R 7/30, filter 0/50/100/200,
        mode long/longshort = 1,152 cells.
Costs   0.15% per unit of turnover (0.10% taker + 0.05% slippage). longshort also pays 5%/yr on
        gross exposure (perp funding / borrow, rough). long-only is spot, no funding.
Periods IS 2018-2021, OOS 2022 - Nov 2026. Pick = best IS t-stat of daily returns.
Luck    for each (U, K, R, filter) the same rule with K RANDOM eligible coins instead of the top-ranked,
        100 runs; a cell is judged against random picks with the same settings. Benchmarks: BTC
        buy & hold and BTC with the same trend filter.

Usage: python crypto_momentum.py UNIVERSE_DIR OUT_DIR
"""
import sys, os, glob, itertools
import numpy as np
import pandas as pd
from common import daily_stats, flatten, summarise_grid, pct

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PER = [("2018-01-01", "2021-12-31", "IS"), ("2022-01-01", "2026-11-30", "OOS")]
FEE = 0.0015
LS_FUND = 0.05 / 365
rng = np.random.default_rng(3)


def load():
    cl, qv = {}, {}
    for f in glob.glob(f"{SRC}/*_1d.csv"):
        s = os.path.basename(f)[:-7]
        d = pd.read_csv(f, index_col=0)
        d.index = pd.to_datetime(d.index, utc=True, format="ISO8601").floor("1D").tz_localize(None)
        d = d[~d.index.duplicated()]
        # a gap of 3+ days means delisted and relisted (often redenominated: COCOS, DREP, LUNA 2.0):
        # treat each stretch as its own coin, so no fake jump bridges the gap
        seg = (d.index.to_series().diff().dt.days > 2).cumsum()
        for k, part in d.groupby(seg):
            if len(part) >= 60:
                name = s if k == 0 else f"{s}_{k + 1}"
                cl[name], qv[name] = part.close, part.quote_volume
    C = pd.DataFrame(cl).sort_index()
    V = pd.DataFrame(qv).reindex(C.index)
    C = C.loc["2017-08-17":"2026-11-30"]
    V = V.loc[C.index]
    return C, V


C_raw, V = load()
alive = C_raw.notna()
C = C_raw.ffill(limit=None)            # frozen after delisting -> exit at the last close
started = C_raw.notna().cumsum() > 0
C = C.where(started)
last_valid = C_raw.apply(lambda s: s.last_valid_index())
age = C_raw.notna().cumsum()
vol30 = V.fillna(0).rolling(30, min_periods=20).mean()
dates = C.index
P = C.values
btc = C["BTCUSDT"]


VOL30, ALIVE, AGE = vol30.values, alive.values, age.values


def eligible(i, U, L):
    v = VOL30[i].copy()
    ok = ALIVE[i] & (AGE[i] >= L + 30)
    v[~ok] = -1
    top = np.argsort(-v)[:U]
    return top[v[top] > 0]


def run(U, L, skip, K, R, filt, mode, random_pick=False, seed=None):
    """Daily strategy returns (Series)."""
    rg = np.random.default_rng(seed)
    ret = np.zeros(len(dates))
    start = 200 + 30
    w_prev = {}
    trend = (btc > btc.rolling(filt).mean()).values if filt else np.ones(len(dates), bool)
    i = start
    while i < len(dates) - 1:
        j = min(i + R, len(dates) - 1)
        el = eligible(i, U, L)
        longs, shorts = [], []
        if trend[i] and len(el) >= 2 * K:
            if random_pick:
                pick = rg.permutation(el)
                longs, shorts = pick[:K], pick[K:2 * K]
            else:
                a, b_ = i - skip, i - skip - L
                r = P[a, el] / P[b_, el] - 1
                ok = ~np.isnan(r)
                el2, r = el[ok], r[ok]
                order = np.argsort(-r)
                longs, shorts = el2[order[:K]], el2[order[-K:]]
        w = {}
        if mode == "long":
            for c in longs: w[c] = 1.0 / K
        else:
            for c in longs: w[c] = 0.5 / K
            for c in shorts: w[c] = w.get(c, 0) - 0.5 / K
        turnover = sum(abs(w.get(c, 0) - w_prev.get(c, 0)) for c in set(w) | set(w_prev))
        # mark to market i -> j with drifting weights
        if w:
            cs = np.array(list(w)); ws = np.array([w[c] for c in cs])
            rel = P[i:j + 1, cs] / P[i, cs]                     # (days, coins)
            val = 1 + (rel - 1) @ ws
            val = np.maximum(val, 0)
            dr = val[1:] / np.maximum(val[:-1], 1e-12) - 1
            if mode == "longshort":
                dr = dr - LS_FUND * np.abs(ws).sum()
            ret[i + 1:j + 1] = dr
            # drifted weights at j (for next turnover)
            wj = ws * rel[-1] / max(val[-1], 1e-12)
            w_prev = dict(zip(cs, wj))
        else:
            w_prev = {}
        ret[i + 1] -= FEE * turnover
        i = j
    return pd.Series(ret, index=dates).iloc[start + 1:]


GRID = list(itertools.product([20, 50], [7, 14, 30, 60, 90, 180], [0, 7], [3, 5, 10], [7, 30], [0, 50, 100, 200], ["long", "longshort"]))

if __name__ == "__main__":
    lines = [f"{C.shape[1]} coins loaded; eligible counts at 2018-06-01 / 2022-06-01 / 2026-06-01: "
             + ", ".join(str(int((alive.loc[d] & (vol30.loc[d] > 0)).sum())) for d in ["2018-06-01", "2022-06-01", "2026-06-01"])]
    rows = []
    for U, L, skip, K, R, filt, mode in GRID:
        r = run(U, L, skip, K, R, filt, mode)
        rows.append(dict(U=U, L=L, skip=skip, K=K, R=R, filt=filt, mode=mode, **flatten(daily_stats(r, PER))))
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/crypto_momentum_grid.csv", index=False)
    # benchmarks
    bh = btc.pct_change().loc["2017-09-01":]
    lines.append("\nBenchmarks (daily, compounded):")
    for filt in [0, 50, 100, 200]:
        tr = (btc > btc.rolling(filt).mean()).shift(1) if filt else pd.Series(True, index=btc.index)
        x = (bh * tr.reindex(bh.index).fillna(False).astype(float))
        sw = tr.astype(float).diff().abs().reindex(bh.index).fillna(0) * 0.0015
        st = daily_stats(x - sw, PER)
        lines.append(f"  BTC {'buy & hold' if not filt else f'> {filt}-day avg (daily check)'}: " + "  ".join(
            f"{p}: CAGR {st[p]['cagr']:.0%} Sharpe {st[p]['sharpe']:.2f} DD {st[p]['dd']:.0%}" for p in st))
    for mode in ["long", "longshort"]:
        sub = res[res["mode"] == mode]
        best, rob = summarise_grid(sub, "IS", ["OOS"])
        lines.append(f"\n=== {mode}: {len(sub)} cells ===")
        lines.append(f"Best IS cell: U={best.U} L={best.L} skip={best.skip} K={best.K} R={best.R} filter={best.filt}")
        for p in ["IS", "OOS"]:
            lines.append(f"  {p}: CAGR {best[p+'_cagr']:.0%} Sharpe {best[p+'_sharpe']:.2f} DD {best[p+'_dd']:.0%} t {best[p+'_t']:.2f} yrs_up {best[p+'_yrs_up']}")
        lines.append("  robustness: " + ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in rob.items()))
        top = sub.sort_values("IS_t", ascending=False).head(10)
        lines.append("  top-10 IS cells:\n" + top[["U", "L", "skip", "K", "R", "filt", "IS_cagr", "IS_sharpe", "IS_dd", "OOS_cagr", "OOS_sharpe", "OOS_dd"]].round(2).to_string(index=False))
        for fl in [0, 50, 100, 200]:
            s2 = sub[sub.filt == fl]
            lines.append(f"  filter {fl}: median OOS Sharpe {s2.OOS_sharpe.median():.2f}, share OOS CAGR > 0 {(s2.OOS_cagr > 0).mean():.0%}")
    # luck: random picks with the same settings, for the long-only best cell and the top-10 long cells
    lines.append("\nLUCK: ranked picks vs 100 random-pick runs with the same U, K, R, filter (long only):")
    sub = res[res["mode"] == "long"].sort_values("IS_t", ascending=False).head(10)
    cache = {}
    for _, c in sub.iterrows():
        key = (c.U, c.K, c.R, c.filt)
        if key not in cache:
            sims = [daily_stats(run(c.U, 30, 0, c.K, c.R, c.filt, "long", True, seed=s), PER) for s in range(100)]
            cache[key] = pd.DataFrame([flatten(s) for s in sims])
        rd = cache[key]
        lines.append(f"  U={c.U} L={c.L} skip={c.skip} K={c.K} R={c.R} filt={c.filt}: "
                     f"IS Sharpe {c.IS_sharpe:.2f} (random median {rd.IS_sharpe.median():.2f}, {(rd.IS_sharpe >= c.IS_sharpe).mean():.0%} of random >=) | "
                     f"OOS Sharpe {c.OOS_sharpe:.2f} (random median {rd.OOS_sharpe.median():.2f}, {(rd.OOS_sharpe >= c.OOS_sharpe).mean():.0%} of random >=)")
    txt = "\n".join(lines)
    print(txt)
    open(f"{OUT}/crypto_momentum_output.txt", "w").write(txt)
