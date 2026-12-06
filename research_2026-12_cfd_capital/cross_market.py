"""Cross-market signals: if X moves, does NQ / BTC follow? (6 Dec 2026)

Rules fixed before running, no tuning. A big move = more than 1 (daily) or 2 (15-min) standard
deviations of its own last 60 days / 20 days. Every test is long/short in the move's direction.
Luck check: the same trades with random direction (1,000 draws) -> p_luck.

A. Daily lead-lag -> QQQ next day 09:30-16:00 (no overnight financing; 0.02% round trip + 0.5% FX).
   Predictors, day t close-to-close: SMH, IWM, TLT, GLD, USO, UUP, HYG, EEM, EWY, FXI, BTC-USD (its daily bar
   ends 00:00 UTC, after the US close), VIX change (sign flipped: VIX up -> short), Nikkei on day t+1
   (closes before the US opens). Each raw, and relative to QQQ's own day-t return ("laggard catches up").
B. Intraday 15-min lead-lag, 09:45-15:45 New York: NQ 15-min move > 2 sd -> BTC next 15 min, and the reverse.
   BTC cost: Phemex taker 0.06% a side (0.12% round trip), maker 0.02% round trip also shown.
C. Overnight/weekend: C1 NQ 09:30-16:00 move > 1% -> BTC 16:00 -> next 09:30 (Fri -> Mon).
   C2 BTC Fri 16:00 -> Mon 09:25 move > 3% -> NQ Mon 09:30-16:00. C3 BTC 16:00 -> 09:25 move > 2%
   (Tue-Fri) -> NQ 09:30-16:00.

Usage: python cross_market.py DATA_DIR   (needs ndx_1m.parquet, btc_1m.parquet and the Yahoo csvs)
"""
import sys
import numpy as np
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
ACC = 10_000.0
rng = np.random.default_rng(3)


def yd(t, col="Adj Close"):
    f = t.replace("^", "")
    return pd.read_csv(f"{D}/{f}.csv", index_col=0, parse_dates=True)[col]


def summary(name, g, cost, lo, hi, fxfee=True):
    """g: gross per-trade returns (already signed). Returns stats dict incl. random-direction luck p."""
    x = g.loc[lo:hi].dropna()
    if len(x) < 10:
        return None
    net = x - cost - (0.005 * x.abs() if fxfee else 0)
    yrs = max((x.index[-1] - x.index[0]).days / 365.25, 0.5)
    sims = np.array([((x.values * rng.choice([-1, 1], len(x))) - cost - (0.005 * x.abs().values if fxfee else 0)).sum()
                     for _ in range(1000)])
    yearly = (net * ACC).groupby(net.index.year).sum()
    return dict(test=name, period=f"{lo[:4]}-{hi[:4]}", trades=len(x), per_yr=round(len(x) / yrs, 1),
                gross_pct=round(x.mean() * 100, 3), net_pct=round(net.mean() * 100, 3),
                t=round(net.mean() / net.std() * np.sqrt(len(net)), 1), gbp_yr=round(net.sum() * ACC / yrs),
                years_up=f"{(yearly > 0).sum()}/{len(yearly)}", p_luck=round((sims >= net.sum()).mean(), 3))


# ================= A. daily =================================================================
q = pd.read_csv(f"{D}/QQQ.csv", index_col=0, parse_dates=True)
q_oc = (q["Close"] / q["Open"] - 1)  # day's open->close
q_cc = q["Adj Close"].pct_change()
nxt_oc = q_oc.shift(-1)  # trade the next US day
PRED = {}
for t in ["SMH", "IWM", "TLT", "GLD", "USO", "UUP", "HYG", "EEM", "EWY", "FXI"]:
    PRED[t] = yd(t).pct_change().reindex(q.index)
btc = yd("BTC-USD")
btc_r = btc.pct_change()
PRED["BTC"] = btc_r.reindex(q.index)  # UTC day t ends 19:00/20:00 NY on day t
PRED["VIX (flipped)"] = -yd("VIX", "Close").pct_change().reindex(q.index)
n225 = yd("N225", "Close").pct_change()
# Nikkei day t+1 closes ~06:00 UTC, before the US opens on t+1 -> align to US day t
n_next = n225.copy(); n_next.index = n_next.index  # dated t+1
PRED["Nikkei next morning"] = n_next.reindex(q.index).shift(-1)


def daily_signal(r):
    z = r / r.rolling(60, min_periods=40).std().shift(1)
    return np.sign(z).where(z.abs() > 1, 0.0)


def run_A():
    rows = []
    for name, r in PRED.items():
        for kind, series in [("raw", r), ("vs QQQ", r - q_cc)]:
            sig = daily_signal(series)
            g = (sig * nxt_oc)[sig != 0].dropna()
            for lo, hi in [("2008-01-01", "2016-12-31"), ("2017-01-01", "2026-12-31")]:
                s = summary(f"A {name} {kind} -> QQQ next day", g, 0.0002, lo, hi)
                if s:
                    rows.append(s)
    return pd.DataFrame(rows)


# ================= B/C. minute NQ and BTC ======================================================
def load_min(f):
    m = pd.read_parquet(f"{D}/{f}")
    m.index = m.index.tz_convert("America/New_York")
    return m["close"]


def run_BC():
    nq = load_min("ndx_1m.parquet"); bt = load_min("btc_1m.parquet")
    nq = nq[nq.index >= "2017-06-01"]; bt = bt[bt.index >= "2017-06-01"]
    # 15-min bars on a common grid
    nq15 = nq.resample("15min", label="right", closed="right").last()
    bt15 = bt.resample("15min", label="right", closed="right").last()
    dfm = pd.DataFrame({"nq": nq15, "bt": bt15}).dropna()
    hm = dfm.index.hour * 100 + dfm.index.minute
    rth = (hm >= 945) & (hm <= 1545) & (dfm.index.dayofweek < 5)
    rn = dfm.nq.pct_change(); rb = dfm.bt.pct_change()
    # only consecutive 15-min bars
    ok = dfm.index.to_series().diff() == pd.Timedelta("15min")
    rn, rb = rn.where(ok), rb.where(ok)
    nxt_ok = ok.shift(-1, fill_value=False)
    rows = []
    PERS = [("2018-01-01", "2021-12-31"), ("2022-01-01", "2026-12-31")]
    for lead, lag, lagname, costs in [(rn, rb, "BTC", [("taker", 0.0012), ("maker", 0.0002)]),
                                      (rb, rn, "NQ", [("cfd", 0.0002)])]:
        sd = lead[rth].rolling(26 * 20, min_periods=200).std().reindex(lead.index).ffill().shift(1)
        sig = np.sign(lead).where((lead.abs() > 2 * sd) & rth & nxt_ok, 0.0)
        g = (sig * lag.shift(-1))[sig != 0].dropna()
        g.index = pd.DatetimeIndex(g.index.tz_localize(None))
        leadname = "NQ" if lagname == "BTC" else "BTC"
        for cname, c in costs:
            for lo, hi in PERS:
                s = summary(f"B {leadname} 15-min jump -> {lagname} next 15 min ({cname})", g, c, lo, hi,
                            fxfee=(lagname == "NQ"))
                if s:
                    rows.append(s)

    # daily anchors
    def at(series, hhmm):
        s = series[(series.index.hour * 100 + series.index.minute) == hhmm]
        s.index = s.index.tz_localize(None).normalize()
        return s[~s.index.duplicated()]

    nq0930, nq1600 = at(nq, 930), at(nq, 1559)
    bt1600, bt0925 = at(bt, 1559), at(bt, 925)
    days = nq0930.index.intersection(nq1600.index)
    days = days[days.dayofweek < 5]  # the index feed has stale Sunday quotes
    # C1
    rows_c1 = []
    for i, d in enumerate(days[:-1]):
        rnq = nq1600[d] / nq0930[d] - 1
        if abs(rnq) > 0.01 and d in bt1600.index and days[i + 1] in bt0925.index:
            rows_c1.append((d, np.sign(rnq) * (bt0925[days[i + 1]] / bt1600[d] - 1)))
    c1 = pd.Series(dict(rows_c1))
    # C2 / C3
    rows_c2, rows_c3 = [], []
    for i in range(1, len(days)):
        d, p = days[i], days[i - 1]
        if p not in bt1600.index or d not in bt0925.index:
            continue
        rb_ = bt0925[d] / bt1600[p] - 1
        rnq = nq1600[d] / nq0930[d] - 1
        if d.dayofweek == 0 and (d - p).days == 3 and abs(rb_) > 0.03:
            rows_c2.append((d, np.sign(rb_) * rnq))
        if d.dayofweek in (1, 2, 3, 4) and (d - p).days == 1 and abs(rb_) > 0.02:
            rows_c3.append((d, np.sign(rb_) * rnq))
    c2, c3 = pd.Series(dict(rows_c2)), pd.Series(dict(rows_c3))
    for name, g, c, fx in [("C1 NQ day > 1% -> BTC overnight (taker)", c1, 0.0012, False),
                           ("C2 BTC weekend > 3% -> NQ Monday", c2, 0.0002, True),
                           ("C3 BTC overnight > 2% -> NQ day", c3, 0.0002, True)]:
        for lo, hi in PERS:
            s = summary(name, g, c, lo, hi, fxfee=fx)
            if s:
                rows.append(s)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_rows", 200)
    print("# A. Daily lead-lag -> QQQ next day open-to-close (per GBP 10k, 1x)\n")
    a = run_A()
    print(a.to_string(index=False))
    both = a.pivot_table(index="test", columns="period", values="t")
    print("\nTests with t > 2 in BOTH periods:", list(both[(both > 2).all(axis=1)].index) or "none")
    try:
        print("\n# B/C. Minute data NQ <-> BTC\n")
        print(run_BC().to_string(index=False))
    except FileNotFoundError as e:
        print("minute data missing:", e)
