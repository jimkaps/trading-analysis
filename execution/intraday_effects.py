"""Short-horizon BTC effects on Binance perp 1-minute bars, 2023-01 .. 2026-10, split 2023-24 / 2025-26.

All returns are gross, in basis points, signed in the trade's direction. Costs to beat (round trip):
taker/taker 12 bp (Phemex), maker in + taker out 7 bp, maker/maker 2 bp (plus ~2.5 bp adverse selection
per maker leg, from maker_vs_taker.py).

A. Funding settlements (00/08/16 UTC): returns before and after, by the size of the funding rate.
B. Liquidation-style moves: 1-min |return| > k x its 24h std AND volume > m x its 24h median; fade them.
C. Order-flow imbalance: taker-buy share of 1-min (and 5-min) volume -> next 1/5/15-min return.
D. Hour of day: mean return per UTC hour, picked on 2023-24, traded on 2025-26.
Usage: python intraday_effects.py
"""
import numpy as np
import pandas as pd

from fetch_perp_1s import DATA

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)


def per(idx):
    return np.where(idx.year <= 2024, "2023-24", "2025-26")


def tstat(x):
    x = x.dropna()
    return x.mean() / (x.std() / np.sqrt(len(x))) if len(x) > 2 else np.nan


def summary(df, val, by):
    g = df.groupby(by)[val]
    return pd.DataFrame({"n": g.size(), "mean bp": g.mean(), "t": g.apply(tstat), "hit %": g.apply(lambda x: 100 * (x > 0).mean())})


def main():
    m = pd.read_parquet(f"{DATA}/perp_1m.parquet").loc["2022-12-01":]
    c = m.close
    lr = np.log(c)
    fwd = lambda k: (lr.shift(-k) - lr) * 1e4            # from this bar's close to k bars later
    m = m.loc["2023-01-01":]

    # ---------- A. funding settlements
    f = pd.read_parquet(f"{DATA}/funding.parquet").rate
    f.index = f.index.floor("min")
    f = f[~f.index.duplicated()].loc["2023-01-01":"2026-10-31"]
    S = f.index
    rows = []
    for s, r in f.items():
        try:
            p = lambda dt: lr.asof(s + pd.Timedelta(minutes=dt))
            rows.append({"t": s, "rate bp": r * 1e4,
                         "-60..0": (p(-1) - p(-61)) * 1e4, "-10..0": (p(-1) - p(-11)) * 1e4,
                         "0..+5": (p(4) - p(-1)) * 1e4, "0..+15": (p(14) - p(-1)) * 1e4,
                         "0..+60": (p(59) - p(-1)) * 1e4})
        except KeyError:
            pass
    A = pd.DataFrame(rows).set_index("t")
    A["period"] = per(A.index)
    A["funding"] = pd.cut(A["rate bp"], [-99, 0, 0.99, 1.01, 99], labels=["<0", "0-1bp", "=1bp (base)", ">1bp"])
    print("===== A. Returns around funding settlements (bp, unsigned price change) =====")
    print(A.groupby(["period", "funding"], observed=True)[["-60..0", "-10..0", "0..+5", "0..+15", "0..+60"]]
          .mean().round(2).join(A.groupby(["period", "funding"], observed=True).size().rename("n")))
    # baseline: same clock minutes on other hours (non-settlement)
    base = pd.DataFrame({"0..+15": fwd(15)})
    base = base[(base.index.minute == 59)]
    base["settle"] = ((base.index.hour + 1) % 8 == 0)
    base["period"] = per(base.index)
    print("baseline hh:59 -> +15 min, all hours vs settlement hours:")
    print(base.groupby(["period", "settle"])["0..+15"].agg(["mean", "std", "size"]).round(2))

    # ---------- B. liquidation-style moves
    r1 = (lr.diff() * 1e4).loc[m.index]
    sd = r1.rolling(1440, min_periods=600).std().shift(1)
    vmed = m.volume.rolling(1440, min_periods=600).median().shift(1)
    out = []
    for k in (4, 6, 8):
        for vm in (5, 10):
            ev = (r1.abs() > k * sd) & (m.volume > vm * vmed)
            ev = ev & ~ev.shift(1, fill_value=False).rolling(15, min_periods=1).max().astype(bool)  # 15-min cooldown
            idx = ev[ev].index
            d = -np.sign(r1[idx])                              # fade
            for h in (1, 5, 15, 60):
                x = d * fwd(h).reindex(idx)
                for p_ in ("2023-24", "2025-26"):
                    sel = x[per(idx) == p_]
                    out.append({"k sd": k, "vol x": vm, "h min": h, "period": p_, "n": len(sel),
                                "fade bp": sel.mean(), "t": tstat(sel)})
    B = pd.DataFrame(out).pivot_table(index=["k sd", "vol x", "h min"], columns="period", values=["n", "fade bp", "t"])
    print("\n===== B. Fading liquidation-style 1-min moves (gross bp, + = reversal) =====")
    print(B.round(2))

    # ---------- C. order-flow imbalance
    print("\n===== C. Taker-buy imbalance -> next return (gross bp, by imbalance decile) =====")
    for agg in (1, 5):
        mm = m[["close", "volume", "taker_buy"]].resample(f"{agg}min").agg({"close": "last", "volume": "sum", "taker_buy": "sum"})
        imb = (2 * mm.taker_buy - mm.volume) / mm.volume
        l2 = np.log(mm.close)
        D = pd.DataFrame({"imb": imb, "period": per(mm.index)})
        for h in (1, 3):
            D[f"next {h * agg}m"] = (l2.shift(-h) - l2) * 1e4
        D["dec"] = D.groupby("period").imb.transform(lambda s: pd.qcut(s, 10, labels=False, duplicates="drop"))
        t = D.groupby(["period", "dec"])[[f"next {agg}m", f"next {3 * agg}m"]].mean().unstack(0).round(2)
        print(f"-- {agg}-min bars"); print(t.T)

    # ---------- D. hour of day
    h1 = (lr.resample("1h").last().diff() * 1e4).loc["2023-01-01":]
    H = pd.DataFrame({"r": h1, "hour": h1.index.hour, "dow": h1.index.dayofweek, "period": per(h1.index)})
    hh = H.pivot_table(index="hour", columns="period", values="r", aggfunc="mean")
    ht = H.groupby(["period", "hour"]).r.apply(tstat).unstack(0)
    print("\n===== D. Mean return per UTC hour (bp) =====")
    print(hh.round(2).join(ht.round(2), rsuffix=" t").T.to_string())
    print("correlation of hourly means 2023-24 vs 2025-26: %.2f" % hh.corr().iloc[0, 1])
    top = hh["2023-24"].nlargest(4).index; bot = hh["2023-24"].nsmallest(4).index
    for p_ in ("2023-24", "2025-26"):
        s = H[H.period == p_]
        L = s[s.hour.isin(top)].r; Sh = -s[s.hour.isin(bot)].r
        print(f"{p_}: long best-4 hours {L.mean():.2f} bp/h (t {tstat(L):.2f}), short worst-4 {Sh.mean():.2f} bp/h (t {tstat(Sh):.2f})")


if __name__ == "__main__":
    main()
