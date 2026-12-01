"""Phemex vs Binance BTCUSDT perpetual, 1-minute bars, 2023-01 .. 2026-10.

1. Price gap (Phemex close / Binance close - 1): size, how long it lasts, how often it beats 4-leg costs.
2. Lead-lag: does one exchange's minute return predict the other's next minute?
3. Wick catcher on Phemex's own bars (buy side), vs the same rule on Binance, and which wicks are
   Phemex-only (thin-book spikes that Binance didn't have).
4. Liquidity: Phemex volume per minute vs Binance, and volume in the wick minutes.
Usage: python phemex_vs_binance.py
"""
import numpy as np
import pandas as pd

from fetch_perp_1s import DATA
from wick_catcher import run

pd.set_option("display.width", 250)


def main():
    ph = pd.read_parquet(f"{DATA}/phemex_1m.parquet")
    bn = pd.read_parquet(f"{DATA}/perp_1m.parquet")
    ix = ph.index.intersection(bn.index)
    ix = ix[(ix >= "2023-01-01") & (ix < "2026-11-01")]
    ph, bn = ph.loc[ix], bn.loc[ix]
    print(f"{len(ix):,} common minutes, {ix[0]} -> {ix[-1]}")
    print("volume per minute (BTC), median: Phemex %.2f, Binance %.1f" % (ph.volume.median(), bn.volume.median()))

    # 1. gap
    gap = (ph.close / bn.close - 1) * 1e4
    print("\n== 1. Phemex - Binance close gap (bp)")
    print(gap.describe(percentiles=[.01, .05, .5, .95, .99]).round(2).to_string())
    for thr in (5, 10, 20):
        big = gap.abs() > thr
        print(f"|gap| > {thr} bp: {100 * big.mean():.3f}% of minutes; next-minute gap shrinks by "
              f"{(gap.abs() - gap.shift(-1).abs())[big].mean():.1f} bp on average")
    # 2. lead-lag
    rp, rb = np.log(ph.close).diff() * 1e4, np.log(bn.close).diff() * 1e4
    print("\n== 2. Lead-lag correlations (1-min returns)")
    print(f"same minute {rp.corr(rb):.3f} | Binance(t) -> Phemex(t+1) {rb.corr(rp.shift(-1)):.3f} | "
          f"Phemex(t) -> Binance(t+1) {rp.corr(rb.shift(-1)):.3f}")
    # 3. wick catcher
    print("\n== 3. Wick catcher, buy side, net bp after 7 bp fees (maker in, taker out)")
    rows = []
    for name, d in (("Phemex", ph), ("Binance", bn)):
        O, H, L, C = (d[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        for dist in (0.01, 0.015, 0.02):
            for h in (5, 15, 60):
                e, ret = run(O, H, L, C, np.full(len(C), dist), 1, h, 0)
                t = pd.Series(ret[e >= 0], ix[e >= 0])
                y = t.index.year
                rows.append({"venue": name, "dist %": dist * 100, "h": h, "n": len(t),
                             "2023-24 bp": t[y <= 2024].mean(), "2025-26 bp": t[y >= 2025].mean(),
                             "all bp": t.mean(), "t": t.mean() / t.std() * np.sqrt(len(t))})
    print(pd.DataFrame(rows).round(1).to_string(index=False))
    # Phemex-only wicks
    drop_ph = ph.low / ph.close.shift() - 1
    drop_bn = bn.low / bn.close.shift() - 1
    for dist in (0.01, 0.015, 0.02):
        a, b = drop_ph <= -dist, drop_bn <= -dist
        print(f"{dist:.1%} drops: Phemex {a.sum()}, Binance {b.sum()}, both {(a & b).sum()}, "
              f"Phemex-only {(a & ~b).sum()}; Phemex volume in its wick minutes, median {ph.volume[a].median():.1f} BTC")


if __name__ == "__main__":
    main()
