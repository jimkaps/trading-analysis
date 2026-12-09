"""Checks on the TradingView 80% rule trade lists (market_profile/tv_check/*_v3.csv), 9 Dec 2026.

1. Every trade should open and close on the same New York day, by the session end (15:55 NQ/ES, 13:25 gold)
   or the early-close halt; anything else is a leak past a halt the script didn't know about.
2. Trades on CME early-close days and on 9 Jan 2025 (US day of mourning: CME equity index halt 09:30 ET).
3. Trades shorter than a minute: how many, and their P&L.
Usage: python market_profile/tv_trade_check.py
"""
import pandas as pd
from pathlib import Path

D = Path(__file__).resolve().parent / "tv_check"
E1300 = {20231123, 20240115, 20240219, 20240527, 20240619, 20240704, 20240902, 20241128, 20250120, 20250217,
         20250526, 20250619, 20250704, 20250901, 20251127, 20260119, 20260216, 20260525, 20260619, 20260703,
         20260907, 20261126}
E1315 = {20231124, 20240703, 20241129, 20241224, 20250703, 20251128, 20251224, 20261127, 20261224}
MOURN = {20250109}
END = {"MNQ": "15:55", "MES": "15:55", "MGC": "13:25"}


def trades(f):
    t = pd.read_csv(f)
    t["Date and time"] = pd.to_datetime(t["Date and time"])
    en = t[t.Type.str.startswith("Entry")].set_index("Trade number")
    ex = t[t.Type.str.startswith("Exit")].set_index("Trade number")
    out = pd.DataFrame({"entry": en["Date and time"], "exit": ex["Date and time"], "side": en.Type.str[6:],
                        "pe": en["Price USD"], "px": ex["Price USD"], "signal": ex.Signal, "pnl": ex["Net PnL USD"]})
    out["key"] = out.entry.dt.strftime("%Y%m%d").astype(int)
    return out


def main():
    for f in sorted(D.glob("*_v3.csv")):
        mkt = f.stem.split("_")[2]
        t = trades(f)
        end = END[mkt]
        late = t[(t.exit.dt.date != t.entry.dt.date) | (t.exit.dt.strftime("%H:%M") > end)]
        early = t[t.key.isin(E1300 | E1315)]
        mourn = t[t.key.isin(MOURN)]
        quick = t[(t.exit - t.entry) < pd.Timedelta(minutes=1)]
        print(f"\n{f.stem}: {len(t)} trades, net ${t.pnl.sum():,.0f}")
        print(f"  ends after {end} or on another day: {len(late)}")
        if len(late):
            print(late[["entry", "exit", "side", "signal", "pnl"]].to_string())
        print(f"  on early-close days: {len(early)}" + ("" if early.empty else
              "\n" + early[["entry", "exit", "signal", "pnl"]].to_string()))
        print(f"  on 9 Jan 2025: {len(mourn)}")
        print(f"  closed within the entry minute: {len(quick)} trades, net ${quick.pnl.sum():,.0f}, "
              f"wins {(quick.pnl > 0).sum()}, by exit: {quick.signal.value_counts().to_dict()}")


if __name__ == "__main__":
    main()


def expected_early_closes(years=(2023, 2024, 2025, 2026)):
    """CME equity-index early closes from the holiday rules: 13:00 ET on US federal market holidays that CME trades
    (MLK, Presidents, Memorial, Juneteenth, Independence Day (observed), Labor, Thanksgiving); 13:15 ET on the day
    after Thanksgiving, Christmas Eve (Mon-Thu) and 3 July when 4 July is a Tue-Fri."""
    from datetime import date, timedelta

    def nth(y, m, wd, n):           # n-th weekday (0=Mon) of a month; n=-1 = last
        if n > 0:
            d = date(y, m, 1); d += timedelta((wd - d.weekday()) % 7); return d + timedelta(7 * (n - 1))
        d = date(y, m + 1, 1) - timedelta(1); return d - timedelta((d.weekday() - wd) % 7)

    def observed(d):
        return d - timedelta(1) if d.weekday() == 5 else d + timedelta(1) if d.weekday() == 6 else d
    k = lambda d: d.year * 10000 + d.month * 100 + d.day
    e13, e1315 = set(), set()
    for y in years:
        tg = nth(y, 11, 3, 4)
        e13 |= {k(nth(y, 1, 0, 3)), k(nth(y, 2, 0, 3)), k(nth(y, 5, 0, -1)), k(observed(date(y, 6, 19))),
                k(observed(date(y, 7, 4))), k(nth(y, 9, 0, 1)), k(tg)}
        e1315.add(k(tg + timedelta(1)))
        if date(y, 12, 24).weekday() < 4:
            e1315.add(k(date(y, 12, 24)))
        if date(y, 7, 4).weekday() in (1, 2, 3, 4):
            e1315.add(k(date(y, 7, 3)))
    lo = 20231101                    # the TradingView test starts Dec 2023
    return {x for x in e13 if x >= lo}, {x for x in e1315 if x >= lo}


if __name__ == "__main__":
    a, b = expected_early_closes()
    print("\nHoliday list vs the rules: 13:00 missing", sorted(a - E1300), "extra", sorted(E1300 - a),
          "| 13:15 missing", sorted(b - E1315), "extra", sorted(E1315 - b))
    print("Not in the rules: 9 Jan 2025 (Carter day of mourning, CME equity index halted 09:30 ET; no regular session,"
          " and no TradingView trade that day). Gold (metals) traded normal hours.")
