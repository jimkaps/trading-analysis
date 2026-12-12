"""Classic trailing stops not tested before, on the three BTC 4h trend legs (12 Dec 2026).

Same frame as btc_exits.py: the baseline's own entries are fixed (paired comparison), R net of 0.06% fee a side
and 0.01% funding per 8h, gap through the stop fills at the open, trail moves act from the next bar, the leg's own
initial stop and bar cap. Three periods: Binance spot 2017-19, perp 2020-Nov 2022, perp Dec 2022-Nov 2026.
A method "beats base" only if its mean R is higher in all three periods.

Rules written before running. Each trail replaces the leg's own trail (SFP/VOL: close - k*ATR ratchet at each 4h
close; BB-B: middle band). The stop only ever tightens; the initial stop is kept.
  chandelier k      : highest high (lowest low for shorts) since entry - k * ATR(14)      k = 3, 4, 5
  close-ratchet k   : close - k * ATR at each 4h close                                   SFP/VOL: k x 0.75, 1.5, 2
                                                                                        (live is 2 / 2.5); BB-B: k = 2, 3, 4
  percent p         : highest close since entry x (1 - p)                                p = 5%, 10%, 15%
  tighten at yR     : the leg's own trail until the trade is +yR, then close - 1 * ATR    y = 2, 3
  activate at yR    : initial stop only (no trail) until +yR, then chandelier 3 ATR       y = 1, 2
Usage: python btc_trails.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import btc_exits as bx  # noqa: E402

FEE, FUND_BAR = bx.FEE, bx.FUND_BAR


def sim(b, leg, i, d, mode, p):
    a = bx.arrays(b)
    o, h, l, c, atr, mid = a["open"], a["high"], a["low"], a["close"], a["atr"], a["mid"]
    n = len(o)
    k0 = {"SFP": 2.0, "VOL": 2.5, "BB-B": 1.5}[leg]
    cap = 100 if leg == "BB-B" else 60
    e = o[i + 1]
    atr0 = (a["atr_sma"] if leg == "BB-B" else atr)[i]
    stop = e - d * k0 * atr0
    if leg == "BB-B":
        stop = max(stop, mid[i]) if d > 0 else min(stop, mid[i])
    risk = d * (e - stop)
    if not risk > 0:
        risk = 0.5 * atr[i]; stop = e - d * risk
    ext = e; extc = e; best_r = 0.0; cost = 0.0; bars = 0; j = i + 1
    while True:
        bars += 1
        cost += FUND_BAR * e / risk
        if d > 0 and o[j] <= stop or d < 0 and o[j] >= stop:
            x = o[j]; break
        if bars > cap or j == n - 1:
            x = o[j]; break
        if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
            x = stop; break
        ext = max(ext, h[j]) if d > 0 else min(ext, l[j])
        extc = max(extc, c[j]) if d > 0 else min(extc, c[j])
        best_r = max(best_r, d * (ext - e) / risk)
        own = mid[j] if leg == "BB-B" else c[j] - d * k0 * atr[j]
        new = np.nan
        if mode == "base":
            new = own
        elif mode == "chand":
            new = ext - d * p * atr[j]
        elif mode == "close":
            new = c[j] - d * p * atr[j]
        elif mode == "pct":
            new = extc * (1 - d * p)
        elif mode == "tighten":
            new = c[j] - d * 1.0 * atr[j] if best_r >= p else own
        elif mode == "activate":
            new = ext - d * 3.0 * atr[j] if best_r >= p else np.nan
        if new == new:
            stop = max(stop, new) if d > 0 else min(stop, new)
        j += 1
    R = d * (x - e) / risk - cost - FEE * (e + x) / risk
    return R, b.index[j], bars


def methods(leg):
    ms = [("base", "base", 0)]
    ms += [(f"chandelier {k} ATR", "chand", k) for k in (3, 4, 5)]
    if leg == "BB-B":
        ms += [(f"close-ratchet {k} ATR", "close", k) for k in (2, 3, 4)]
    else:
        k0 = {"SFP": 2.0, "VOL": 2.5}[leg]
        ms += [(f"close-ratchet x{f} ({k0 * f:g} ATR)", "close", k0 * f) for f in (0.75, 1.5, 2.0)]
    ms += [(f"percent {int(q * 100)}%", "pct", q) for q in (0.05, 0.10, 0.15)]
    ms += [(f"tighten to 1 ATR at +{y}R", "tighten", y) for y in (2, 3)]
    ms += [(f"no trail until +{y}R, then chandelier 3", "activate", y) for y in (1, 2)]
    return ms


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    rows = []
    for label, f, lo, hi in bx.PERIODS:
        b = bx.prep(os.path.join(bx.GAPS, f))
        for leg in ("SFP", "VOL", "BB-B"):
            base = [r for r in bx.base_trades(b, leg) if lo <= str(r["t"]) < hi]
            ref = np.array([r["R"] for r in base])
            bR = None
            for name, mode, p in methods(leg):
                out = [sim(b, leg, r["i"], r["d"], mode, p) for r in base]
                R = np.array([x[0] for x in out])
                if mode == "base":
                    bR = R
                    assert np.allclose(R, ref, atol=1e-9), "base does not match btc_exits.py"
                s = bx.stats(R, [x[1] for x in out])
                dR = R - bR
                s.update(period=label, leg=leg, method=name, dR=dR.mean(),
                         t_diff=dR.mean() / dR.std(ddof=1) * np.sqrt(len(dR)) if dR.std() > 0 else 0.0,
                         bars=np.mean([x[2] for x in out]))
                rows.append(s)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "btc_trails_results.csv"), index=False)
    print("Classic trailing stops on the BTC 4h legs. R per trade net of fees and funding; dR = method - base "
          "(same entries); worst DD in R.\n")
    for leg in ("SFP", "VOL", "BB-B"):
        g = df[df.leg == leg]
        R = g.pivot_table(index="method", columns="period", values="R", sort=False)
        dR = g.pivot_table(index="method", columns="period", values="dR", sort=False)
        dd = g.pivot_table(index="method", columns="period", values="ddR", sort=False)
        out = pd.concat({"R/trade": R, "dR": dR, "worst DD": dd}, axis=1)
        out["beats 3/3"] = (dR > 0).all(axis=1) & (dR.index != "base")
        ns = g[g.method == "base"].set_index("period").n
        print(f"=== {leg} (trades: " + ", ".join(f"{p} {v}" for p, v in ns.items()) + ")")
        print(out.round(3).to_string()); print()
    w = df[df.method != "base"].groupby(["leg", "method"]).dR.apply(lambda s: (s > 0).all())
    print(f"Beat base in all three periods: {int(w.sum())} of {len(w)} (about {len(w) / 8:.0f} expected by luck)")
    print(w[w].to_string() if w.any() else "  none")


if __name__ == "__main__":
    main()
