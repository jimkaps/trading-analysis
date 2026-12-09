"""BTC 4h SFP+VOL rebuilt with the LIVE TradingView rules (CORRECTION_2026-12-04_sfp.md), matched against the
TradingView trade export ../sfp_vol_trades.csv (exit date, P&L) to label each trade SFP or VOL.

Live rules as written in STRATEGIES.md and the correction:
  trend  : EMA50 > EMA200 for longs (below for shorts), and close > EMA200 (< for shorts)
  SFP    : low < prior 20-bar low < close (long); high > prior 20-bar high > close (short); stop 2.0 x ATR14
  VOL    : volume > 2 x prior 50-bar average volume, |close-open| > 0.8 x ATR14, bar in the trend direction; 2.5 x ATR14
  entry  : next 4h open; stop = entry -/+ k x ATR; at each 4h close the stop ratchets to close -/+ k x ATR (never back)
  exit   : stop (at the stop, or the open if gapped through) or after 60 bars at the open
  size   : risk per leg = RISK x equity / stop distance, capped at 3x leverage; 0.06% commission a side
Variants (ema200 filter on/off, trail from close or highest high) show which matches TradingView.
Usage: python sfp_vol_live.py   (needs phemex_4h.csv from fetch_phemex_4h.py)
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FEE, LEV, BARS = 0.0006, 3.0, 60
WIN = 1          # match window in days (export dates are local time; time exits can differ by a bar)


def load(file="phemex_4h.csv", look=20):
    b = pd.read_csv(os.path.join(HERE, file), index_col=0, parse_dates=True)
    c, o, h, l, v = b.close, b.open, b.high, b.low, b.volume
    pc = c.shift()
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    b["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()      # TradingView ta.atr (RMA); SMA matched worse
    b["e50"], b["e200"] = c.ewm(span=50, adjust=False).mean(), c.ewm(span=200, adjust=False).mean()
    b["lo20"], b["hi20"] = l.rolling(look).min().shift(), h.rolling(look).max().shift()
    b["big"] = (v > 2 * v.rolling(50).mean().shift()) & ((c - o).abs() > 0.8 * b.atr)
    b = b.iloc[200:]          # EMA200 warm-up; TradingView's first trade is 12 Dec 2022
    return b


def signals(b, ema200=True):
    up, dn = b.e50 > b.e200, b.e50 < b.e200
    if ema200:
        up, dn = up & (b.close > b.e200), dn & (b.close < b.e200)
    sfp = np.where((b.low < b.lo20) & (b.lo20 < b.close) & up, 1,
                   np.where((b.high > b.hi20) & (b.hi20 > b.close) & dn, -1, 0))
    vol = np.where(b.big & (b.close > b.open) & up, 1, np.where(b.big & (b.close < b.open) & dn, -1, 0))
    return {"SFP": (sfp, 2.0), "VOL": (vol, 2.5)}


def trades(b, sig, k, trail="close"):
    o, h, l, c, a = (b[x].values for x in ("open", "high", "low", "close", "atr")); t = b.index
    out, i, n = [], 0, len(b)
    while i < n - 1:
        d = sig[i]
        if d == 0 or not a[i] > 0:
            i += 1; continue
        e, j = o[i + 1], i + 1
        dist = k * a[i]
        stop, ext = e - d * dist, e
        while True:
            if d > 0 and o[j] <= stop or d < 0 and o[j] >= stop:
                x, why = o[j], "stop (gap)"; break
            if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
                x, why = stop, "stop"; break
            if j - (i + 1) + 1 >= BARS or j == n - 1:
                x, why = (o[j + 1] if j + 1 < n else c[j]), "time"; j = min(j + 1, n - 1); break
            if trail == "close":
                new = c[j] - d * k * a[j]
            else:
                ext = max(ext, h[j]) if d > 0 else min(ext, l[j]); new = ext - d * dist
            stop = max(stop, new) if d > 0 else min(stop, new)
            j += 1
        out.append(dict(sig=t[i], entry_t=t[i + 1], exit_t=t[j], side=d, entry=e, exit=x, dist=dist, why=why,
                        R=d * (x - e) / dist))
        i = j          # one trade at a time per leg; a new signal can come from the exit bar on
    return pd.DataFrame(out)


def size(df, risk, start=10_000.0, compound=False):
    eq, pnl = start, []
    for r in df.sort_values("exit_t").itertuples():
        base = eq if compound else start
        q = min(risk * base / r.dist, LEV * base / r.entry)
        p = q * r.side * (r.exit - r.entry) - FEE * q * (r.entry + r.exit)
        pnl.append(p); eq += p
    df = df.sort_values("exit_t").copy(); df["pnl"] = pnl
    return df


def match(rb, tv):
    """Greedy match by exit date and P&L sign/size: TradingView row -> rebuilt trade."""
    rb = rb.copy(); rb["d"] = rb.exit_t.dt.floor("D"); used, lab = set(), []
    for r in tv.itertuples():
        cand = rb[((rb.d - r.date).abs() <= pd.Timedelta(days=WIN)) & ~rb.index.isin(used)]
        if len(cand) == 0:
            lab.append(None); continue
        best = (cand.pnl - r.pnl).abs().idxmin(); used.add(best); lab.append(best)
    return lab


def main():
    b = load()
    tv = pd.read_csv(os.path.join(HERE, "..", "sfp_vol_trades.csv"), parse_dates=["date"])
    tv = tv[tv.date <= "2026-11-21"]
    print(f"TradingView export: {len(tv)} trades, ${tv.pnl.sum():,.0f}\n")
    print(f"{'variant':34s} {'SFP n':>6s} {'SFP R':>6s} {'VOL n':>6s} {'VOL R':>6s} {'$ (0.5%/leg)':>12s} {'matched':>8s} {'|dP&L| med':>10s} {'F1':>5s}")
    best = None
    for ema200 in (True, False):
        for trail in ("close", "high"):
            sig = signals(b, ema200)
            legs = {nm: trades(b, s, k, trail).assign(leg=nm) for nm, (s, k) in sig.items()}
            rb = pd.concat(legs.values(), ignore_index=True)
            rb = rb[(rb.exit_t >= "2022-12-01") & (rb.exit_t < "2026-11-22")]
            rb = size(rb, 0.005).reset_index(drop=True)
            lab = match(rb, tv)
            ok = [x for x in lab if x is not None]
            dif = np.median([abs(rb.pnl[x] - p) for x, p in zip(lab, tv.pnl) if x is not None])
            f1 = 2 * len(ok) / (len(tv) + len(rb))      # penalises extra rebuilt trades as well as misses
            name = f"ema200 {'on ' if ema200 else 'off'}, trail from {trail}"
            s, v = rb[rb.leg == "SFP"], rb[rb.leg == "VOL"]
            print(f"{name:34s} {len(s):6d} {s.R.mean():+6.3f} {len(v):6d} {v.R.mean():+6.3f} {rb.pnl.sum():12,.0f} {len(ok):5d}/{len(tv)} {dif:10.1f} {f1:5.3f}")
            if best is None or f1 > best[0]:
                best = (f1, name, rb, lab)
    n, name, rb, lab = best
    print(f"\nBest match: {name}")
    tv = tv.assign(leg=[rb.leg[x] if x is not None else "unmatched" for x in lab],
                   R_rebuilt=[rb.R[x] if x is not None else np.nan for x in lab],
                   pnl_rebuilt=[rb.pnl[x] if x is not None else np.nan for x in lab])
    tv.to_csv(os.path.join(HERE, "sfp_vol_trades_labelled.csv"), index=False)
    g = tv.groupby("leg").pnl.agg(["count", "sum", "mean"])
    print("\nTradingView P&L by leg (labels from the rebuild):\n", g.round(1).to_string())
    y = tv.pivot_table(index=tv.date.dt.year, columns="leg", values="pnl", aggfunc="sum").round(0)
    print("\nBy year ($, TradingView P&L):\n", y.to_string())
    rb.to_csv(os.path.join(HERE, "sfp_vol_rebuilt_trades.csv"), index=False)
    s = rb[rb.leg == "SFP"]
    print("\nRebuilt SFP leg (live rules), R per trade by year:\n",
          s.groupby(s.exit_t.dt.year).R.agg(["count", "mean", "sum"]).round(3).to_string())
    sd = s.R.std(); print(f"SFP t-stat: {s.R.mean() / sd * np.sqrt(len(s)):.2f}")


if __name__ == "__main__":
    main()
