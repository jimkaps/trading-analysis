"""Exit methods not tested before, on the three BTC 4h trend legs: SFP and VOL (live rules, sfp_vol_live.py)
and BB-B (4h Bollinger 30 / 2.5, EMA200, ../research_2026-12-09_gaps/bbb_vol_4h.py).

Rules written before running (9 Dec 2026):
  Entries are FIXED: the baseline's own trades (one at a time per leg). Every exit method is applied to exactly
  those entries, so the comparison is paired and isolates the exit (an earlier exit could in reality free the leg
  for an extra trade; that effect is ignored).
  R = profit / initial risk actually used (position sized to a fixed risk per trade), net of 0.06% fee a side
  and 0.01% funding per 8h on the size still held (charged on both sides: conservative).
  Fills on 4h bars: a gap through the stop fills at the open; stop before target when both fall in one bar;
  break-even and trailing moves act from the next bar; time exit at the open after the leg's bar cap.

  Methods (each leg keeps its own initial stop and trail unless the method replaces them):
    base                  : the leg's own exit (SFP 2 ATR / VOL 2.5 ATR ratcheted to close - k*ATR at each close,
                            60 bars; BB-B max(1.5 ATR, middle band), trailed to the middle band, 100 bars)
    swing trail n         : stop ratchets to the last confirmed swing low (n bars each side) - 0.1 ATR (n = 2, 3, 5)
    swing init n          : initial stop at the last confirmed swing low - 0.1 ATR (0.5-4 ATR), then the base trail
    swing init+trail n    : both
    psar a/m              : stop ratchets to Parabolic SAR started at the initial stop (step a, max m:
                            0.01/0.10, 0.02/0.20, 0.03/0.30)
    regime wide-hi f      : volatility regime at entry = ATR/price vs its median over the past year (2,190 bars).
                            High vol: stop distance (initial and ATR trail) x f, low vol: / f   (f = 1.25, 1.5)
    regime tight-hi f     : the reverse (high vol / f, low vol x f)
    regime TP3-hi / -lo   : add a 3R take-profit in high-vol (or low-vol) regimes only
    regime psar-hi / -lo  : PSAR 0.02/0.20 trail in high-vol (or low-vol) regimes, base otherwise
    partial x% at yR      : take x% (50, 33) off at +yR (1, 2, 3), rest on the base exit
    BE at yR              : stop to entry + fees once +yR was reached (1, 1.5, 2)
    partial 50% at yR+BE  : half off at yR, stop to break-even on the rest (y = 1, 2)
  Judged on three periods: Binance spot Aug 2017-Dec 2019, Binance perp 2020-Nov 2022, Binance perp Dec 2022-Nov 2026.
  A method "beats base" only if its mean R is higher in all three periods for that leg.
Usage: python btc_exits.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
GAPS = os.path.join(HERE, "..", "research_2026-12-09_gaps")
sys.path.insert(0, GAPS)
import sfp_vol_live as live  # noqa: E402

FEE, FUND_BAR = 0.0006, 0.00005          # fee per side; funding per 4h bar (0.01% per 8h)
PERIODS = [("2017-19 spot", "binance_spot_4h.csv", "2017-08-01", "2020-01-01"),
           ("2020-22 perp", "binance_perp_4h.csv", "2020-01-01", "2022-12-01"),
           ("2022-26 perp", "binance_perp_4h.csv", "2022-12-01", "2026-11-22")]
YEAR_BARS = 2190


def prep(file):
    b = live.load(file)                                    # atr (RMA), e50, e200, lo20, hi20, big
    c, h, l = b.close, b.high, b.low
    pc = c.shift()
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    b["atr_sma"] = tr.rolling(14).mean()
    b["mid"] = c.rolling(30).mean(); sd = c.rolling(30).std(ddof=0)
    up, dn = b.mid + 2.5 * sd, b.mid - 2.5 * sd
    bb_l = (c > up) & ~(c.shift() > up.shift()) & (c > b.e200)
    bb_s = (c < dn) & ~(c.shift() < dn.shift()) & (c < b.e200)
    b["bb"] = np.where(bb_l, 1, np.where(bb_s, -1, 0))
    natr = b.atr / c
    b["hivol"] = natr > natr.rolling(YEAR_BARS, min_periods=500).median().shift()
    b["hishare"] = b.hivol.mean()
    for n in (2, 3, 4, 5, 6, 8):                           # last swing low/high confirmed by this bar's close
        w = 2 * n + 1
        sl = l.where(l == l.rolling(w, center=True).min())
        sh = h.where(h == h.rolling(w, center=True).max())
        b[f"swl{n}"] = sl.shift(n).ffill()
        b[f"swh{n}"] = sh.shift(n).ffill()
    return b


def base_trades(b, leg):
    """Baseline trades: the entry bars (signal index) of the leg's own exit, one trade at a time."""
    if leg == "BB-B":
        sig = b.bb.values
    else:
        sig = live.signals(b, True)[leg][0]
    m = Method("base")
    out, i, n = [], 0, len(b)
    while i < n - 1:
        if sig[i] == 0 or not b.atr.values[i] > 0:
            i += 1; continue
        r = simulate(b, leg, i, sig[i], m)
        out.append(r)
        i = r["j"]
    return out


class Method:
    def __init__(self, name, trail="base", init="base", swing=0, psar=(0.02, 0.2), kmul=(1.0, 1.0),
                 tp=None, partial=None, be=None, regime_switch=None, clamp=True, rand_seed=None):
        self.name, self.trail, self.init, self.swing, self.psar = name, trail, init, swing, psar
        self.clamp, self.rand_seed = clamp, rand_seed
        self.kmul, self.tp, self.partial, self.be, self.regime_switch = kmul, tp, partial, be, regime_switch


ARR = {}


def arrays(b):
    k = id(b)
    if k not in ARR:
        ARR[k] = {c: b[c].values for c in b.columns}
    return ARR[k]


def simulate(b, leg, i, d, m):
    a = arrays(b)
    o, h, l, c, atr, mid = a["open"], a["high"], a["low"], a["close"], a["atr"], a["mid"]
    n = len(o)
    hi = bool(a["hivol"][i])
    if m.rand_seed is not None:                            # luck control: regime assigned at random (same share)
        hi = np.random.default_rng((m.rand_seed, i)).random() < a["hishare"][0]
    k = {"SFP": 2.0, "VOL": 2.5, "BB-B": 1.5}[leg]
    cap = 100 if leg == "BB-B" else 60
    trail, tp, init = m.trail, m.tp, m.init
    if m.regime_switch:                                     # (what, when): applies in 'hi' or 'lo' regime only
        what, when = m.regime_switch
        on = hi if when == "hi" else not hi
        if on and what == "tp3": tp = 3.0
        if on and what == "psar": trail = "psar"
    kf = m.kmul[0] if hi else m.kmul[1]
    e = o[i + 1]
    atr0 = (a["atr_sma"] if leg == "BB-B" else atr)[i]
    dist = k * kf * atr0
    stop = e - d * dist
    if leg == "BB-B" and m.clamp:
        stop = max(stop, mid[i]) if d > 0 else min(stop, mid[i])
    if init == "swing":
        lvl = (a[f"swl{m.swing}"] if d > 0 else a[f"swh{m.swing}"])[i]
        if lvl == lvl:
            sdist = d * (e - lvl) + 0.1 * atr[i]
            sdist = min(max(sdist, 0.5 * atr[i]), 4 * atr[i])
            stop = e - d * sdist
    risk = d * (e - stop)
    if not risk > 0:
        risk = 0.5 * atr[i]; stop = e - d * risk
    left, R, cost, bars = 1.0, 0.0, 0.0, 0
    tgt = e + d * tp * risk if tp else None
    ptgt = e + d * m.partial[1] * risk if m.partial else None
    be_t = e + d * m.be * risk if m.be else None
    be_done = False
    # PSAR state
    sar, ep, af = stop, (h[i + 1] if d > 0 else l[i + 1]), m.psar[0]
    j = i + 1
    while True:
        bars += 1
        cost += FUND_BAR * e / risk * left
        # gap through stop
        if d > 0 and o[j] <= stop or d < 0 and o[j] >= stop:
            x = o[j]; why = "stop gap"; break
        if bars > cap or j == n - 1:                      # time exit at this open
            x = o[j]; why = "time"; break
        if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
            x = stop; why = "stop"; break
        if tgt is not None and (d > 0 and h[j] >= tgt or d < 0 and l[j] <= tgt):
            x = max(tgt, o[j]) if d > 0 else min(tgt, o[j]); why = "target"; break
        if ptgt is not None and left == 1.0 and (d > 0 and h[j] >= ptgt or d < 0 and l[j] <= ptgt):
            f = m.partial[0]
            px = max(ptgt, o[j]) if d > 0 else min(ptgt, o[j])
            R += f * d * (px - e) / risk
            cost += f * FEE * (e + px) / risk
            left -= f
        # end of bar j: updates act from bar j+1
        if be_t is not None and not be_done and (d > 0 and h[j] >= be_t or d < 0 and l[j] <= be_t):
            be_done = True
            bel = e * (1 + d * 2 * FEE)
            stop = max(stop, bel) if d > 0 else min(stop, bel)
        if trail == "base":
            new = mid[j] if leg == "BB-B" else c[j] - d * k * kf * atr[j]
        elif trail == "swing":
            new = (a[f"swl{m.swing}"][j] - 0.1 * atr[j]) if d > 0 else (a[f"swh{m.swing}"][j] + 0.1 * atr[j])
        elif trail == "psar":
            if d > 0:
                if h[j] > ep: ep = h[j]; af = min(af + m.psar[0], m.psar[1])
                sar = sar + af * (ep - sar)
                sar = min(sar, l[j], l[j - 1])
            else:
                if l[j] < ep: ep = l[j]; af = min(af + m.psar[0], m.psar[1])
                sar = sar + af * (ep - sar)
                sar = max(sar, h[j], h[j - 1])
            new = sar
        if new == new:
            stop = max(stop, new) if d > 0 else min(stop, new)
        j += 1
    R += left * d * (x - e) / risk
    cost += left * FEE * (e + x) / risk
    return dict(i=i, j=j, t=b.index[i + 1], exit_t=b.index[j], d=d, R=R - cost, why=why, bars=bars)


def methods():
    ms = [Method("base")]
    for n in (2, 3, 5):
        ms.append(Method(f"swing trail {n}", trail="swing", swing=n))
        ms.append(Method(f"swing init {n}", init="swing", swing=n))
        ms.append(Method(f"swing init+trail {n}", init="swing", trail="swing", swing=n))
    for p in ((0.01, 0.10), (0.02, 0.20), (0.03, 0.30)):
        ms.append(Method(f"psar {p[0]}/{p[1]}", trail="psar", psar=p))
    ms.append(Method("BB-B start stop 1.5 ATR, no middle-band floor", clamp=False))
    for n in (4, 6, 8):
        ms.append(Method(f"swing trail {n}", trail="swing", swing=n))
    for f in (1.1, 1.25, 1.5, 1.75):
        ms.append(Method(f"regime wide-hi {f}", kmul=(f, 1 / f)))
        ms.append(Method(f"regime tight-hi {f}", kmul=(1 / f, f)))
    for w in ("hi", "lo"):
        ms.append(Method(f"regime TP3-{w}", regime_switch=("tp3", w)))
        ms.append(Method(f"regime psar-{w}", regime_switch=("psar", w)))
    for f in (0.5, 0.33):
        for y in (1, 2, 3):
            ms.append(Method(f"partial {int(f * 100)}% at {y}R", partial=(f, y)))
    for y in (1, 1.5, 2):
        ms.append(Method(f"BE at {y}R", be=y))
    for y in (1, 2):
        ms.append(Method(f"partial 50% at {y}R+BE", partial=(0.5, y), be=y))
    return ms


def stats(R, t):
    R = np.asarray(R); n = len(R)
    eq = np.cumsum(R); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    y = pd.Series(R, index=t).groupby(pd.DatetimeIndex(t).year).sum()
    return dict(n=n, R=R.mean(), totR=R.sum(), ddR=dd, mar=R.sum() / dd if dd > 0 else np.nan, t=R.mean() / R.std(ddof=1) * np.sqrt(n),
                yrs=f"{(y > 0).sum()}/{len(y)}")


def main():
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    rows = []
    for label, f, lo, hi in PERIODS:
        b = prep(os.path.join(GAPS, f))
        for leg in ("SFP", "VOL", "BB-B"):
            base = [r for r in base_trades(b, leg) if lo <= str(r["t"]) < hi]
            bR = np.array([r["R"] for r in base])
            for m in methods():
                rs = [simulate(b, leg, r["i"], r["d"], m) for r in base]
                R = np.array([r["R"] for r in rs])
                diff = R - bR
                s = stats(R, [r["exit_t"] for r in rs])
                s.update(period=label, leg=leg, method=m.name, dR=diff.mean(),
                         t_diff=diff.mean() / diff.std(ddof=1) * np.sqrt(len(diff)) if diff.std() > 0 else 0.0,
                         bars=np.mean([r["bars"] for r in rs]))
                rows.append(s)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "btc_exits_results.csv"), index=False)
    nm = len(methods()) - 1
    print(f"{nm} exit variants x 3 legs x 3 periods. R per trade net of fees and funding; dR = method - base "
          f"(paired, same entries); t_diff = t-stat of dR.\n")
    for leg in ("SFP", "VOL", "BB-B"):
        g = df[df.leg == leg]
        piv = g.pivot_table(index="method", columns="period", values="R", sort=False)
        dpv = g.pivot_table(index="method", columns="period", values="dR", sort=False)
        tpv = g.pivot_table(index="method", columns="period", values="t_diff", sort=False)
        ddv = g.pivot_table(index="method", columns="period", values="ddR", sort=False)
        mv = g.pivot_table(index="method", columns="period", values="mar", sort=False)
        out = pd.concat({"R/trade": piv, "dR vs base": dpv, "t(dR)": tpv, "worst DD (R)": ddv, "total R / DD": mv}, axis=1)
        out["beats base in 3/3"] = (dpv > 0).all(axis=1)
        out.loc["base", "beats base in 3/3"] = False
        ns = g[g.method == "base"].set_index("period").n
        print(f"=== {leg}  (trades: " + ", ".join(f"{p} {v}" for p, v in ns.items()) + ")")
        print(out.round(3).to_string())
        print()
    win = df[df.method != "base"].groupby(["leg", "method"]).dR.apply(lambda s: (s > 0).all())
    print("Variants that beat base in all three periods:")
    print(win[win].to_string() if win.any() else "  none")
    print(f"(By chance alone, about 1 in 8 variants with no real effect would beat base in 3 periods: "
          f"~{len(win) / 8:.0f} of {len(win)}.)")
    mw = df[df.method != "base"].groupby(["leg", "method"]).apply(
        lambda g: (g.mar.values > df[(df.method == "base") & (df.leg == g.name[0])].set_index("period").loc[g.period].mar.values).all())
    print("\nVariants with a better total R / worst DD in all three periods:")
    print(mw[mw].to_string() if mw.any() else "  none")
    luck(df)


def luck(df):
    """Regime variants vs the same rule with the high/low label assigned at random (100 draws)."""
    print("\nRegime luck check: share of random-regime draws with total R at least as high (per period)")
    tests = [("BB-B", "regime wide-hi 1.5", (1.5, 1 / 1.5)), ("BB-B", "regime wide-hi 1.25", (1.25, 0.8)),
             ("VOL", "regime wide-hi 1.25", (1.25, 0.8)), ("VOL", "regime wide-hi 1.1", (1.1, 1 / 1.1))]
    for label, f, lo, hi in PERIODS:
        b = prep(os.path.join(GAPS, f))
        for leg, name, km in tests:
            base = [r for r in base_trades(b, leg) if lo <= str(r["t"]) < hi]
            real = df[(df.leg == leg) & (df.method == name) & (df.period == label)].totR.iloc[0]
            draws = []
            for seed in range(100):
                m = Method("rand", kmul=km, rand_seed=seed)
                draws.append(sum(simulate(b, leg, r["i"], r["d"], m)["R"] for r in base))
            draws = np.array(draws)
            print(f"  {label}  {leg:5s} {name:22s} real {real:7.1f}R  random median {np.median(draws):7.1f}R  "
                  f"share >= real {(draws >= real).mean():.2f}")


if __name__ == "__main__":
    main()
