"""Resting limit orders far from the price ("wick catcher") on Binance BTCUSDT perp, 1-minute bars.

Every minute, rest a buy at prev_close x (1 - x) and a sell at prev_close x (1 + x); x is a fixed % or a
multiple of the 24h std of 1-minute returns. Filled when the bar trades 1 tick through (no queue credit).
Exit: (a) taker at the close h minutes after the fill minute (h = 0: same minute's close), or
      (b) maker take-profit back at the reference price (prev close), else taker at the h-minute close.
One position per side; no new order on that side until the exit. Fees: maker 0.01%, taker 0.06%.
Picked on 2023-24, checked on 2025-26.
Usage: python wick_catcher.py
"""
import numpy as np
import pandas as pd
from numba import njit

from fetch_perp_1s import DATA

MAKER, TAKER, TICK = 1.0, 6.0, 0.1                    # bp


@njit(cache=True)
def run(O, H, L, C, X, side, h, tp_mode):
    n = len(C)
    ent = np.full(n, -1, np.int64)
    ret = np.full(n, np.nan)
    i = 1
    while i < n - h - 1:
        ref = C[i - 1]
        x = X[i]
        if not (x > 0):
            i += 1; continue
        lim = ref * (1 - side * x)
        hit = (L[i] <= lim - TICK) if side > 0 else (H[i] >= lim + TICK)
        if not hit:
            i += 1; continue
        lim = min(lim, O[i]) if side > 0 else max(lim, O[i])      # gap through: fill at the open
        xp = C[i + h]
        fee = MAKER + TAKER
        if tp_mode == 1:
            for j in range(i + 1, i + h + 1):
                if (side > 0 and H[j] >= ref + TICK) or (side < 0 and L[j] <= ref - TICK):
                    xp = ref; fee = 2 * MAKER; break
        ent[i] = i
        ret[i] = side * (xp / lim - 1) * 1e4 - fee
        i += h + 1
    return ent, ret


def main():
    m = pd.read_parquet(f"{DATA}/perp_1m_2019.parquet")
    r = np.log(m.close).diff()
    sd = r.rolling(1440, min_periods=600).std().shift(1).to_numpy()
    O, H, L, C = (m[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    yr = m.index.year.to_numpy()
    P = {"2020-22": (yr <= 2022) & (m.index >= "2020-01-02"), "2023-24": (yr >= 2023) & (yr <= 2024),
         "2025-26": yr >= 2025}
    YRS = {"2020-22": 3.0, "2023-24": 2.0, "2025-26": 1.833}
    rows = []
    specs = [("%", v) for v in (0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)] + [("sd", v) for v in (5, 8, 12, 16, 24)]
    for kind, v in specs:
        X = np.full(len(C), v / 100) if kind == "%" else v * sd
        for side in (1, -1):
            for h in (0, 1, 5, 15, 60):
                for tp in (0, 1):
                    if tp and h == 0:
                        continue
                    e, ret = run(O, H, L, C, X, side, h, tp)
                    row = {"dist": f"{v:g}{kind}", "side": "buy" if side > 0 else "sell", "h": h,
                           "exit": "TP at ref / time" if tp else "time"}
                    for p, msk in P.items():
                        x = ret[(e >= 0) & msk]
                        yrs = YRS[p]
                        row[f"{p} top3 out"] = np.sort(x)[:-3].mean() if len(x) > 5 else np.nan
                        row[f"{p} n/yr"] = len(x) / yrs
                        row[f"{p} net bp"] = x.mean() if len(x) else np.nan
                        row[f"{p} t"] = x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan
                    rows.append(row)
    R = pd.DataFrame(rows)
    R.to_csv("wick_catcher_results.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    print(f"{len(R)} variants. Positive in 2023-24: {(R['2023-24 net bp'] > 0).sum()}, "
          f"in 2023-24 and 2025-26: {((R['2023-24 net bp'] > 0) & (R['2025-26 net bp'] > 0)).sum()}, "
          f"in all three: {((R['2020-22 net bp'] > 0) & (R['2023-24 net bp'] > 0) & (R['2025-26 net bp'] > 0)).sum()}")
    print("\nTop 15 picked on 2023-24 (min 10 fills/yr):")
    q = R[R["2023-24 n/yr"] >= 10].sort_values("2023-24 net bp", ascending=False)
    cols = ["dist", "side", "h", "exit"] + [f"{p} {c}" for p in P for c in ("n/yr", "net bp", "t")]
    print(q[cols].head(15).round(1).to_string(index=False))
    print("\nSame top 15, net bp with each period's 3 best trades removed:")
    print(q[["dist", "side", "h", "exit"] + [f"{p} top3 out" for p in P]].head(15).round(1).to_string(index=False))
    print("\nThe region (1-3% / 16-24sd, h 5-60, time exit) in 2020-22, both sides:")
    reg = R[R.dist.isin(["1%", "1.5%", "2%", "3%", "16sd", "24sd"]) & R.h.isin([5, 15, 60]) & (R.exit == "time")]
    print(reg[cols].round(1).to_string(index=False))
    return
    print("\nGross view, h=0 time exit (add back 7 bp fees):")
    g = R[(R.h == 0)].copy()
    for p in ("2023-24", "2025-26"):
        g[f"{p} gross bp"] = g[f"{p} net bp"] + MAKER + TAKER
    print(g[["dist", "side", "2023-24 n/yr", "2023-24 gross bp", "2025-26 n/yr", "2025-26 gross bp"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
