"""Cash-and-carry on BTC: long spot + short perpetual, collecting funding (Binance data, Jun 2022 - Oct 2026).

P&L per unit notional = funding received by the short + change in basis (perp/spot - 1).
Rules:  always  : hold the whole time
        filter  : hold only while the trailing-N-day mean funding > threshold (decided at each settlement,
                  known before it), paying entry/exit costs on every switch.
Costs per switch (both legs, one way): spot 0.10% + perp 0.06% taker = 0.16% (also 0.05% for maker/VIP).
Capital = spot notional + 1/3 of it as perp margin (3x), so return on capital = P&L / 1.333.
Usage: python carry.py
"""
import numpy as np
import pandas as pd

from fetch_perp_1s import DATA

CAP = 4 / 3


def main():
    f = pd.read_parquet(f"{DATA}/funding.parquet").rate
    f.index = f.index.floor("h")
    f = f[~f.index.duplicated()]
    perp = pd.read_parquet(f"{DATA}/perp_1m.parquet").close.resample("1h").last()
    spot = pd.read_parquet(f"{DATA}/spot_1h.parquet").close
    basis = (perp / spot - 1).dropna()
    b = basis.reindex(f.index, method="ffill")
    db = -b.diff().fillna(0)                         # short perp / long spot gains when basis falls
    df = pd.DataFrame({"fund": f, "db": db, "basis": b}).loc["2022-07":]
    print("Basis (perp/spot - 1) bp: median %.1f, 1%%-99%% %.1f..%.1f" %
          tuple(np.r_[df.basis.median(), df.basis.quantile([.01, .99])] * 1e4))
    print("Funding annualized by year (%% of notional): ",
          (df.fund.groupby(df.index.year).mean() * 3 * 365 * 100).round(1).to_dict())
    print("Share of settlements negative: %.0f%%" % (100 * (df.fund < 0).mean()))
    rows = []
    for cost in (0.16, 0.05):
        for days in (0, 3, 7, 14):
            for thr in ([None] if days == 0 else [0.0, 0.00005, 0.0001]):
                if days == 0:
                    on = pd.Series(True, df.index)
                else:
                    tr = df.fund.rolling(days * 3).mean().shift(1)     # known before this settlement
                    on = tr > thr
                sw = on.astype(int).diff().abs().fillna(on.iloc[0])
                pnl = on * (df.fund + df.db) - sw * cost / 100
                yr = pnl.groupby(pnl.index.year).sum() / CAP * 100
                eq = pnl.cumsum() / CAP * 100
                rows.append({"cost %": cost, "rule": "always" if days == 0 else f"{days}d mean > {thr*1e4:g}bp",
                             "time in %": 100 * on.mean(), "switches/yr": sw.sum() / 4.33,
                             **{str(k): v for k, v in yr.round(2).items()},
                             "ann. % on capital": pnl.sum() / CAP * 100 / 4.33,
                             "max DD %": (eq.cummax() - eq).max()})
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
