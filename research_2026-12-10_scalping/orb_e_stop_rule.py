"""ORB preset E: when to stop (and restart) trading it. Rules fixed before looking at any result.

Data: ORB E daily net P&L for 1 MNQ (futures_test.daily_pnl), Dukascopy Nasdaq-100 1-minute Jun 2013 - Nov 2026.

Own-account rules (checked at each month end; while stopped, the strategy is paper-tracked and the same
measure decides the restart):
  A  12-month P&L < 0 -> stop;     restart when the paper 12-month P&L > 0
  B   6-month P&L < 0 -> stop;     restart when the paper 6-month P&L > 0
  C  drawdown from the equity peak > 1 x "normal yearly swing" (stdev of daily P&L over the last 250 days x
     sqrt(250)) -> stop; restart when the paper equity has recovered half of the drawdown
  D  A and C both true -> stop;    restart as A
  -  always on (no rule)
Prop rule (Lucid Flex 50K prop mode: 2 MNQ, $1,200 daily profit cap in the evaluation, scripts/lucidflex_sim.py):
  stop after N evaluations in a row without a payout, N in 4, 5, 6, 8.

Tests:
  1. Real history: what each rule would have done in 2013-19 (E lost) and 2020-26 (E made money).
  2. Monte Carlo, 1,000 ten-year paths per world, block bootstrap (21-day blocks) of the 2020-26 daily P&L:
       "edge real"  as 2020-26;  "half edge"  mean halved;  "no edge"  mean removed;
     plus "2013-19 replay" (bootstrap of 2013-19 rescaled to 2020-26 volatility).
     For each rule: share of paths stopped within 2 years (false alarm when the edge is real), median months
     to the first stop, and the 10-year P&L with the rule vs always on.
"""
import os
import sys
import numpy as np
import pandas as pd

ROOT = "/home/user/trading-analysis/"
sys.path.insert(0, ROOT)
sys.path.insert(0, ROOT + ".claude/skills/trading-research/scripts")
import futures_test  # noqa: E402
import lucidflex_sim as lf  # noqa: E402

rng = np.random.default_rng(11)

# ---------------------------------------------------------------- data
parts = []
for f in ("nq_1m_2013.parquet", "nq_1m_2016.parquet"):
    if os.path.exists(ROOT + "data/" + f):
        parts.append(pd.read_parquet(ROOT + "data/" + f))
m = pd.concat(parts).sort_index()
m = m[~m.index.duplicated()]
m.to_parquet(ROOT + "data/nq_1m_2013_2026.parquet")
e, _ = futures_test.daily_pnl(ROOT + "data/nq_1m_2013_2026.parquet")
e.index = pd.DatetimeIndex(e.index).tz_localize(None)
e = e[e.index >= "2013-07-01"]
# full weekday calendar (no-trade days = 0) so rolling windows are in trading days
cal = pd.bdate_range(e.index[0], e.index[-1])
d = e.reindex(cal).fillna(0.0)
print(f"ORB E 1 MNQ, {d.index[0].date()} - {d.index[-1].date()}: total ${d.sum():,.0f}")
print("by year:", d.groupby(d.index.year).sum().round(0).astype(int).to_dict())


# ---------------------------------------------------------------- rules on a daily P&L path
def apply_rule(pnl, dates, rule):
    """Return the live-traded daily P&L (0 while stopped), list of (date, 'stop'/'restart')."""
    pnl = np.asarray(pnl, float)
    n = len(pnl)
    eq = np.cumsum(pnl)
    month_end = np.r_[dates[1:].month != dates[:-1].month, True]
    live = np.ones(n, bool)
    on = True
    events = []
    peak = -1e18; stop_dd = 0.0; stop_eq = 0.0
    sd250 = pd.Series(pnl).rolling(250, min_periods=120).std().values * np.sqrt(250)
    for i in range(n):
        live[i] = on
        peak = max(peak, eq[i])
        if not month_end[i] or rule == "none":
            continue
        r12 = eq[i] - eq[i - 252] if i >= 252 else np.nan
        r6 = eq[i] - eq[i - 126] if i >= 126 else np.nan
        dd = peak - eq[i]
        big_dd = dd > sd250[i] if not np.isnan(sd250[i]) else False
        if on:
            stop = {"A": r12 < 0, "B": r6 < 0, "C": big_dd, "D": (r12 < 0) and big_dd}[rule]
            if stop:
                on = False; events.append((dates[i], "stop")); stop_dd = dd; stop_eq = eq[i]
        else:
            if rule in ("A", "D"):
                go = r12 > 0
            elif rule == "B":
                go = r6 > 0
            else:
                go = eq[i] >= stop_eq + 0.5 * stop_dd
            if go:
                on = True; events.append((dates[i], "restart")); peak = eq[i]
    # a decision at a month end applies from the next day
    traded = np.where(np.r_[True, live[:-1]], pnl, 0.0)
    return traded, events


RULES = ["none", "A", "B", "C", "D"]

# ---------------------------------------------------------------- 1. real history
print("\n1. Real history, 1 MNQ, $ (live P&L with the rule; paper P&L not counted)")
rows = []
for r in RULES:
    tr, ev = apply_rule(d.values, d.index, r)
    s = pd.Series(tr, index=d.index)
    a = s[s.index < "2020-01-01"].sum(); b = s[s.index >= "2020-01-01"].sum()
    eq = s.cumsum(); dd = (eq - eq.cummax()).min()
    off = 1 - (pd.Series(np.r_[True, [x for x in (tr != 0) | (d.values == 0)]][:len(tr)]).mean())
    rows.append(dict(rule=r, **{"2013-19": round(a), "2020-26": round(b), "total": round(s.sum()), "worst DD": round(dd),
                                "stops": sum(1 for x in ev if x[1] == "stop")}))
    if r != "none":
        print(f"  {r}: " + ", ".join(f"{x[1]} {x[0].date()}" for x in ev))
print(pd.DataFrame(rows).to_string(index=False))

# ---------------------------------------------------------------- 2. Monte Carlo
good = d[d.index >= "2020-01-01"].values
bad = d[(d.index >= "2013-07-01") & (d.index < "2020-01-01")].values
bad_scaled = (bad - bad.mean()) * (good.std() / bad.std()) + bad.mean() * (good.std() / bad.std())
N_DAYS, BLOCK, PATHS = 2520, 21, int(os.environ.get("PATHS", 1000))


def boot(src, mean_shift=0.0):
    nb = N_DAYS // BLOCK + 1
    starts = rng.integers(0, len(src) - BLOCK, nb)
    x = np.concatenate([src[s:s + BLOCK] for s in starts])[:N_DAYS]
    return x + mean_shift


worlds = {
    "edge real": (good, 0.0),
    "half edge": (good, -good.mean() / 2),
    "no edge": (good, -good.mean()),
    "2013-19 replay": (bad_scaled, 0.0),
}
dates = pd.bdate_range("2030-01-01", periods=N_DAYS)
print(f"\n2. Monte Carlo: {PATHS} ten-year paths per world (block bootstrap of 2020-26 daily P&L, 1 MNQ)")
print(f"   daily mean: edge real ${good.mean():.1f}, 2013-19 replay ${bad_scaled.mean():.1f} (2020-26 volatility)")
mc = []
for wname, (src, shift) in worlds.items():
    paths = [boot(src, shift) for _ in range(PATHS)]
    base = np.array([p.sum() for p in paths])
    for r in RULES[1:]:
        tot, first, stop2y, nstops, off = [], [], 0, [], []
        for p in paths:
            tr, ev = apply_rule(p, dates, r)
            tot.append(tr.sum())
            st = [x[0] for x in ev if x[1] == "stop"]
            nstops.append(len(st))
            if st:
                mo = (st[0] - dates[0]).days / 30.4
                first.append(mo)
                if mo <= 24:
                    stop2y += 1
            off.append(np.mean(tr == 0) - np.mean(p == 0))
        tot = np.array(tot)
        mc.append(dict(world=wname, rule=r, stopped_within_2y=f"{stop2y / PATHS:.0%}",
                       median_months_to_stop=round(np.median(first), 0) if first else np.nan,
                       never_stopped=f"{1 - len(first) / PATHS:.0%}", avg_stops=round(np.mean(nstops), 1),
                       time_off=f"{np.mean(off):.0%}", pnl_10y_rule=round(tot.mean()), pnl_10y_always=round(base.mean()),
                       rule_minus_always=round((tot - base).mean()),
                       worst_10pct_rule=round(np.percentile(tot, 10)), worst_10pct_always=round(np.percentile(base, 10))))
mc = pd.DataFrame(mc)
pd.set_option("display.width", 250)
print(mc.to_string(index=False))
mc.to_csv("orb_e_stop_rule_mc.csv", index=False)

# ---------------------------------------------------------------- 3. prop rule: evaluations in a row without a payout
print("\n3. Lucid Flex 50K prop mode (2 MNQ, $1,200 daily cap in the evaluation): evaluations in a row without a payout")


def lucid_streaks(pnl1, dates):
    """Run the Lucid sim on a 1-MNQ path scaled to 2 MNQ; return the evaluation count at each payout and the
    longest streak of evaluations bought without a payout, plus net $."""
    p2 = 2 * np.asarray(pnl1)
    rows = [(dt.date(), x, min(x, 0.0), min(x, 1200.0), min(min(x, 1200.0), 0.0)) for dt, x in zip(dates, p2)]
    res = lf.simulate(rows, lf.Rules(), log=True)
    streak = best = 0
    first_trigger = {}
    for line in res.events:
        if "buy evaluation" in line:
            streak += 1
            best = max(best, streak)
            for N in (4, 5, 6, 8):
                if streak >= N and N not in first_trigger:
                    first_trigger[N] = line[:10]
        elif "payout" in line and "payout" == line.split()[1].rstrip(":")[:6]:
            streak = 0
    return best, first_trigger, res.net


best, trig, net = lucid_streaks(d.values, d.index)
print(f"  Real history 2013-26: longest streak {best}; net ${net:,.0f}; first time a streak reached N: {trig}")
for lo, hi, lab in (("2013-07-01", "2020-01-01", "2013-19"), ("2020-01-01", "2027-01-01", "2020-26")):
    x = d[(d.index >= lo) & (d.index < hi)]
    b, t, n = lucid_streaks(x.values, x.index)
    print(f"  {lab}: longest streak {b}; net ${n:,.0f}; first trigger: {t}")
pr = []
for wname, (src, shift) in worlds.items():
    bests, nets, gated = [], [], {r: [] for r in ("C", "D")}
    for _ in range(PATHS // 3):
        p = boot(src, shift)
        b, t, n = lucid_streaks(p, dates)
        bests.append(b); nets.append(n)
        for r in gated:
            tr, _ = apply_rule(p, dates, r)
            gated[r].append(lucid_streaks(tr, dates)[2])
    pr.append(dict(world=wname, longest_streak_median=np.median(bests),
                   longest_streak_10pct_luckiest=np.percentile(bests, 10),
                   net_10y_always=round(np.median(nets)),
                   net_10y_gated_C=round(np.median(gated["C"])), net_10y_gated_D=round(np.median(gated["D"])),
                   worst10_always=round(np.percentile(nets, 10)), worst10_gated_C=round(np.percentile(gated["C"], 10))))
print("  'gated' = only trade the prop account while own-account rule C or D says 'on' (paper ledger at 1 MNQ)")
print(pd.DataFrame(pr).to_string(index=False))
for r in ("C", "D"):
    tr, _ = apply_rule(d.values, d.index, r)
    for lo, hi, lab in (("2013-07-01", "2020-01-01", "2013-19"), ("2020-01-01", "2027-01-01", "2020-26")):
        msk = (d.index >= lo) & (d.index < hi)
        print(f"  real {lab}, gated by {r}: net ${lucid_streaks(tr[msk], d.index[msk])[2]:,.0f}")
