"""Indicator suite on NQ, ES, gold (HistData index 1-min) and BTC (Binance), split 2018-22 / 2023-26.
Every rule is a position (+1 long, -1 short, 0 flat) decided at a bar close and held from the next bar.
Families: EMA/SMA cross, price vs EMA/SMA, MACD, RSI momentum, RSI reversion, Stochastic reversion, Donchian
breakout, Keltner breakout, Supertrend, Ichimoku, ADX-filtered EMA, Bollinger reversion, Heikin-Ashi.
Each in long-short and long-only versions. Timeframes: 1h, 4h, daily (index days 18:00-18:00 NY, BTC UTC days)
and an intraday 5-min version on NQ/ES regular hours, flat at the close (no overnight).
Costs a side: NQ/ES 0.006 % (MNQ/MES 2 ticks + commission), gold 0.010 %, BTC 0.07 % + funding 0.0005 %/h.
Selection: inside each market x timeframe x family the best 2018-22 Sharpe is the pick; its 2023-26 Sharpe is
reported with its percentile among the family. Luck: 100 circular shifts of the pick's own position series
(same exposure, same holding lengths, timing destroyed); "beats luck" = above the 95th percentile.
Long-only rules are also compared with buy & hold."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from common import TRAIN, TEST

COST = {"nq": 0.00006, "es": 0.00006, "xau": 0.0001, "btc": 0.0007}

def load_m(mk):
    if mk == "btc":
        return pd.read_parquet("data/btc_1m.parquet")
    return pd.read_parquet(f"data/{mk}_1m.parquet")

def resample(m, tf, mk):
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if mk == "btc":
        return m.resample(tf, label="left", closed="left").agg(agg).dropna()
    x = m.tz_convert("America/New_York")
    if tf == "1D":
        x.index = x.index + pd.Timedelta(hours=6)          # 18:00 NY -> midnight: one bar per futures session
        b = x.resample("1D").agg(agg).dropna(); b = b[b.index.dayofweek < 5]; return b
    if tf == "5min_rth":
        b = x.resample("5min").agg(agg).dropna()
        mm = b.index.hour * 60 + b.index.minute
        return b[(mm >= 570) & (mm < 960)]
    return x.resample(tf, offset="18h" if tf == "4h" else None).agg(agg).dropna()

# ---------------- indicators ----------------
def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def sma(s, n): return s.rolling(n).mean()
def atr(b, n=14):
    pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()
def rsi(c, n):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / v)
def hold_until(enter_l, exit_l, enter_s, exit_s):
    """stateful: enter on signal, hold until exit condition."""
    el, xl, es_, xs = (a.to_numpy() for a in (enter_l, exit_l, enter_s, exit_s))
    p = np.zeros(len(el)); cur = 0
    for i in range(len(el)):
        if cur == 1 and xl[i]: cur = 0
        elif cur == -1 and xs[i]: cur = 0
        if cur == 0:
            if el[i]: cur = 1
            elif es_[i]: cur = -1
        p[i] = cur
    return pd.Series(p, index=enter_l.index)
def supertrend(b, n, k):
    a = atr(b, n); hl2 = (b.high + b.low) / 2; up = (hl2 - k * a).to_numpy().copy(); dn = (hl2 + k * a).to_numpy().copy(); c = b.close.to_numpy()
    fu, fd = up.copy(), dn.copy(); d = np.ones(len(c))
    for i in range(1, len(c)):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        d[i] = 1 if c[i] > fd[i - 1] else -1 if c[i] < fu[i - 1] else d[i - 1]
    return pd.Series(d, index=b.index)
def adx(b, n=14):
    up = b.high.diff(); dn = -b.low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(b, n); pdi = 100 * pd.Series(pdm, index=b.index).ewm(alpha=1 / n, adjust=False).mean() / a
    ndi = 100 * pd.Series(ndm, index=b.index).ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi); return dx.ewm(alpha=1 / n, adjust=False).mean()

def rules(b):
    """yield (family, name, long-short position series)"""
    c = b.close
    for typ, f in (("EMA", ema), ("SMA", sma)):
        for fa, sl in itertools.product([5, 10, 20, 50], [20, 50, 100, 200]):
            if fa < sl: yield ("MA cross", f"{typ} {fa}/{sl}", np.sign(f(c, fa) - f(c, sl)))
        for n in (10, 20, 50, 100, 200):
            yield ("Price vs MA", f"close vs {typ}{n}", np.sign(c - f(c, n)))
    for fa, sl, sg in ((12, 26, 9), (8, 17, 9), (5, 35, 5)):
        m = ema(c, fa) - ema(c, sl); s = ema(m, sg)
        yield ("MACD", f"MACD {fa}/{sl}/{sg} vs signal", np.sign(m - s))
        yield ("MACD", f"MACD {fa}/{sl} vs zero", np.sign(m))
    for n in (7, 14, 21):
        yield ("RSI momentum", f"RSI{n} vs 50", np.sign(rsi(c, n) - 50))
    for n, lo in itertools.product([2, 3, 14], [5, 10, 20, 30]):
        r = rsi(c, n); hi = 100 - lo
        yield ("RSI reversion", f"RSI{n} <{lo} / >{hi}, out at 50", hold_until(r < lo, r > 50, r > hi, r < 50))
    k = 100 * (c - b.low.rolling(14).min()) / (b.high.rolling(14).max() - b.low.rolling(14).min()); k = k.rolling(3).mean()
    for lo in (10, 20):
        yield ("Stochastic reversion", f"Stoch14 <{lo}/>{100-lo}, out at 50", hold_until(k < lo, k > 50, k > 100 - lo, k < 50))
    for en, ex in itertools.product([10, 20, 55], [5, 10, 20]):
        if ex < en:
            hh, ll = b.high.rolling(en).max().shift(), b.low.rolling(en).min().shift()
            xh, xl = b.high.rolling(ex).max().shift(), b.low.rolling(ex).min().shift()
            yield ("Donchian breakout", f"Donchian {en}/{ex}", hold_until(c > hh, c < xl, c < ll, c > xh))
    for kk in (1.5, 2.0, 2.5):
        e = ema(c, 20); a = atr(b)
        yield ("Keltner breakout", f"Keltner EMA20 +/- {kk} ATR, out at EMA", hold_until(c > e + kk * a, c < e, c < e - kk * a, c > e))
    for n, kk in itertools.product([7, 10, 14], [2, 3, 4]):
        yield ("Supertrend", f"Supertrend {n}/{kk}", supertrend(b, n, kk))
    tk = (b.high.rolling(9).max() + b.low.rolling(9).min()) / 2; kj = (b.high.rolling(26).max() + b.low.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((b.high.rolling(52).max() + b.low.rolling(52).min()) / 2).shift(26)
    top, bot = np.maximum(sa, sb), np.minimum(sa, sb)
    yield ("Ichimoku", "above cloud & tenkan>kijun", pd.Series(np.where((c > top) & (tk > kj), 1, np.where((c < bot) & (tk < kj), -1, 0)), index=b.index))
    yield ("Ichimoku", "close vs cloud", pd.Series(np.where(c > top, 1, np.where(c < bot, -1, 0)), index=b.index))
    ad = adx(b)
    for th in (20, 25):
        for n in (20, 50):
            yield ("ADX + EMA", f"close vs EMA{n} when ADX>{th}", np.sign(c - ema(c, n)) * (ad > th))
    for n, kk in itertools.product([20], [2.0, 2.5, 3.0]):
        mid = sma(c, n); sd = c.rolling(n).std(ddof=0)
        yield ("Bollinger reversion", f"BB{n} {kk}sd fade, out at mid", hold_until(c < mid - kk * sd, c > mid, c > mid + kk * sd, c < mid))
    hac = (b.open + b.high + b.low + c) / 4; ho = hac.to_numpy().copy(); hc = hac.to_numpy(); o = b.open.to_numpy()
    ho[0] = o[0]
    for i in range(1, len(ho)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    yield ("Heikin-Ashi", "HA colour", pd.Series(np.sign(hc - ho), index=b.index))

def backtest(p, r, cost, fund, day, flat_mask=None):
    p = p.fillna(0).to_numpy(float)
    if flat_mask is not None: p = np.where(flat_mask, 0, p)
    held = np.r_[0, p[:-1]]
    ret = held * r - np.abs(np.diff(np.r_[0, p])) * cost - np.abs(held) * fund
    return pd.Series(ret, index=day).groupby(level=0).sum(), int((np.diff(np.r_[0, p]) != 0).sum())

def period_stats(dr, ann):
    out = {}
    for lab, (a, b) in (("train", TRAIN), ("test", TEST)):
        x = dr[(dr.index >= a) & (dr.index < b)]
        sh = x.mean() / x.std() * np.sqrt(ann) if x.std() > 0 else np.nan
        eq = x.cumsum(); out[lab] = (sh, x.mean() * ann * 100, (eq - eq.cummax()).min() * 100)
    return out

if __name__ == "__main__":
    rows = []
    mkts = sys.argv[1:] or ["nq", "es", "xau", "btc"]
    for mk in mkts:
        m = load_m(mk)
        tfs = ["1h", "4h", "1D"] + (["5min_rth"] if mk in ("nq", "es") else [])
        for tf in tfs:
            b = resample(m, tf, mk)
            b = b[b.index >= "2017-01-01"]
            r = b.close.pct_change().fillna(0).to_numpy()
            hours = {"1h": 1, "4h": 4, "1D": 24, "5min_rth": 1 / 12}[tf]
            fund = 0.000005 * hours if mk == "btc" else 0.0
            idx = b.index.tz_convert(None) if b.index.tz is not None else b.index
            day = idx.normalize()
            ann = 365 if mk == "btc" else 252
            flat = None
            if tf == "5min_rth":
                mm = b.index.hour * 60 + b.index.minute
                flat = np.asarray(mm >= 950)                       # flat from 15:50 bar: closed at 15:55
                r = np.where(np.r_[True, day[1:] != day[:-1]], 0, r)   # no overnight return in the intraday version
            bh = period_stats(pd.Series(r, index=day).groupby(level=0).sum(), ann)
            rows.append(dict(mkt=mk, tf=tf, family="Buy & hold", rule="buy & hold", mode="long",
                             train_sh=bh["train"][0], train_ret=bh["train"][1], train_dd=bh["train"][2],
                             test_sh=bh["test"][0], test_ret=bh["test"][1], test_dd=bh["test"][2], trades=0))
            for fam, name, p in rules(b):
                for mode in ("long-short", "long-only"):
                    pp = p if mode == "long-short" else p.clip(lower=0)
                    dr, ntr = backtest(pp, r, COST[mk], fund, day, flat)
                    st = period_stats(dr, ann)
                    rows.append(dict(mkt=mk, tf=tf, family=fam, rule=name, mode=mode, train_sh=st["train"][0], train_ret=st["train"][1],
                                     train_dd=st["train"][2], test_sh=st["test"][0], test_ret=st["test"][1], test_dd=st["test"][2], trades=ntr))
            print(mk, tf, "done", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(f"results/ind_suite_{'_'.join(mkts)}.csv", index=False)
