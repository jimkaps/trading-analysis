"""Day-trading strategies for the US Tech 100 CFD on days with no IBS position (6 Dec 2026).

A day strategy may trade on day t only if IBS on QQQ did not hold overnight into day t, and it must
be flat by 15:50 New York, when IBS decides. Rules fixed before running, no tuning:

  D1 intraday momentum (Gao, Han, Li & Zhou 2018): sign of (10:00 price / previous 16:00 close - 1);
     enter that way at 15:30, exit 15:50.
  D2 noise-band momentum (Zarattini, Aziz & Barbon 2024): sigma(m) = mean of |close(m)/open - 1| at the
     same minute over the previous 14 days. Upper = max(open, prev close) * (1 + sigma), lower =
     min(open, prev close) * (1 - sigma). Checked at :00 and :30 from 10:00 to 15:30: above upper ->
     long, below lower -> short (reverses if the other band breaks). Long exits when price < max(upper,
     VWAP), short when > min(lower, VWAP), at the same check times. Flat 15:50.
  D3 gap fade: gap = 09:30 open / previous close - 1, 0.3% <= |gap| <= 1.5%. Fade at the 09:31 open.
     Target = previous close, stop = same distance on the other side, else exit 15:50.
     Stop and target in the same minute -> stop.
  D4 afternoon washout: at 14:00, if price < open by > 0.75% and within the bottom 10% of the day's
     range so far, buy; exit 15:50.

Costs: 0.02% a round trip (2-point spread + manual slippage), +0.01% on stop exits, 0.5% FX on P&L,
no overnight financing. Stress: 0.04% a round trip.
Luck checks (1,000 draws, same days): D1-D3 random direction; D4 random entry minute 10:00-15:30.

Usage: python day_strategies.py DATA_DIR    (DATA_DIR has ndx_1m.parquet from fetch_data.py and the
Yahoo csvs used by cfd_capital_sim.py)
"""
import sys
import numpy as np
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
COST = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0002
sys.argv = [sys.argv[0], D]
import cfd_capital_sim as s

ACC = 10_000.0
rng = np.random.default_rng(11)

m = pd.read_parquet(f"{D}/ndx_1m.parquet")
m.index = m.index.tz_convert("America/New_York")
m = m[(m.index.dayofweek < 5)]
mins = m.index.hour * 60 + m.index.minute
m = m[(mins >= 570) & (mins < 960)]  # 09:30-15:59 bars
m["day"] = m.index.normalize().tz_localize(None)
m["mod"] = (m.index.hour * 60 + m.index.minute - 570)  # minute of day, 0 = 09:30
days = m.groupby("day").size()
days = days[days >= 380].index  # full sessions only
m = m[m.day.isin(days)]

O = m.pivot_table(index="day", columns="mod", values="open")
H = m.pivot_table(index="day", columns="mod", values="high")
L = m.pivot_table(index="day", columns="mod", values="low")
C = m.pivot_table(index="day", columns="mod", values="close")
V = m.pivot_table(index="day", columns="mod", values="volume").fillna(0)
C = C.ffill(axis=1); O = O.fillna(C.shift(axis=1)); H = H.fillna(C); L = L.fillna(C)
prev_close = C[389].shift(1)  # 15:59 bar close = 16:00 close
day_open = O[0]

T1000, T1400, T1530, T1550 = 30, 270, 360, 380  # minute index of bar starting at that time


def px_at(t):  # price at time t = open of the bar starting at t
    return O[t]


# IBS-free days: IBS did not hold overnight from the previous session into this day
ibs = s.IBS["QQQ"].copy()
ibs_prev = ibs.shift(1).reindex(C.index).fillna(1)
free = ibs_prev == 0


def net(gross, stop_exit=None):
    cost = COST + (0.0001 * stop_exit if stop_exit is not None else 0)
    return gross - cost - 0.005 * np.abs(gross)


# ---- D1 ----------------------------------------------------------------------------------
r1 = px_at(T1000) / prev_close - 1
d1_dir = np.sign(r1)
d1_gross = d1_dir * (px_at(T1550) / px_at(T1530) - 1)
D1 = pd.DataFrame({"dir": d1_dir, "gross": d1_gross}).dropna()
D1 = D1[D1.dir != 0]
D1["net"] = net(D1.gross)

# ---- D2 ----------------------------------------------------------------------------------
move = (C.div(day_open, axis=0) - 1).abs()
sigma = move.rolling(14).mean().shift(1)
cumv = V.cumsum(axis=1)
vwap = (C * V).cumsum(axis=1) / cumv.where(cumv > 0)
vwap = vwap.fillna(C.expanding(axis=1).mean())
checks = list(range(T1000, T1530 + 1, 30))
rows = []
for d in C.index:
    if pd.isna(sigma.loc[d, T1000]) or pd.isna(prev_close.loc[d]):
        continue
    o, pc = day_open[d], prev_close[d]
    pos, entry, gross = 0, None, 0.0
    ntr = 0
    for t in checks:
        p = C.loc[d, t - 1]  # last close before the check time
        up = max(o, pc) * (1 + sigma.loc[d, t - 1]); lo = min(o, pc) * (1 - sigma.loc[d, t - 1])
        vw = vwap.loc[d, t - 1]
        if pos == 1 and p < max(up, vw):
            gross += p / entry - 1; pos = 0; ntr += 1
        elif pos == -1 and p > min(lo, vw):
            gross += -(p / entry - 1); pos = 0; ntr += 1
        if pos == 0:
            if p > up:
                pos, entry = 1, p
            elif p < lo:
                pos, entry = -1, p
    if pos != 0:
        p = O.loc[d, T1550]
        gross += pos * (p / entry - 1); ntr += 1
    if ntr:
        rows.append((d, ntr, gross))
D2 = pd.DataFrame(rows, columns=["day", "ntr", "gross"]).set_index("day")
D2["net"] = D2.gross - D2.ntr * COST - 0.005 * D2.gross.abs()

# ---- D3 ----------------------------------------------------------------------------------
gap = day_open / prev_close - 1
rows = []
for d in gap.index[(gap.abs() >= 0.003) & (gap.abs() <= 0.015)]:
    side = -np.sign(gap[d])
    e = O.loc[d, 1]
    tgt = prev_close[d]
    dist = abs(e - tgt)
    stp = e + dist if side < 0 else e - dist
    res, stopped = None, 0
    for t in range(1, T1550):
        hi, lo_ = H.loc[d, t], L.loc[d, t]
        hit_stop = hi >= stp if side < 0 else lo_ <= stp
        hit_tgt = lo_ <= tgt if side < 0 else hi >= tgt
        if hit_stop:
            res, stopped = stp, 1; break
        if hit_tgt:
            res = tgt; break
    if res is None:
        res = O.loc[d, T1550]
    rows.append((d, side, side * (res / e - 1), stopped))
D3 = pd.DataFrame(rows, columns=["day", "dir", "gross", "stopped"]).set_index("day")
D3["net"] = net(D3.gross, D3.stopped)

# ---- D4 ----------------------------------------------------------------------------------
hi_sofar = H.loc[:, :T1400 - 1].max(axis=1); lo_sofar = L.loc[:, :T1400 - 1].min(axis=1)
p14 = O[T1400]
cond = (p14 / day_open - 1 < -0.0075) & ((p14 - lo_sofar) / (hi_sofar - lo_sofar) < 0.10)
D4 = pd.DataFrame({"gross": (O[T1550] / p14 - 1)[cond]})
D4["net"] = net(D4.gross)


def summ(tr, lo, hi):
    x = tr.loc[lo:hi, "net"]
    if len(x) < 5:
        return {}
    yrs = (min(pd.Timestamp(hi), C.index[-1]) - max(pd.Timestamp(lo), C.index[0])).days / 365.25
    eq = (x * ACC).cumsum(); dd = (eq - eq.cummax()).min()
    yearly = (x * ACC).groupby(x.index.year).sum()
    return dict(trades=len(x), per_yr=len(x) / yrs, win=(x > 0).mean(), net_pct=x.mean() * 100,
                t=x.mean() / x.std() * np.sqrt(len(x)), gbp_yr=x.sum() * ACC / yrs, worst_dd=dd,
                years_up=f"{(yearly > 0).sum()}/{len(yearly)}")


def luck_dir(tr, lo, hi, n=1000):
    x = tr.loc[lo:hi]
    g = x.gross.abs().values * np.sign(x.gross.values)
    actual = x.net.sum()
    sims = []
    for _ in range(n):
        sgn = rng.choice([-1, 1], len(g))
        gg = g * sgn
        sims.append((gg - COST - 0.005 * np.abs(gg)).sum())
    return (np.array(sims) >= actual).mean()


def luck_d4(tr, lo, hi, n=1000):
    x = tr.loc[lo:hi]
    dd = x.index
    actual = x.net.sum()
    sims = []
    exitp = O.loc[dd, T1550].values
    for _ in range(n):
        t = rng.integers(T1000, T1530, len(dd))
        e = O.loc[dd].values[np.arange(len(dd)), t]
        gg = exitp / e - 1
        sims.append((gg - COST - 0.005 * np.abs(gg)).sum())
    return (np.array(sims) >= actual).mean()


PER = [("2013-01-01", "2019-12-31", "2013-19"), ("2020-01-01", "2026-12-31", "2020-26")]
STRATS = {"D1 intraday momentum 15:30-15:50": (D1, luck_dir),
          "D2 noise-band momentum": (D2, None),
          "D3 gap fade": (D3, luck_dir),
          "D4 afternoon washout": (D4, luck_d4)}

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(f"# Nasdaq-100 1-min {C.index[0].date()} - {C.index[-1].date()}, {len(C)} sessions; "
          f"cost {COST*100:.2f}% round trip; per GBP 10k, 1x position\n")
    for scope in ["IBS-free days only", "all days"]:
        rows = []
        for name, (tr, lk) in STRATS.items():
            t2 = tr[free.reindex(tr.index).fillna(False).astype(bool)] if scope != "all days" else tr
            for lo, hi, lab in PER:
                st = summ(t2, lo, hi)
                if not st:
                    continue
                st["p_luck"] = lk(t2, lo, hi) if lk else np.nan
                rows.append(dict(strategy=name, period=lab, **st))
        print(f"## {scope}")
        print(pd.DataFrame(rows).round({"per_yr": 1, "win": 2, "net_pct": 3, "t": 1, "gbp_yr": 0,
                                        "worst_dd": 0, "p_luck": 3}).to_string(index=False))
        print()
    print("IBS-free sessions:", int(free.sum()), "of", len(free))
    print("\n# By year, GBP per 10k, IBS-free days")
    yy = {}
    for name, (tr, _) in STRATS.items():
        t2 = tr[free.reindex(tr.index).fillna(False).astype(bool)]
        yy[name[:2]] = (t2.net * ACC).groupby(t2.index.year).sum()
    print(pd.DataFrame(yy).round(0).to_string())
