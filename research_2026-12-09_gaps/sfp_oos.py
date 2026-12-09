"""SFP leg of BTC 4h SFP+VOL, live rules (sfp_vol_live.py), on periods it was not designed on, with
nearby settings and a random-entry control. R per trade, before costs (fees ~0.03-0.06R a trade at these stops).

  Binance spot  Aug 2017 - Dec 2019   untouched (before the perp and before the live script existed)
  Binance perp  Jan 2020 - Nov 2022   before the Phemex history TradingView was run on
  Phemex perp   Dec 2022 - Nov 2026   the period the live rules were built and checked on (in-sample)
Usage: python sfp_oos.py   (needs fetch_binance_4h.py and fetch_phemex_4h.py output)
"""
import numpy as np
import pandas as pd
import sfp_vol_live as m

PERIODS = [("Binance spot 2017-19 (untouched)", "binance_spot_4h.csv", "2017-08-01", "2020-01-01"),
           ("Binance perp 2020-22", "binance_perp_4h.csv", "2020-01-01", "2022-12-01"),
           ("Binance perp 2022-26", "binance_perp_4h.csv", "2022-12-01", "2026-11-22"),
           ("Phemex perp 2022-26 (in-sample)", "phemex_4h.csv", "2022-12-01", "2026-11-22")]
rng = np.random.default_rng(7)


def leg(b, k=2.0, ema200=True, trail="close", name="SFP"):
    s, _ = m.signals(b, ema200)[name]
    return m.trades(b, s, k, trail)


def stats(t):
    if len(t) < 3:
        return dict(n=len(t), R=np.nan, t=np.nan, yrs="")
    y = t.groupby(t.exit_t.dt.year).R.sum()
    return dict(n=len(t), R=t.R.mean(), t=t.R.mean() / t.R.std() * np.sqrt(len(t)), yrs=f"{(y > 0).sum()}/{len(y)}")


def random_control(b, real, k=2.0, reps=300):
    """Random bars in the same trend state (EMA50/200 and close vs EMA200), same count, same stop and trail."""
    up = ((b.e50 > b.e200) & (b.close > b.e200)).values
    dn = ((b.e50 < b.e200) & (b.close < b.e200)).values
    pool = np.flatnonzero(up | dn)
    n, out = len(real), []
    for _ in range(reps):
        sig = np.zeros(len(b), int)
        pick = rng.choice(pool, size=min(n * 2, len(pool)), replace=False)      # extra: overlaps get skipped
        sig[pick] = np.where(up[pick], 1, -1)
        t = m.trades(b, sig, k, "close")
        out.append(t.R.mean() if len(t) else np.nan)            # all trades: no bias to the start of the period
    out = np.array(out)
    return (out >= real.R.mean()).mean(), np.nanmean(out)


def main():
    rows = []
    for label, f, a, z in PERIODS:
        for look in (15, 20, 25):
            b = m.load(f, look)
            b = b[(b.index >= pd.Timestamp(a) - pd.Timedelta(days=14)) & (b.index < z)]
            for k in (1.5, 2.0, 2.5):
                for rules, kw in (("live", {}), ("rebuild", dict(ema200=False, trail="high"))):
                    if rules == "rebuild" and (look, k) != (20, 2.0):
                        continue
                    t = leg(b, k, **kw); t = t[(t.exit_t >= a) & (t.exit_t < z)]
                    r = dict(period=label, rules=rules, look=look, k=k, **stats(t))
                    if rules == "live" and (look, k) == (20, 2.0):
                        r["p_random"], r["R_random"] = random_control(b, t, k)
                    rows.append(r)
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print("Live rules, chosen setting (20-bar, 2.0 ATR) vs the 4 Dec rebuild rules, and random entries:")
    main_rows = df[(df.look == 20) & (df.k == 2.0)]
    print(main_rows[["period", "rules", "n", "R", "t", "yrs", "p_random", "R_random"]].round(3).to_string(index=False))
    print("\nNearby settings, live rules (mean R per trade; lookback x ATR multiple):")
    live = df[df.rules == "live"]
    print(live.pivot_table(index=["period", "look"], columns="k", values="R").round(3).to_string())
    df.to_csv(m.HERE + "/sfp_oos_results.csv", index=False)


if __name__ == "__main__":
    main()
