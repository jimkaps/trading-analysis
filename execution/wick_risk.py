"""Wick catcher (buy side) with tail-risk controls, Binance perp 1-min, 2020-01 .. 2026-10.

Controls: hard stop s% below the fill (taker, filled at the stop minus 20 bp slippage, checked on 1-min
lows from the minute after the fill; the fill minute itself is excluded since the low *is* the wick),
and a cooldown: no new order for C hours after a fill (crash days produce clusters of fills).
Usage: python wick_risk.py
"""
import numpy as np
import pandas as pd

from fetch_perp_1s import DATA

pd.set_option("display.width", 250)


def trades(m, dist, h, stop, cool_h):
    O, H, L, C = (m[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    n, out, i, nxt = len(C), [], 1, 0
    while i < n - h - 1:
        if i < nxt:
            i += 1; continue
        lim = C[i - 1] * (1 - dist)
        if L[i] > lim - 0.1:
            i += 1; continue
        e = min(lim, O[i]); xp = C[i + h]; fee = 7.0
        if stop:
            sp = e * (1 - stop)
            for j in range(i + 1, i + h + 1):
                if L[j] <= sp:
                    xp = min(O[j], sp) * (1 - 0.002); break
        out.append((m.index[i], (xp / e - 1) * 1e4 - fee))
        nxt = i + h + 1 + int(cool_h * 60)
        i = i + h + 1
    return pd.Series(dict(out))


def main():
    m = pd.read_parquet(f"{DATA}/perp_1m_2019.parquet")
    rows = []
    for dist, h in ((0.015, 15), (0.015, 60), (0.02, 15)):
        for stop in (0, 0.03, 0.05):
            for cool in (0, 2, 6):
                t = trades(m, dist, h, stop, cool)
                y = t.index.year
                eq = t.cumsum()
                rows.append({"dist %": dist * 100, "h": h, "stop %": stop * 100, "cool h": cool, "n": len(t),
                             "2020-22": t[y <= 2022].mean(), "2023-24": t[(y >= 2023) & (y <= 2024)].mean(),
                             "2025-26": t[y >= 2025].mean(), "all bp": t.mean(),
                             "worst bp": t.min(), "maxDD bp": (eq.cummax() - eq).max(),
                             "yrs > 0": int((t.groupby(y).sum() > 0).sum())})
    print(pd.DataFrame(rows).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
