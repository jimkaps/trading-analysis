"""SFP 5 bp pull-back filter on the LIVE SFP rules (sfp_vol_live.py: close > EMA200, stop 2 x ATR ratcheted to
close - 2 x ATR at each 4h close), on three periods, with 1-minute fills.

The 30 Nov execution replay (execution/maker_vs_taker.py, on the old rebuild rules) found that entering SFP only
after a 5 bp pull-back within 5 minutes beat a market order by +0.26% (2023-24) and +0.22% (2025-26) a trade.
That was a filter on the signal, so it needed its own test on the real rules. This is it.

  base   : market order at the next 4h open (taker 0.06%), as in the live script.
  filter : post-only limit at L = signal close -/+ (1 tick + off bp), resting W minutes. Filled only once a
           1-minute bar trades 1 tick beyond L (everyone queued at L filled first). Maker 0.01%.
             cancel: not filled -> no trade (the leg is free for the next signal);
             chase : not filled -> market order at the close of minute W (taker).
  Stop from the real entry (entry -/+ 2 x ATR), then the live ratchet; exits as the live script.
Net R = R - fees in R. Periods: Binance spot Aug 2017 - Dec 2019 (untouched), perp 2020 - Nov 2022, perp
Dec 2022 - Nov 2026 (the period the live rules were built on). Luck check: the base trades the filter keeps vs
random subsets of the same size.
Usage: python fetch_binance_1m.py; python sfp_pullback.py
"""
import os
import numpy as np
import pandas as pd
import sfp_vol_live as m

HERE = m.HERE
PERIODS = [("spot 2017-19 (untouched)", "binance_spot_4h.csv", "binance_spot_1m.parquet", 0.01, "2017-08-01", "2020-01-01"),
           ("perp 2020-22", "binance_perp_4h.csv", "binance_perp_1m.parquet", 0.1, "2020-01-01", "2022-12-01"),
           ("perp 2022-26 (built on)", "binance_perp_4h.csv", "binance_perp_1m.parquet", 0.1, "2022-12-01", "2026-11-22")]
TAKER, MAKER, K = 0.0006, 0.0001, 2.0
OFFS, WINS = [0, 2, 5, 10], [1, 5, 15, 60]
MAIN = (5, 5)
rng = np.random.default_rng(11)


class Minutes:
    def __init__(self, df):
        self.t = df.index.values.astype("datetime64[m]").astype("int64")
        self.lo, self.hi, self.cl = (df[c].values.astype(float) for c in ("low", "high", "close"))

    def window(self, T, W):
        a = np.searchsorted(self.t, T); z = np.searchsorted(self.t, T + W)
        return self.lo[a:z], self.hi[a:z], self.cl[a:z], z - a


def run(b, sig, mn, tick, off, W, mode, maker_fee=True):
    """mode 'base' | 'cancel' | 'chase'. Returns the trades taken and, per signal, whether the limit filled."""
    o, h, l, c, a = (b[x].values for x in ("open", "high", "low", "close", "atr"))
    tm = b.index.values.astype("datetime64[m]").astype("int64"); t = b.index
    out, i, n = [], 0, len(b)
    while i < n - 1:
        d = sig[i]
        if d == 0 or not a[i] > 0:
            i += 1; continue
        dist = K * a[i]
        fee_in, how = TAKER, "market"
        e = o[i + 1]
        if mode != "base":
            L = c[i] - d * (tick + c[i] * off / 1e4)
            lo, hi, cl, cnt = mn.window(tm[i + 1], W)
            if cnt == 0:
                how = "no data"                                 # keep the market order
            elif (lo <= L - tick).any() if d > 0 else (hi >= L + tick).any():
                e, fee_in, how = L, (MAKER if maker_fee else TAKER), "limit"
            elif mode == "cancel":
                i += 1; continue
            else:
                e, how = cl[-1], "chase"
        j = i + 1
        stop = e - d * dist
        while True:
            if j > i + 1 and (d > 0 and o[j] <= stop or d < 0 and o[j] >= stop):
                x = o[j]; break
            if d > 0 and l[j] <= stop or d < 0 and h[j] >= stop:
                x = stop; break
            if j - i >= m.BARS or j == n - 1:
                x = o[j + 1] if j + 1 < n else c[j]; j = min(j + 1, n - 1); break
            new = c[j] - d * K * a[j]
            stop = max(stop, new) if d > 0 else min(stop, new)
            j += 1
        R = d * (x - e) / dist
        out.append(dict(sig=t[i], exit_t=t[j], side=d, entry=e, exit=x, how=how, R=R,
                        Rnet=R - (fee_in * e + TAKER * x) / dist))
        i = j
    return pd.DataFrame(out)


def filled_mask(b, trades, mn, tick, off, W):
    """For each base trade: would the limit have filled within W minutes?"""
    pos = b.index.get_indexer(trades.sig)
    c = b.close.values; tm = b.index.values.astype("datetime64[m]").astype("int64")
    f = []
    for p, d in zip(pos, trades.side):
        L = c[p] - d * (tick + c[p] * off / 1e4)
        lo, hi, _, cnt = mn.window(tm[p + 1], W)
        f.append(True if cnt == 0 else bool((lo <= L - tick).any() if d > 0 else (hi >= L + tick).any()))
    return np.array(f)


def main():
    rows, sel, yrs_by = [], [], {}
    for label, f4, f1, tick, a, z in PERIODS:
        b = m.load(f4)
        b = b[(b.index >= pd.Timestamp(a) - pd.Timedelta(days=14)) & (b.index < z)]
        mn = Minutes(pd.read_parquet(os.path.join(HERE, f1)))
        sig = m.signals(b)["SFP"][0]
        yrs = (pd.Timestamp(z) - pd.Timestamp(a)).days / 365.25
        keep = lambda t: t[(t.exit_t >= a) & (t.exit_t < z)]
        base = keep(run(b, sig, mn, tick, 0, 1, "base"))
        rows.append(dict(period=label, variant="base (market)", off=np.nan, W=np.nan, n=len(base), fill=100.0,
                         R=base.R.mean(), Rnet=base.Rnet.mean(), Ryr=base.Rnet.sum() / yrs, dRyr=0.0))
        for off in OFFS:
            for W in WINS:
                for mode in ("cancel", "chase"):
                    for mk in (True, False):
                        if not mk and (off, W) != MAIN:
                            continue
                        tr = keep(run(b, sig, mn, tick, off, W, mode, mk))
                        fill = 100 * (tr.how == "limit").mean() if mode == "chase" else np.nan
                        rows.append(dict(period=label, variant=f"{mode}{'' if mk else ' (taker fee)'}", off=off, W=W,
                                         n=len(tr), fill=fill, R=tr.R.mean(), Rnet=tr.Rnet.mean(),
                                         Ryr=tr.Rnet.sum() / yrs, dRyr=(tr.Rnet.sum() - base.Rnet.sum()) / yrs))
                fm = filled_mask(b, base, mn, tick, off, 5) if W == 5 else None
                if fm is not None:
                    kept, skip = base.Rnet[fm], base.Rnet[~fm]
                    sims = np.array([base.Rnet.values[rng.choice(len(base), fm.sum(), replace=False)].mean()
                                     for _ in range(5000)])
                    sel.append(dict(period=label, off=off, n=len(base), kept=fm.sum(), R_kept=kept.mean(),
                                    R_skipped=skip.mean(), p_random=(sims >= kept.mean()).mean()))
        print(label, "done", flush=True)
    r = pd.DataFrame(rows); s = pd.DataFrame(sel)
    pd.set_option("display.width", 220)
    per = [p[0] for p in PERIODS]
    print("\nMain variant: 5 bp pull-back within 5 minutes (net R after fees; R/yr = total net R per year)")
    mv = r[(r.variant.str.startswith("base")) | ((r.off == MAIN[0]) & (r.W == MAIN[1]))]
    print(mv[["period", "variant", "n", "fill", "Rnet", "Ryr", "dRyr"]].round(3).to_string(index=False))
    print("\nWhich base trades the filter keeps (W = 5 min): net R of kept vs skipped; p = share of random subsets"
          " of the same size doing as well")
    print(s.round(3).to_string(index=False))
    g = r[r.variant.isin(["cancel", "chase"])]
    pv = g.pivot_table(index=["variant", "off", "W"], columns="period", values="dRyr")[per]
    pv["all 3 > 0"] = (pv > 0).all(axis=1)
    print("\nAll settings: change in total net R per year vs the market entry")
    print(pv.round(2).to_string())
    print(f"\nSettings better in all three periods: {int(pv['all 3 > 0'].sum())} of {len(pv)}")
    r.to_csv(os.path.join(HERE, "sfp_pullback_results.csv"), index=False)
    s.to_csv(os.path.join(HERE, "sfp_pullback_selection.csv"), index=False)


if __name__ == "__main__":
    main()
