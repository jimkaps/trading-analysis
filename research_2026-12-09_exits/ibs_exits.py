"""Exit methods not tested before, on the IBS app rule (QQQ daily, Yahoo, 2001-14 and 2015-26).

Rules written before running (9 Dec 2026):
  Entry (app rule): at the close when IBS < 0.3 two days running, or IBS < 0.1, or RSI(2) < 10; no Friday entries.
  Base exit: next close, unless the entry rule fires again that day (then hold). No stop, no target.
  Fills at the 16:00 close (the app decides at 15:50, which earlier cut profit by ~20%: compare methods, not totals).
  Costs (US Tech 100 CFD model): 0.02% round trip spread + slippage, overnight financing 6.5%/yr on the position
  (x3 over weekends), 0.5% FX on the P&L. Daily bars: a stop is hit if the day's low reaches it (open if gapped);
  with both a stop and a target in one day, the stop counts first.
  Methods:
    struct stop sig-low   : stop at the signal day's low - 0.1 x ATR14
    struct stop 3/5-day   : stop at the lowest low of the last 3 / 5 days - 0.1 x ATR14
    regime stop k hi/lo   : k x ATR14 stop only when volatility (ATR/price) is above (hi) / below (lo) its 1-year median
    regime exit hi/lo     : in high- (or low-) vol regimes exit on close > yesterday's high (max 5 days) instead of next close
    partial 50% at y ATR  : half off at entry + y x ATR14 if the next day's high reaches it, rest on the base exit
  The base rule was tested with plain ATR and % stops before (all worse); these add structure and regime versions.
Usage: python ibs_exits.py
"""
import os

import numpy as np
import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
RT, FIN, FX = 0.0002, 0.065 / 365, 0.005
POS = 2000.0                                              # £ position for the £/yr figures


def load():
    f = os.path.join(HERE, "QQQ_daily.csv")
    if not os.path.exists(f):
        d = yf.download("QQQ", period="max", auto_adjust=False, progress=False)
        d.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in d.columns]
        d[["open", "high", "low", "close"]].to_csv(f)
    d = pd.read_csv(f, index_col=0, parse_dates=True)
    rng = (d.high - d.low).replace(0, np.nan)
    d["ibs"] = (d.close - d.low) / rng
    ch = d.close.diff()
    up = ch.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    dn = (-ch.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    d["rsi2"] = 100 - 100 / (1 + up / dn)
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    d["atr"] = tr.rolling(14).mean()
    natr = d.atr / d.close
    d["hivol"] = natr > natr.rolling(252, min_periods=120).median().shift()
    d["sig"] = (((d.ibs < 0.3) & (d.ibs.shift() < 0.3)) | (d.ibs < 0.1) | (d.rsi2 < 10)) & (d.index.weekday != 4)
    d["sig_any"] = ((d.ibs < 0.3) & (d.ibs.shift() < 0.3)) | (d.ibs < 0.1) | (d.rsi2 < 10)
    d["lo3"], d["lo5"] = d.low.rolling(3).min(), d.low.rolling(5).min()
    return d.dropna(subset=["atr"])


def run(d, stop_kind=None, k=None, regime=None, exit_kind="next", partial=None):
    o, h, l, c = (d[x].values for x in ("open", "high", "low", "close"))
    atr, hv, sig, sig_any = d.atr.values, d.hivol.values, d.sig.values, d.sig_any.values
    idx, out, i, n = d.index, [], 0, len(d)
    while i < n - 1:
        if not sig[i]:
            i += 1; continue
        e = c[i]
        on = regime is None or (hv[i] if regime == "hi" else not hv[i])
        stop = None
        if stop_kind == "sig" and on:  stop = l[i] - 0.1 * atr[i]
        if stop_kind == "lo3" and on:  stop = d.lo3.values[i] - 0.1 * atr[i]
        if stop_kind == "lo5" and on:  stop = d.lo5.values[i] - 0.1 * atr[i]
        if stop_kind == "atr" and on:  stop = e - k * atr[i]
        ek = exit_kind
        if exit_kind.startswith("regime"):
            ek = "prevhigh" if on else "next"
        tgt = e + partial[1] * atr[i] if partial else None
        left, ret, j = 1.0, 0.0, i + 1
        while True:
            if stop is not None and o[j] <= stop:
                ret += left * (o[j] / e - 1); break
            if stop is not None and l[j] <= stop:
                ret += left * (stop / e - 1); break
            if tgt is not None and left == 1.0 and h[j] >= tgt:
                px = max(tgt, o[j]); ret += partial[0] * (px / e - 1); left -= partial[0]
            done = (ek == "next" and not sig_any[j]) or (ek == "prevhigh" and (c[j] > h[j - 1] or j - i >= 5))
            if done or j == n - 1:
                ret += left * (c[j] / e - 1); break
            j += 1
        nights = (idx[j] - idx[i]).days
        net = ret - RT - FIN * nights
        net -= FX * abs(net)                                  # 0.5% FX conversion on the P&L, either sign
        out.append(dict(t=idx[j], ret=net))
        i = j
    return pd.DataFrame(out)


def summ(t, lo, hi):
    t = t[(t.t >= lo) & (t.t < hi)]
    r = t.ret.values; yrs = (pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365.25
    pnl = r * POS; eq = np.cumsum(pnl); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    yr = pd.Series(pnl, index=t.t).groupby(t.t.dt.year).sum()
    return dict(n=len(r), per=r.mean() * 100, t=r.mean() / r.std(ddof=1) * np.sqrt(len(r)), py=pnl.sum() / yrs,
                dd=dd, score=pnl.sum() / yrs / dd * 1000 if dd > 0 else np.nan, yrs=f"{(yr > 0).sum()}/{len(yr)}")


def main():
    d = load()
    ms = [("base (next close)", {})]
    for s in ("sig", "lo3", "lo5"):
        ms.append((f"struct stop {s}", dict(stop_kind=s)))
    for k in (1.0, 1.5, 2.0):
        for rg in ("hi", "lo"):
            ms.append((f"regime stop {k} ATR {rg}-vol", dict(stop_kind="atr", k=k, regime=rg)))
    for rg in ("hi", "lo"):
        ms.append((f"regime exit prev-high {rg}-vol", dict(exit_kind="regime", regime=rg)))
    ms.append(("exit prev-high always", dict(exit_kind="prevhigh")))
    for y in (0.5, 1.0):
        ms.append((f"partial 50% at {y} ATR", dict(partial=(0.5, y))))
    rows = []
    for name, kw in ms:
        t = run(d, **kw)
        for lab, lo, hi in (("2001-14", "2001-01-01", "2015-01-01"), ("2015-26", "2015-01-01", "2026-12-01")):
            rows.append(dict(method=name, period=lab, **summ(t, lo, hi)))
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(f"IBS app rule on QQQ daily, {len(ms) - 1} exit variants. £2,000 position, CFD costs, fills at the 16:00 close.")
    print("score = £/yr per £1,000 of worst drawdown (higher is better)\n")
    piv = df.pivot_table(index="method", columns="period", values=["n", "per", "t", "py", "dd", "score"], sort=False)
    print(piv[["n", "per", "t", "py", "dd", "score"]].round(2).to_string())
    base = df[df.method.str.startswith("base")].set_index("period").score
    better = df.groupby("method").apply(lambda g: (g.set_index("period").score > base).all())
    print("\nBetter score than base in both periods:", ", ".join(better[better].index) or "none")
    df.to_csv(os.path.join(HERE, "ibs_exits_results.csv"), index=False)


if __name__ == "__main__":
    main()
