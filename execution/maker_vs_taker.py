"""Maker vs taker entries for the BTC strategies, replayed on Binance BTCUSDT-perp 1-second trade bars.

For each trade from strategies.py the order goes in at the signal bar's close (time T, last price P0).

  taker  : market order at T. Fill = first 1-second close at/after T, plus half the spread against us.
  maker  : post-only limit at L = P0 -/+ (1 tick + offset bps), resting until a timeout.
           Fill rule "through": filled only once a later trade prints 1 tick beyond L (everyone queued at
           L was filled first). "deep": only once a trade prints 2 bp beyond L (very conservative).
           A touch at L alone never counts, so queue position doesn't matter.
           Not filled by the timeout -> "cancel" (no trade) or "chase" (market order at the timeout).
Exits are unchanged (stops / trails / time exits are taker in every variant): a resting buy below the
market always fills before a stop below it, so the exit is the same trade's exit.

Net per trade = direction x (exit / entry - 1) - entry fee - exit fee (taker). Missed trades count 0.
Fees default to Phemex contract base tier: maker 0.01%, taker 0.06%.

Usage: python maker_vs_taker.py [--maker 0.01 --taker 0.06 --spread-bps 0.1]
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd
import polars as pl
from numba import njit

DATA = os.environ.get("EXEC_DATA", "/home/user/data/binance")
TICK = 0.1
OFFSETS = [0.0, 2.0, 5.0, 10.0, 20.0, 40.0]           # bps beyond 1 tick from P0
TIMEOUTS = [10, 60, 300, 900, 3600]                   # seconds
MAXWIN = max(TIMEOUTS)
RULES = {"through": lambda p: TICK - 1e-9,             # a trade 1 tick past the limit
         "deep": lambda p: p * 2e-4}                  # a trade 2 bp past the limit (very conservative)
PERIODS = {"2023-24": (2023, 2024), "2025-26": (2025, 2026)}


def load_1s(months):
    fs = [f"{DATA}/perp_1s_{m}.parquet" for m in months if os.path.exists(f"{DATA}/perp_1s_{m}.parquet")]
    if not fs:
        return None
    d = pl.concat([pl.read_parquet(f, columns=["ts", "low", "high", "close"]) for f in fs]).sort("ts")
    return tuple(d[c].to_numpy() for c in ("ts", "low", "high", "close"))


@njit(cache=True)
def first_fill(ts, lo, hi, i0, T, L, d, beyond, horizon):
    """Seconds after T until a trade prints `beyond` past the limit L (-1 if not within horizon)."""
    n = len(ts)
    i = i0
    while i < n and ts[i] < T + horizon:
        if d > 0:
            hit = lo[i] <= L - beyond
        else:
            hit = hi[i] >= L + beyond
        if hit:
            return ts[i] - T
        i += 1
    return -1


def price_at(ts, cl, t):
    i = np.searchsorted(ts, t, side="left")
    return cl[min(i, len(ts) - 1)], ts[min(i, len(ts) - 1)]


def replay(trades, spread_bps):
    """Per trade: P0, taker fill, and for each offset/rule the fill delay (s); plus chase prices."""
    trades = trades.copy()
    trades["T0"] = trades.signal.astype("datetime64[s]").astype("int64")
    trades["month"] = trades.signal.dt.strftime("%Y-%m")
    months = sorted(trades.month.unique())
    rows = []
    for k, m in enumerate(months):
        nxt = (pd.Period(m) + 1).strftime("%Y-%m")
        prv = (pd.Period(m) - 1).strftime("%Y-%m")
        arr = load_1s([prv, m, nxt])
        if arr is None:
            continue
        ts, lo, hi, cl = arr
        for _, r in trades[trades.month == m].iterrows():
            T, d = int(r.T0), int(r.dir)
            i0 = np.searchsorted(ts, T, side="left")
            if i0 == 0 or i0 >= len(ts) or ts[i0] - T > 30 or ts[-1] < T + MAXWIN:
                continue                               # no data around the signal
            p0 = cl[i0 - 1]
            half = p0 * spread_bps / 1e4 / 2
            row = {"idx": r.name, "P0": p0, "taker_px": cl[i0] + d * half, "taker_delay": ts[i0] - T}
            for off in OFFSETS:
                L = p0 - d * (TICK + p0 * off / 1e4)
                row[f"L_{off}"] = L
                for rule, beyond in RULES.items():
                    row[f"fill_{rule}_{off}"] = first_fill(ts, lo, hi, i0, T, L, d,
                                                           beyond(p0), MAXWIN)
            for to in TIMEOUTS:
                c, _ = price_at(ts, cl, T + to)
                row[f"chase_{to}"] = c + d * half
            rows.append(row)
        print(m, len(rows), flush=True)
    rep = pd.DataFrame(rows).set_index("idx")
    return trades.join(rep, how="inner")


def evaluate(t, maker, taker):
    """Net % per signal for every variant, by strategy and period. Missed (cancelled) signals count 0."""
    t = t.copy()
    t["period"] = np.where(t.signal.dt.year <= 2024, "2023-24", "2025-26")
    ret = lambda px: t.dir * (t.exit_px / px - 1) * 100
    V = {"TV backtest (1m open, taker)": (t.gross_tv - 2 * taker, np.ones(len(t), bool)),
         "taker at T": (ret(t.taker_px) - 2 * taker, np.ones(len(t), bool))}
    for rule in RULES:
        for off in OFFSETS:
            fd = t[f"fill_{rule}_{off}"]
            mk = ret(t[f"L_{off}"]) - maker - taker
            for to in TIMEOUTS:
                f = ((fd >= 0) & (fd < to)).to_numpy()
                V[f"maker {rule}, {off:g}bp, {to}s, cancel"] = (np.where(f, mk, 0.0), f)
                V[f"maker {rule}, {off:g}bp, {to}s, chase"] = (
                    np.where(f, mk, ret(t[f"chase_{to}"]) - 2 * taker), f)
    months = t.groupby(["strategy", "period"]).month.nunique()
    out = []
    for name, (net, f) in V.items():
        net = pd.Series(np.asarray(net, float), t.index)
        f = pd.Series(f, t.index)
        for (strat, per), g in t.groupby(["strategy", "period"]):
            yrs = months[(strat, per)] / 12
            out.append({"strategy": strat, "period": per, "variant": name, "n": len(g),
                        "signals/yr": len(g) / yrs, "fill %": 100 * f[g.index].mean(),
                        "net %/signal": net[g.index].mean(),
                        "filled: TV gross %": g.gross_tv[f[g.index]].mean(),
                        "missed: TV gross %": g.gross_tv[~f[g.index]].mean()})
    r = pd.DataFrame(out)
    base = r[r.variant == "taker at T"].set_index(["strategy", "period"])["net %/signal"]
    r["vs taker %/signal"] = r["net %/signal"] - base.reindex(
        pd.MultiIndex.from_frame(r[["strategy", "period"]])).to_numpy()
    r["vs taker $/yr per $10k"] = r["vs taker %/signal"] / 100 * 10_000 * r["signals/yr"]
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maker", type=float, default=0.01)
    ap.add_argument("--taker", type=float, default=0.06)
    ap.add_argument("--spread-bps", type=float, default=0.1)
    ap.add_argument("--replay", action="store_true", help="recompute fills (else reuse fills.parquet)")
    a = ap.parse_args()
    fp = f"{DATA}/fills.parquet"
    if a.replay or not os.path.exists(fp):
        t = pd.read_parquet(f"{DATA}/trades.parquet")
        replay(t, a.spread_bps).to_parquet(fp)
    t = pd.read_parquet(fp)
    r = evaluate(t, a.maker, a.taker)
    r.to_csv("maker_vs_taker_results.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
    cols = ["variant", "n", "fill %", "net %/signal", "vs taker %/signal", "vs taker $/yr per $10k",
            "filled: TV gross %", "missed: TV gross %"]
    W = r.pivot_table(index=["strategy", "variant"], columns="period",
                      values=["net %/signal", "vs taker %/signal", "fill %"])
    for s_ in sorted(r.strategy.unique()):
        print(f"\n===================== {s_} =====================")
        for per in PERIODS:
            g = r[(r.strategy == s_) & (r.period == per)]
            print(f"--- {per}: baseline and pre-set policies")
            keep = g.variant.isin(["TV backtest (1m open, taker)", "taker at T"] + PRESET)
            print(g[keep][cols].round(3).to_string(index=False))
        w = W.loc[s_]
        top = w[("vs taker %/signal", "2023-24")].sort_values(ascending=False).head(5)
        print("--- top 5 variants picked on 2023-24, and how they did on 2025-26")
        print(w.loc[top.index].round(3).to_string())


PRESET = ["maker through, 0bp, 60s, chase", "maker through, 0bp, 300s, chase",
          "maker through, 0bp, 60s, cancel", "maker through, 5bp, 300s, chase",
          "maker deep, 0bp, 60s, chase"]


if __name__ == "__main__":
    main()
