"""The two BTC trend strategies (4h SFP+VOL, 60-min BB(20,3) breakout) on ~30 coins.

Same rules as execution/strategies.py (which matches the live bot and TradingView), run on Binance
USDT-M perpetual 15-minute bars (stops and trailing checked every 15 minutes; entry at the open of the
next 15-min bar after the signal bar closes). Costs per side: 0.06% taker fee + slippage (0.02% BTC/ETH,
0.05% other coins), plus the real funding paid/received while the trade is open.

Sizing as the bot: 1% equity risk per trade, max 3x leverage; returns are % of equity, not compounded.

Checks (backtest-standards):
  * random entries: same trend filter (SFP+VOL: EMA50/200 on 4h; BB60: side of the 20-bar mean),
    same stop, trail and time exit, same number of trades, 200 draws -> edge over luck;
  * pick coins on 2020-2022 only, then look at those coins on untouched 2023 - Oct 2026;
  * one variant: alt signals only when BTC's own 4h EMA50/200 trend agrees.
Usage: python altcoins/alt_backtest.py   (after fetch_alts.py)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "execution"))
from strategies import sim, atr, bars  # noqa: E402

DATA = ROOT / "data" / "alts"
OUT = Path(__file__).resolve().parent
FEE = 0.06
SPLIT, END = pd.Timestamp("2023-01-01"), pd.Timestamp("2026-11-01")
RISK, LEV = 1.0, 3.0
NRAND = 200
rng = np.random.default_rng(7)


def load(sym):
    m = pd.read_parquet(DATA / f"{sym}_15m.parquet")
    f = DATA / f"{sym}_funding.parquet"
    fu = pd.read_parquet(f).rate if f.exists() else pd.Series(dtype=float)
    return m, fu


def endpos(base, b, tf):
    return np.searchsorted(base.index.values, (b.index + pd.Timedelta(minutes=tf)).values) - 1


def run(base, pos, dirs, dist, mode, maxbars, mid=None):
    O, H, L, C = (base[c].to_numpy(float) for c in ("open", "high", "low", "close"))
    mid = mid if mid is not None else np.zeros(len(O))
    ent, xj, xpx, kind = sim(pos.astype(np.int64), dirs.astype(np.int64), dist.astype(float),
                             O, H, L, C, mid, mode, maxbars)
    ok = ent >= 0
    e = O[ent[ok]]
    return pd.DataFrame({"t": base.index[ent[ok]], "tx": base.index[xj[ok]] + pd.Timedelta(minutes=15),
                         "dir": dirs[ok], "entry": e, "exit": xpx[ok], "stopfrac": dist[ok] / e})


def costs(t, fu, slip):
    """Net % move per trade (fees, slippage, funding) and R, % of equity at 1% risk / 3x cap."""
    gross = t.dir * (t.exit / t.entry - 1) * 100
    fund = np.zeros(len(t))
    if len(fu):
        cs = np.concatenate([[0], fu.cumsum().to_numpy()])
        a = np.searchsorted(fu.index.values, t.t.values)
        b = np.searchsorted(fu.index.values, t.tx.values)
        fund = (cs[b] - cs[a]) * 100 * t.dir.to_numpy()   # longs pay positive funding
    t = t.assign(net=gross - 2 * (FEE + slip) - fund, fund=fund)
    t["R"] = t.net / (t.stopfrac * 100)
    t["lev"] = np.minimum(RISK / (t.stopfrac * 100), LEV)
    t["pct_eq"] = t.net * t.lev                                # % of equity
    return t


# ---------------------------------------------------------------- signals
def sfp_vol_signals(base, btc_up=None):
    b = bars(base, 240)
    e = endpos(base, b, 240)
    a = atr(b).to_numpy()
    up = (b.close.ewm(span=50, adjust=False).mean() > b.close.ewm(span=200, adjust=False).mean())
    if btc_up is not None:
        bu = btc_up.reindex(b.index).ffill().fillna(False).astype(bool)
    lo20, hi20 = b.low.rolling(20).min().shift(), b.high.rolling(20).max().shift()
    body = (b.close - b.open).abs()
    big = (b.volume > 2 * b.volume.rolling(50).mean().shift()) & (body > 0.8 * a)
    out = []
    for name, l, s, k in (("SFP", (b.low < lo20) & (b.close > lo20) & up,
                           (b.high > hi20) & (b.close < hi20) & ~up, 2.0),
                          ("VOL", big & (b.close > b.open) & up, big & (b.close < b.open) & ~up, 2.5)):
        if btc_up is not None:
            l, s = l & bu, s & ~bu
        sel = np.where((l | s).to_numpy())[0]
        sel = sel[sel >= 200]
        dirs = np.where(l.to_numpy()[sel], 1, -1)
        out.append(dict(name=name, pos=e[sel], dirs=dirs, dist=k * a[sel], mode=0, maxbars=60 * 16,
                        pool_pos=e[200:], pool_dir=np.where(up.to_numpy()[200:], 1, -1),
                        pool_dist=k * a[200:], mid=None))
    return out


def bb60_signals(base):
    b = bars(base, 60)
    e = endpos(base, b, 60)
    mid = b.close.rolling(20).mean()
    sd = b.close.rolling(20).std(ddof=0)
    upb, dnb = mid + 3 * sd, mid - 3 * sd
    lg = (b.close > upb) & ~(b.close.shift() > upb.shift())
    sh = (b.close < dnb) & ~(b.close.shift() < dnb.shift())
    a = (1.5 * atr(b)).to_numpy()
    sel = np.where((lg | sh).to_numpy())[0]
    mid15 = np.full(len(base), np.nan)
    mid15[e] = mid.to_numpy()
    mid15 = pd.Series(mid15).ffill().to_numpy()
    ok = np.arange(len(b)) >= 20
    return [dict(name="BB60", pos=e[sel], dirs=np.where(lg.to_numpy()[sel], 1, -1), dist=a[sel], mode=1,
                 maxbars=50 * 4, pool_pos=e[ok], pool_dir=np.where((b.close > mid).to_numpy()[ok], 1, -1),
                 pool_dist=a[ok], mid=mid15)]


def random_R(base, fu, slip, s, n_by_period):
    """Mean R of random entries (same filter/exits), per period, over NRAND draws."""
    pool = np.where(np.isfinite(s["pool_dist"]) & (s["pool_dist"] > 0))[0]
    times = base.index[np.minimum(s["pool_pos"][pool] + 1, len(base) - 1)]
    res = {}
    for per, (lo, hi), n in n_by_period:
        p = pool[(times >= lo) & (times < hi)]
        if n < 5 or len(p) < n:
            res[per] = np.nan
            continue
        means = []
        for _ in range(NRAND):
            pick = np.sort(rng.choice(p, n, replace=False))
            t = run(base, s["pool_pos"][pick], s["pool_dir"][pick], s["pool_dist"][pick], s["mode"],
                    s["maxbars"], s["mid"])
            if len(t):
                means.append(costs(t, fu, slip).R.mean())
        res[per] = np.mean(means)
    return res


def stats(t):
    if len(t) < 2:
        return dict(n=len(t), R=np.nan, t=np.nan, eq_yr=np.nan, dd=np.nan, yrs_pos="")
    yrs = max((t.t.max() - t.t.min()).days / 365.25, 0.5)
    eq = t.sort_values("tx").pct_eq.cumsum()
    by = t.groupby(t.t.dt.year).pct_eq.sum()
    return dict(n=len(t), R=t.R.mean(), t=t.R.mean() / t.R.std(ddof=1) * np.sqrt(len(t)),
                eq_yr=t.pct_eq.sum() / yrs, dd=(eq.cummax().clip(lower=0) - eq).max(),
                yrs_pos=f"{(by > 0).sum()}/{len(by)}")


PERIODS = {"train": (pd.Timestamp("2020-01-01"), SPLIT), "test": (SPLIT, END)}


def main():
    syms = sys.argv[1:] or sorted(p.name.split("_15m")[0] for p in DATA.glob("*_15m.parquet"))
    btc = bars(load("BTCUSDT")[0], 240)
    btc_up = btc.close.ewm(span=50, adjust=False).mean() > btc.close.ewm(span=200, adjust=False).mean()
    btc_up.index = btc_up.index + pd.Timedelta(hours=4)       # known at the bar close
    rows, trades = [], []
    for sym in syms:
        base, fu = load(sym)
        slip = 0.02 if sym in ("BTCUSDT", "ETHUSDT") else 0.05
        for strat, sigs in (("SFP+VOL", sfp_vol_signals(base)), ("BB60", bb60_signals(base)),
                            ("SFP+VOL btc-filter", sfp_vol_signals(base, btc_up) if sym != "BTCUSDT" else None)):
            if sigs is None:
                continue
            parts = []
            for s in sigs:
                t = run(base, s["pos"], s["dirs"], s["dist"], s["mode"], s["maxbars"], s["mid"])
                t = costs(t, fu, slip).assign(half=s["name"])
                t["pct_eq"] *= 0.5 if strat.startswith("SFP") else 1.0   # SFP and VOL each half risk
                parts.append((s, t))
            t_all = pd.concat([p[1] for p in parts], ignore_index=True)
            t_all = t_all[t_all.t < END]
            rnd = {"train": [], "test": []}
            if not strat.endswith("filter"):
                for s, t in parts:
                    nb = [(k, v, ((t.t >= v[0]) & (t.t < v[1])).sum()) for k, v in PERIODS.items()]
                    r = random_R(base, fu, slip, s, nb)
                    for k in rnd:
                        rnd[k].append((r[k], nb[[x[0] for x in nb].index(k)][2]))
            for per, (lo, hi) in PERIODS.items():
                tp = t_all[(t_all.t >= lo) & (t_all.t < hi)]
                st = stats(tp)
                rr = [(r, n) for r, n in rnd[per] if np.isfinite(r) and n]
                st["rand_R"] = sum(r * n for r, n in rr) / sum(n for _, n in rr) if rr else np.nan
                st["fund_R"] = (tp.fund / (tp.stopfrac * 100)).mean() if len(tp) else np.nan
                rows.append(dict(coin=sym.replace("USDT", ""), strategy=strat, period=per,
                                 start=base.index[0].date(), **st))
            trades.append(t_all.assign(coin=sym.replace("USDT", ""), strategy=strat))
        print(sym, "done", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "alt_results.csv", index=False, float_format="%.4f")
    pd.concat(trades).to_parquet(OUT / "alt_trades.parquet")


if __name__ == "__main__":
    main()
