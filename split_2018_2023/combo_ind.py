"""Combinations of indicators, split 2018-22 / 2023-26 (NQ, ES, gold, BTC; 1h, 4h, daily).
Building blocks (each a long-short position series):
  trend filters T (9): close vs EMA50, close vs EMA200, close vs SMA100, EMA20 vs EMA50, MACD(12,26) vs 0,
      Supertrend(10,3), close vs Ichimoku cloud, close vs EMA50 when ADX(14) > 20, Donchian 55/20 state
  timing signals E (10): RSI(2) <10/>90 out at 50, Stochastic <20/>80 out at 50, Bollinger 2 sd fade out at mid,
      RSI(14) vs 50, Donchian 20/10 breakout, Keltner 2 ATR breakout, Heikin-Ashi colour, MACD(8,17,9) signal
      cross, EMA 5/20 cross, 3 lower closes -> long (3 higher -> short) held 3 bars
Combinations:
  T x E : take E only when it agrees with T (buy the dip only in an uptrend, breakouts only with the trend) - 90
  T x T : be in only when two trend filters agree - 36
  votes : sign of the sum of the 9 trend filters when |sum| >= 5 / 7 / 9; and of all 19 blocks when |sum| >= 7/10/13 - 6
Each long-short and long-only. Costs as ind_suite.py. Pick = best 2018-22 Sharpe per market x timeframe x combo type;
luck = 100 circular shifts of the pick's positions; also compared with the better of its two parts (unseen Sharpe)."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from ind_suite import load_m, resample, ema, sma, atr, rsi, hold_until, supertrend, adx, backtest, period_stats, COST

def blocks(b):
    c = b.close; T, E = {}, {}
    T["close>EMA50"] = np.sign(c - ema(c, 50)); T["close>EMA200"] = np.sign(c - ema(c, 200)); T["close>SMA100"] = np.sign(c - sma(c, 100))
    T["EMA20>EMA50"] = np.sign(ema(c, 20) - ema(c, 50)); T["MACD>0"] = np.sign(ema(c, 12) - ema(c, 26)); T["Supertrend10/3"] = supertrend(b, 10, 3)
    tk = (b.high.rolling(9).max() + b.low.rolling(9).min()) / 2; kj = (b.high.rolling(26).max() + b.low.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((b.high.rolling(52).max() + b.low.rolling(52).min()) / 2).shift(26)
    T["Ichimoku cloud"] = pd.Series(np.where(c > np.maximum(sa, sb), 1, np.where(c < np.minimum(sa, sb), -1, 0)), index=b.index)
    T["EMA50 & ADX>20"] = np.sign(c - ema(c, 50)) * (adx(b) > 20)
    hh, ll, xh, xl = (b.high.rolling(55).max().shift(), b.low.rolling(55).min().shift(), b.high.rolling(20).max().shift(), b.low.rolling(20).min().shift())
    T["Donchian55/20"] = hold_until(c > hh, c < xl, c < ll, c > xh)
    r2 = rsi(c, 2); E["RSI2 rev"] = hold_until(r2 < 10, r2 > 50, r2 > 90, r2 < 50)
    k = (100 * (c - b.low.rolling(14).min()) / (b.high.rolling(14).max() - b.low.rolling(14).min())).rolling(3).mean()
    E["Stoch rev"] = hold_until(k < 20, k > 50, k > 80, k < 50)
    mid = sma(c, 20); sd = c.rolling(20).std(ddof=0); E["BB2 fade"] = hold_until(c < mid - 2 * sd, c > mid, c > mid + 2 * sd, c < mid)
    E["RSI14>50"] = np.sign(rsi(c, 14) - 50)
    h20, l20, h10, l10 = (b.high.rolling(20).max().shift(), b.low.rolling(20).min().shift(), b.high.rolling(10).max().shift(), b.low.rolling(10).min().shift())
    E["Donchian20/10"] = hold_until(c > h20, c < l10, c < l20, c > h10)
    e20 = ema(c, 20); a = atr(b); E["Keltner2"] = hold_until(c > e20 + 2 * a, c < e20, c < e20 - 2 * a, c > e20)
    hc = ((b.open + b.high + b.low + c) / 4).to_numpy(); ho = hc.copy(); ho[0] = b.open.iloc[0]
    for i in range(1, len(ho)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    E["HA colour"] = pd.Series(np.sign(hc - ho), index=b.index)
    m = ema(c, 8) - ema(c, 17); E["MACD sig"] = np.sign(m - ema(m, 9)); E["EMA5/20"] = np.sign(ema(c, 5) - ema(c, 20))
    dn3 = (c < c.shift()) & (c.shift() < c.shift(2)) & (c.shift(2) < c.shift(3)); up3 = (c > c.shift()) & (c.shift() > c.shift(2)) & (c.shift(2) > c.shift(3))
    s3 = pd.Series(np.where(dn3, 1, np.where(up3, -1, np.nan)), index=b.index).ffill(limit=2).fillna(0); E["3-bar reversal"] = s3
    return {k: v.fillna(0) for k, v in T.items()}, {k: v.fillna(0) for k, v in E.items()}

def combos(T, E):
    for (tn, t), (en, e) in itertools.product(T.items(), E.items()):
        yield "T x E", f"{en} | {tn}", e.where(np.sign(e) == np.sign(t), 0), (t, e)
    for (an, a), (bn, bb) in itertools.combinations(T.items(), 2):
        yield "T x T", f"{an} & {bn}", a.where(a == bb, 0), (a, bb)
    st = sum(T.values())
    for k in (5, 7, 9):
        yield "vote", f"trend vote |sum|>={k} of 9", np.sign(st).where(st.abs() >= k, 0), None
    sa = st + sum(E.values())
    for k in (7, 10, 13):
        yield "vote", f"all-19 vote |sum|>={k}", np.sign(sa).where(sa.abs() >= k, 0), None

def setup(mk, tf, m):
    b = resample(m, tf, mk); b = b[b.index >= "2017-01-01"]
    r = b.close.pct_change().fillna(0).to_numpy()
    fund = 0.000005 * {"1h": 1, "4h": 4, "1D": 24}[tf] if mk == "btc" else 0.0
    idx = b.index.tz_convert(None) if b.index.tz is not None else b.index
    return b, r, fund, idx.normalize(), (365 if mk == "btc" else 252)

def sharpe(p, r, mk, fund, day, ann):
    st = period_stats(backtest(pd.Series(np.asarray(p, float)), r, COST[mk], fund, day)[0], ann)
    return st

if __name__ == "__main__":
    mk = sys.argv[1]; m = load_m(mk); rows = []; luck = []
    for tf in ("1h", "4h", "1D"):
        b, r, fund, day, ann = setup(mk, tf, m)
        T, E = blocks(b)
        cache = {}
        def st_of(p, mode):
            pp = (p if mode == "long-short" else p.clip(lower=0)).to_numpy()
            return sharpe(pp, r, mk, fund, day, ann)
        res = []
        for typ, name, p, parts in combos(T, E):
            for mode in ("long-short", "long-only"):
                s = st_of(p, mode)
                row = dict(mkt=mk, tf=tf, type=typ, rule=name, mode=mode, train_sh=s["train"][0], test_sh=s["test"][0],
                           test_ret=s["test"][1], test_dd=s["test"][2])
                if parts is not None:
                    ps = [st_of(x, mode) for x in parts]
                    row["parts_train_best"] = max(x["train"][0] for x in ps); row["parts_test_best"] = max(x["test"][0] for x in ps)
                res.append((row, p))
        rows += [x[0] for x in res]
        df = pd.DataFrame([x[0] for x in res])
        # luck for picks per type x mode
        for (typ, mode), g in df.groupby(["type", "mode"]):
            i = g.train_sh.idxmax(); row, p = res[i]
            pp = (p if mode == "long-short" else p.clip(lower=0)).to_numpy(); rng = np.random.default_rng(0); sh = []
            for k in range(100):
                s2 = sharpe(np.roll(pp, rng.integers(len(pp) // 10, len(pp) * 9 // 10)), r, mk, fund, day, ann); sh.append((s2["train"][0], s2["test"][0]))
            sh = np.array(sh)
            luck.append({**row, "luck_train_p95": np.percentile(sh[:, 0], 95), "luck_test_p95": np.percentile(sh[:, 1], 95),
                         "pick_test_pctile": (g.test_sh < row["test_sh"]).mean() * 100})
        print(mk, tf, flush=True)
    pd.DataFrame(rows).to_csv(f"results/combo_ind_{mk}.csv", index=False)
    pd.DataFrame(luck).to_csv(f"results/combo_ind_luck_{mk}.csv", index=False)
