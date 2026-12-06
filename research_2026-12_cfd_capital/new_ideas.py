"""Five new strategy ideas, not tied to IBS and not tested in this repo before (6 Dec 2026).

Rules fixed before running, no tuning. Two periods each, Trading 212 CFD costs:
0.02% a round trip on index CFDs (0.03% gold, 0.05% silver), overnight financing per calendar night =
US 3-month T-bill + 2.5% a year on longs, a flat 2.5% a year charge on shorts, 0.5% FX on P&L.
Per GBP 10k account, 1x position (pairs: 1x each leg), not compounded.

  N1 FOMC pre-announcement drift (Lucca & Moench 2015): long the Nasdaq-100 from 14:00 New York the day
     before a scheduled FOMC statement to 13:55 on the day. FOMC days are found from the data (the
     federalreserve.gov calendar is blocked here): Wednesdays whose 14:00-15:00 move (statement + 14:30
     press conference) is the largest against its 60-day median, top 8 per year, 5+ weeks apart, 2019-26. Luck: random Wednesdays.
  N2 VIX term structure: hold QQQ while VIX / VIX3M < 0.95 at the close (calm, contango), else flat.
     Compared with buy & hold and with QQQ above its 200-day average.
  N3 Pairs mean reversion: QQQ/SPY, SPY/IWM, GLD/SLV. z = (log ratio - 20-day mean) / 20-day sd.
     |z| > 2 -> short the rich leg, long the cheap leg, equal size; exit |z| < 0.5 or after 10 days.
  N4 Halloween (Bouman & Jacobsen 2002): hold QQQ November-April, flat May-October. vs all year.
  N5 Gold by session (Dukascopy XAUUSD 1-min): N5a buy 18:00 New York, sell 03:00 New York (= London
     08:00), one night of financing; N5b buy 03:00, sell 17:00 New York... computed as 03:00-16:55.
     Luck not needed: both halves of the day are reported, they cover all hours.

Usage: python new_ideas.py DATA_DIR
"""
import sys
import numpy as np
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
sys.argv = [sys.argv[0], D]
import cfd_capital_sim as s

ACC = 10_000.0
rng = np.random.default_rng(5)
idx = s.idx
fin_long = s.fin_rate()
gap = pd.Series(idx, index=idx).diff().dt.days.shift(-1).fillna(1)


def fx_net(g, cost, fin=0.0):
    return g - cost - fin - 0.005 * np.abs(g)


def report(name, tr, periods):
    """tr: Series of per-trade net returns indexed by exit date."""
    out = []
    for lo, hi, lab in periods:
        x = tr.loc[lo:hi].dropna()
        if len(x) < 5:
            continue
        yrs = (min(pd.Timestamp(hi), tr.index[-1]) - max(pd.Timestamp(lo), tr.index[0])).days / 365.25
        eq = (x * ACC).cumsum(); dd = (eq - eq.cummax()).min()
        yearly = (x * ACC).groupby(x.index.year).sum()
        out.append(dict(idea=name, period=lab, trades=len(x), per_yr=round(len(x) / yrs, 1),
                        win=round((x > 0).mean(), 2), net_pct=round(x.mean() * 100, 3),
                        t=round(x.mean() / x.std() * np.sqrt(len(x)), 1), gbp_yr=round(x.sum() * ACC / yrs),
                        worst_dd=round(dd), years_up=f"{(yearly > 0).sum()}/{len(yearly)}"))
    return out


def daily_report(name, pnl, periods):
    """pnl: daily net P&L per GBP 1 of exposure."""
    out = []
    for lo, hi, lab in periods:
        p = pnl.loc[lo:hi] * ACC
        yrs = (p.index[-1] - p.index[0]).days / 365.25
        eq = p.cumsum(); dd = (eq - eq.cummax()).min()
        yearly = p.groupby(p.index.year).sum()
        out.append(dict(idea=name, period=lab, gbp_yr=round(p.sum() / yrs), worst_dd=round(dd),
                        score=round(p.sum() / yrs / -dd * 1000), sharpe=round(p.mean() / p.std() * np.sqrt(252), 2),
                        years_up=f"{(yearly > 0).sum()}/{len(yearly)}"))
    return out


# ---------------- N1 FOMC ----------------------------------------------------------------
def load_min(f):
    m = pd.read_parquet(f"{D}/{f}")
    m.index = m.index.tz_convert("America/New_York")
    return m


ndx = load_min("ndx_1m.parquet")
ndx = ndx[ndx.index.dayofweek < 5]
ndx["day"] = ndx.index.normalize().tz_localize(None)
ndx["hm"] = ndx.index.hour * 100 + ndx.index.minute


def at(m, hm):  # open of the bar starting at hh:mm, per day
    return m[m.hm == hm].set_index("day")["open"]


p1400, p1430, p1500, p1355 = at(ndx, 1400), at(ndx, 1430), at(ndx, 1500), at(ndx, 1355)
# Since 2019 every scheduled meeting has a 14:30 press conference and minutes releases do not, so the
# 14:00-15:00 move picks meeting days cleanly; use 2019-26 only.
mv = (p1430 / p1400 - 1).abs() + (p1500 / p1430 - 1).abs()
ratio = mv / mv.rolling(60, min_periods=20).median().shift(1)
wed = ratio[(ratio.index.dayofweek == 2) & (ratio.index.year >= 2019)].dropna()
fomc = []
for y, grp in wed.groupby(wed.index.year):
    chosen = []
    for d, _ in grp.sort_values(ascending=False).items():
        if all(abs((d - c).days) >= 35 for c in chosen):
            chosen.append(d)
        if len(chosen) == 8:
            break
    fomc += sorted(chosen)
fomc = pd.DatetimeIndex(sorted(fomc))
KNOWN_2022 = pd.to_datetime(["2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27",
                             "2022-09-21", "2022-11-02", "2022-12-14"])

days = p1400.index


def overnight_14(dlist):
    rows = []
    for d in dlist:
        i = days.searchsorted(d)
        if i == 0 or i >= len(days) or days[i] != d or d not in p1355.index:
            continue
        prev = days[i - 1]
        g = p1355[d] / p1400[prev] - 1
        nights = (d - prev).days
        fin = (fin_long.reindex([prev]).fillna(0.065).iloc[0]) * nights / 365
        rows.append((d, fx_net(g, 0.0002, fin)))
    return pd.Series(dict(rows))


N1 = overnight_14(fomc)
all_wed = days[days.dayofweek == 2]
non_fomc_wed = all_wed[~all_wed.isin(fomc) & (all_wed.year >= 2019)]
base_wed = overnight_14(non_fomc_wed)

# ---------------- N2 VIX term structure ---------------------------------------------------
vix = pd.read_csv(f"{D}/VIX.csv", index_col=0, parse_dates=True)["Close"].reindex(idx)
vix3m = pd.read_csv(f"{D}/VIX3M.csv", index_col=0, parse_dates=True)["Close"].reindex(idx)
calm = ((vix / vix3m) < 0.95).astype(float).where(vix3m.notna(), 0.0)
N2 = s.sleeve_pnl("QQQ", calm)
BH = s.sleeve_pnl("QQQ", pd.Series(1.0, index=idx))
c = s.px["QQQ"]["Close"].reindex(idx)
T200 = s.sleeve_pnl("QQQ", (c > c.rolling(200).mean()).astype(float))

# ---------------- N3 pairs ------------------------------------------------------------------
COSTS = {"QQQ": 0.0002, "SPY": 0.0002, "IWM": 0.0003, "GLD": 0.0003, "SLV": 0.0005}


def pairs(a, b):
    A = s.px[a]["Adj Close"].reindex(idx); B = s.px[b]["Adj Close"].reindex(idx) if b in s.px else \
        pd.read_csv(f"{D}/{b}.csv", index_col=0, parse_dates=True)["Adj Close"].reindex(idx)
    lr = np.log(A / B)
    z = (lr - lr.rolling(20).mean()) / lr.rolling(20).std()
    rows = []
    i, n = 0, len(idx)
    while i < n - 1:
        if pd.notna(z.iloc[i]) and abs(z.iloc[i]) > 2:
            side = -np.sign(z.iloc[i])  # +1 = long A short B
            j = i + 1
            while j < n - 1 and abs(z.iloc[j]) >= 0.5 and j - i < 10:
                j += 1
            ra = A.iloc[j] / A.iloc[i] - 1; rb = B.iloc[j] / B.iloc[i] - 1
            g = side * (ra - rb)
            nights = (idx[j] - idx[i]).days
            fl = fin_long.iloc[i:j].mean()
            fin = (fl + 0.025) * nights / 365  # one leg long, one short
            cost = COSTS[a] + COSTS[b]
            rows.append((idx[j], g - cost - fin - 0.005 * (abs(ra) + abs(rb))))
            i = j + 1
        else:
            i += 1
    return pd.Series(dict(rows))


s.px["SLV"] = pd.read_csv(f"{D}/SLV.csv", index_col=0, parse_dates=True)
N3 = {f"{a}/{b}": pairs(a, b) for a, b in [("QQQ", "SPY"), ("SPY", "IWM"), ("GLD", "SLV")]}

# ---------------- N4 Halloween ---------------------------------------------------------------
months = pd.Series(idx.month, index=idx)
N4 = s.sleeve_pnl("QQQ", months.isin([11, 12, 1, 2, 3, 4]).astype(float))
N4_summer = s.sleeve_pnl("QQQ", (~months.isin([11, 12, 1, 2, 3, 4])).astype(float))

# ---------------- N5 gold sessions -------------------------------------------------------------
N5 = {}
try:
    xau = load_min("xau_1m.parquet")
    xau = xau[xau.index.dayofweek < 5]
    xau["day"] = xau.index.normalize().tz_localize(None)
    xau["hm"] = xau.index.hour * 100 + xau.index.minute
    g1800, g0300, g1655 = at(xau, 1800), at(xau, 300), at(xau, 1655)
    rows_a, rows_b = [], []
    gd = g0300.index
    for d in gd:
        # N5a: from 18:00 the previous weekday evening (Mon: skip, market opened Sunday) to 03:00 today
        prev = d - pd.Timedelta(days=1)
        if prev in g1800.index:
            g = g0300[d] / g1800[prev] - 1
            fin = fin_long.reindex([prev]).fillna(0.065).iloc[0] / 365
            rows_a.append((d, fx_net(g, 0.0003, fin)))
        if d in g1655.index:
            g = g1655[d] / g0300[d] - 1
            rows_b.append((d, fx_net(g, 0.0003)))
    N5["N5a gold 18:00->03:00 NY (Asia)"] = pd.Series(dict(rows_a))
    N5["N5b gold 03:00->16:55 NY (London+NY)"] = pd.Series(dict(rows_b))
except FileNotFoundError:
    pass

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    P2 = [("2013-01-01", "2019-12-31", "2013-19"), ("2020-01-01", "2026-12-31", "2020-26")]
    print("# N1 FOMC detection check, 2022 known dates found:",
          int(KNOWN_2022.isin(fomc).sum()), "of 8;", "detected 2022:", [d.date().isoformat() for d in fomc if d.year == 2022])
    P19 = [("2019-01-01", "2026-12-31", "2019-26")]
    rows = report("N1 FOMC pre-announcement drift", N1, P19)
    rows += report("   (baseline: other Wednesdays, same hours)", base_wed, P19)
    print(pd.DataFrame(rows).to_string(index=False))

    P3 = [("2007-01-01", "2014-12-31", "2007-14"), ("2015-01-01", "2026-12-31", "2015-26")]
    print("\n# N2 VIX term structure (daily, 1x)")
    rows = daily_report("N2 QQQ while VIX/VIX3M < 0.95", N2, P3)
    rows += daily_report("   buy & hold QQQ CFD", BH, P3)
    rows += daily_report("   QQQ above 200-day avg", T200, P3)
    print(pd.DataFrame(rows).to_string(index=False))

    print("\n# N3 pairs mean reversion")
    rows = []
    for k, v in N3.items():
        rows += report(f"N3 {k}", v, P3)
    print(pd.DataFrame(rows).to_string(index=False))

    P4 = [("2001-01-01", "2014-12-31", "2001-14"), ("2015-01-01", "2026-12-31", "2015-26")]
    print("\n# N4 Halloween (daily, 1x)")
    rows = daily_report("N4 QQQ Nov-Apr only", N4, P4)
    rows += daily_report("   QQQ May-Oct only", N4_summer, P4)
    rows += daily_report("   QQQ all year", BH, P4)
    print(pd.DataFrame(rows).to_string(index=False))

    if N5:
        print("\n# N5 gold by session")
        rows = []
        for k, v in N5.items():
            rows += report(k, v, P2)
        print(pd.DataFrame(rows).to_string(index=False))
