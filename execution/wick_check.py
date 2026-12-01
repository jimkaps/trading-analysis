"""Checks on the wick catcher's buy side: worst trades, drawdown, and fill realism on 1-second data.

Usage: python wick_check.py
"""
import numpy as np
import pandas as pd
import polars as pl

from fetch_perp_1s import DATA
from wick_catcher import run

pd.set_option("display.width", 250)


def main():
    m = pd.read_parquet(f"{DATA}/perp_1m_2019.parquet")
    O, H, L, C = (m[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    for dist, h in ((0.01, 15), (0.015, 15), (0.015, 60), (0.02, 15)):
        e, ret = run(O, H, L, C, np.full(len(C), dist), 1, h, 0)
        t = pd.Series(ret[e >= 0], m.index[e >= 0])
        eq = t.cumsum()
        y = t.groupby(t.index.year).agg(["size", "mean", "sum"]).round(1)
        print(f"\n== buy {dist:.1%} below, exit after {h} min: {len(t)} trades, mean {t.mean():.1f} bp, "
              f"median {t.median():.1f}, win {100 * (t > 0).mean():.0f}%, worst {t.min():.0f} bp, "
              f"max DD {(eq.cummax() - eq).max():.0f} bp (sum of bp per trade)")
        print("by year (n, mean bp, sum bp):", y.to_dict("index"))
        print("worst 5:", t.nsmallest(5).round(0).to_dict())
        print("best 5:", t.nlargest(5).round(0).to_dict())

    # 1-second fill check for buy 1.5%, 2023-01 .. 2026-10
    e, ret = run(O, H, L, C, np.full(len(C), 0.015), 1, 15, 0)
    idx = np.where(e >= 0)[0]
    ev = pd.DataFrame({"t": m.index[idx], "lim": C[idx - 1] * (1 - 0.015), "ret_1m": ret[idx],
                       "exit_t": m.index[idx + 15] + pd.Timedelta(minutes=1), "exit_px": C[idx + 15]})
    ev = ev[ev.t >= "2022-12-01"]
    rows = []
    for mth, g in ev.groupby(ev.t.dt.strftime("%Y-%m")):
        d = pl.read_parquet(f"{DATA}/perp_1s_{mth}.parquet")
        ts, lo, cl, vol = (d[c].to_numpy() for c in ("ts", "low", "close", "vol"))
        for _, r in g.iterrows():
            a = int(r.t.timestamp()); b = a + 60
            i0, i1 = np.searchsorted(ts, a), np.searchsorted(ts, b)
            w_lo = lo[i0:i1]
            below = w_lo <= r.lim - 0.1
            if not below.any():
                rows.append({"t": r.t, "ok": False}); continue
            f = i0 + np.argmax(below)
            deep = (r.lim - lo[i0:i1].min()) / r.lim * 1e4
            secs_below = int(below.sum())
            # exit exactly 15 min after the fill second
            j = min(np.searchsorted(ts, ts[f] + 15 * 60), len(ts) - 1)
            ret_1s = (cl[j] / r.lim - 1) * 1e4 - 7
            rows.append({"t": r.t, "ok": True, "fill_sec": ts[f] - a, "bp beyond limit": deep,
                         "secs below limit": secs_below, "BTC traded below limit": vol[i0:i1][below].sum(),
                         "ret 1m-model": r.ret_1m, "ret 1s, exit fill+15m": ret_1s})
    F = pd.DataFrame(rows)
    print(f"\n== 1-second check, buy 1.5%, Dec 2022 - Oct 2026: {len(F)} fills in the 1-min model, "
          f"{F.ok.sum()} confirmed on 1-second data")
    print(F[F.ok].drop(columns="ok").describe().round(1).to_string())
    for lim in (5, 10, 20):
        s = F[F.ok & (F["bp beyond limit"] >= lim)]
        print(f"fills that went >= {lim} bp beyond the limit: {len(s)}, mean ret {s['ret 1s, exit fill+15m'].mean():.1f} bp")


if __name__ == "__main__":
    main()
