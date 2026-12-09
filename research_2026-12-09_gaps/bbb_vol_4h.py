"""BB-B + VOL on 4h bars, the exact rules of ../btc_bbb_vol.pine, so a TradingView run can be checked against it.
Also: how often half-size shorts fall below the exchange minimum order (0.001 BTC) on a small account.

Rules (same as the Pine script):
  BB-B : 4h Bollinger(30, 2.5, population sd); first close outside the band, with close vs EMA200.
         Stop = max/min(entry - 1.5 x ATR14(SMA), signal-bar middle band), then trailed to the middle band
         at each 4h close; 100-bar time exit. Market entry at the next open (the Python research used a
         0.1% limit for 15 min, worth ~+0.03% a trade, which a 4h Pine script can't model).
  VOL  : volume > 2 x prior 50-bar average, |body| > 0.8 x ATR14(RMA), bar in the trend: EMA50 vs EMA200 and
         close vs EMA200. Stop 2.5 x ATR; trail "close" = close - 2.5 x ATR ratcheted each 4h close (live
         TradingView SFP+VOL rule) or "high" = highest high - 2.5 x ATR at the signal (Python rebuild); 60 bars.
  Both : one trade per leg; a signal is skipped if the other leg holds the opposite side (one-way account);
         risk 0.75% of equity on longs, 0.375% on shorts, leverage cap 3x, 0.06% fee a side, qty rounded down
         to 0.001 BTC, skipped if below 0.001 BTC.
Usage: python bbb_vol_4h.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FEE, LEV, STEP = 0.0006, 3.0, 0.001


def prep(file):
    b = pd.read_csv(os.path.join(HERE, file), index_col=0, parse_dates=True)
    c, o, h, l, v = b.close, b.open, b.high, b.low, b.volume
    pc = c.shift()
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    b["atr_sma"], b["atr_rma"] = tr.rolling(14).mean(), tr.ewm(alpha=1 / 14, adjust=False).mean()
    b["mid"] = c.rolling(30).mean(); sd = c.rolling(30).std(ddof=0)
    b["up"], b["dn"] = b.mid + 2.5 * sd, b.mid - 2.5 * sd
    b["e50"], b["e200"] = c.ewm(span=50, adjust=False).mean(), c.ewm(span=200, adjust=False).mean()
    bb_l = (c > b.up) & ~(c.shift() > b.up.shift()) & (c > b.e200)
    bb_s = (c < b.dn) & ~(c.shift() < b.dn.shift()) & (c < b.e200)
    b["bb"] = np.where(bb_l, 1, np.where(bb_s, -1, 0))
    big = (v > 2 * v.rolling(50).mean().shift()) & ((c - o).abs() > 0.8 * b.atr_rma)
    up = (b.e50 > b.e200) & (c > b.e200); dn = (b.e50 < b.e200) & (c < b.e200)
    b["vol"] = np.where(big & (c > o) & up, 1, np.where(big & (c < o) & dn, -1, 0))
    return b.iloc[200:]


def run(b, start_eq=1000.0, risk_long=0.0075, short_scale=0.5, vol_trail="close", lo=None, hi=None):
    if lo: b = b[(b.index >= lo) & (b.index < hi)]
    o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    mid, asma, arma = b.mid.values, b.atr_sma.values, b.atr_rma.values
    sig = {"BB-B": b.bb.values, "VOL": b.vol.values}
    cap = {"BB-B": 100, "VOL": 60}
    eq, pos, out, skipped_min, skipped_conf = start_eq, {}, [], 0, 0
    for i in range(len(b)):
        # 1) manage open legs during bar i (entered at an earlier open)
        for nm in list(pos):
            p = pos[nm]; d = p["d"]
            x = why = None
            if i > p["i0"] and (d > 0 and o[i] <= p["stop"] or d < 0 and o[i] >= p["stop"]):
                x, why = o[i], "stop (gap)"
            elif p["exit_next"]:                       # time exit at this bar's open, before any intrabar stop
                x, why = o[i], "time"
            elif d > 0 and l[i] <= p["stop"] or d < 0 and h[i] >= p["stop"]:
                x, why = p["stop"], "stop"
            if x is not None:
                pnl = p["q"] * d * (x - p["e"]) - FEE * p["q"] * (p["e"] + x)
                eq += pnl
                out.append(dict(leg=nm, entry_t=b.index[p["i0"]], exit_t=b.index[i], side=d, entry=p["e"], exit=x,
                                q=p["q"], R=d * (x - p["e"]) / p["dist"], pnl=pnl, why=why))
                del pos[nm]; continue
            # bar i closed with the leg still open: trail and time cap (orders act from bar i+1)
            if nm == "BB-B":
                p["stop"] = max(p["stop"], mid[i]) if d > 0 else min(p["stop"], mid[i])
            elif vol_trail == "close":
                n = c[i] - d * 2.5 * arma[i]
                p["stop"] = max(p["stop"], n) if d > 0 else min(p["stop"], n)
            else:
                p["ext"] = max(p["ext"], h[i]) if d > 0 else min(p["ext"], l[i])
                n = p["ext"] - d * p["dist"]
                p["stop"] = max(p["stop"], n) if d > 0 else min(p["stop"], n)
            if i - p["i0"] + 1 >= cap[nm]:
                p["exit_next"] = True
        # 2) new signals at the close of bar i -> entry at the open of bar i+1
        if i + 1 >= len(b):
            break
        for nm in ("BB-B", "VOL"):
            d = sig[nm][i]
            if d == 0 or nm in pos:
                continue
            other = [q for k, q in pos.items() if k != nm]
            if other and other[0]["d"] != d:
                skipped_conf += 1; continue
            dist = 1.5 * asma[i] if nm == "BB-B" else 2.5 * arma[i]
            if not dist > 0:
                continue
            risk = risk_long * (1 if d > 0 else short_scale)
            q = min(risk * eq / dist, LEV * eq / c[i])
            q = np.floor(q / STEP + 1e-9) * STEP
            if q < STEP:
                skipped_min += 1; continue
            e = o[i + 1]
            stop = e - d * dist
            if nm == "BB-B":
                stop = max(stop, mid[i]) if d > 0 else min(stop, mid[i])
            pos[nm] = dict(d=d, e=e, stop=stop, dist=dist, q=q, i0=i + 1, ext=e, exit_next=False)
    t = pd.DataFrame(out)
    return t, eq, skipped_min, skipped_conf


def dd(t, start):
    e = start + t.sort_values("exit_t").pnl.cumsum()
    return (1 - e / np.maximum.accumulate(np.r_[start, e.values])[1:]).max() * 100


def report(label, b, lo, hi, start=1000.0, **kw):
    t, eq, smin, sconf = run(b, start, lo=lo, hi=hi, **kw)
    yrs = (pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365.25
    g = t.groupby("leg").agg(n=("R", "size"), R=("R", "mean"))
    s = "  ".join(f"{r.Index} {r.n} trades {r.R:+.2f}R" for r in g.itertuples())
    print(f"{label:46s} ${start:,.0f} -> ${eq:,.0f}  {((eq / start) ** (1 / yrs) - 1) * 100:5.1f}%/yr  worst DD {dd(t, start):4.1f}% (closed trades)"
          f"  {s}  skipped: {smin} below 0.001 BTC, {sconf} opposite")
    return t


def min_size(b, lo, hi):
    """Quantity each short would need at 0.375% risk, by account size, at the signal's price."""
    rows = []
    for nm, col, k, atr in (("BB-B", "bb", 1.5, "atr_sma"), ("VOL", "vol", 2.5, "atr_rma")):
        s = b[(b[col] == -1) & (b.index >= lo) & (b.index < hi)]
        for acct in (500, 1000, 2000, 5000):
            q = np.minimum(0.00375 * acct / (k * s[atr]), LEV * acct / s.close)
            rows.append(dict(leg=nm, account=acct, shorts=len(s), median_qty=q.median(),
                             below_min=(q < STEP).mean() * 100,
                             rounding_err=(1 - np.floor(q / STEP + 1e-9) * STEP / q).clip(upper=1).median() * 100))
    return pd.DataFrame(rows)


def main():
    pd.set_option("display.width", 200)
    ph, bn = prep("phemex_4h.csv"), prep("binance_perp_4h.csv")
    print("Expected TradingView results for btc_bbb_vol.pine ($1,000, 0.75% longs / 0.375% shorts, compounding):\n")
    for trail in ("close", "high"):
        report(f"PHEMEX:BTCUSDT.P Dec 2022 - Nov 2026, VOL trail {trail}", ph, "2022-12-12", "2026-11-22", vol_trail=trail)
    for trail in ("close", "high"):
        t = report(f"BINANCE:BTCUSDT.P Sep 2020 - Oct 2026, VOL trail {trail}", bn, "2020-09-01", "2026-11-01", vol_trail=trail)
        if trail == "close":
            t.to_csv(os.path.join(HERE, "bbb_vol_4h_trades_binance.csv"), index=False)
            y = t.groupby([t.exit_t.dt.year, "leg"]).pnl.sum().unstack().round(0)
            print("\n  By year ($), Binance, VOL trail close:\n" + y.to_string().replace("\n", "\n  ") + "\n")
    t, *_ = run(ph, lo="2022-12-12", hi="2026-11-22")
    t.to_csv(os.path.join(HERE, "bbb_vol_4h_trades_phemex.csv"), index=False)
    print("\nHalf-size shorts vs the 0.001 BTC minimum (Binance perp signals Sep 2020 - Oct 2026):")
    m = min_size(bn, "2020-09-01", "2026-11-01")
    print(m.round({"median_qty": 4, "below_min": 1, "rounding_err": 1}).to_string(index=False))
    m2 = min_size(bn, "2025-01-01", "2026-11-01")
    print("\nSame, 2025-26 only (BTC near $100k):")
    print(m2.round({"median_qty": 4, "below_min": 1, "rounding_err": 1}).to_string(index=False))


if __name__ == "__main__":
    main()
