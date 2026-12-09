"""Robustness of the 'prior day narrower than average' filter for the volatility breakout, and what it does to
funded accounts. Neighbouring settings (lookback 10-40 days, threshold 0.8-1.2 x average, classic NR4/NR7), then the
filtered strategy at Lucid Flex 50K (target 1 ADR) and MFFU Builder 50K (no target), 3 MNQ, blown accounts re-bought,
vs unfiltered, and vs the same trades on own money. Down time = longest stretch without a new high."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
s0 = open("vb_downtime.py").read(); exec(s0[:s0.index("orb = pd.read_csv")])
s1 = s0[s0.index("def downtime"):s0.index("lines = []")]; exec(s1)
BD = pd.bdate_range("2018-01-01", "2026-11-13")
def daily(pnl): return pd.Series(pnl, index=dates).groupby(level=0).sum().reindex(BD).fillna(0)
lines = []
def say(t=""): lines.append(t); print(t)
say("== Neighbouring settings: trade only if prior day's range < thr x its N-day average (1 MNQ own money) ==")
say(f"{'':22s} {'keep':>5s} | {'train $/yr':>10s} {'flat days':>9s} {'ratio':>6s} | {'unseen $/yr':>11s} {'flat days':>9s} {'ratio':>6s}")
def line(nm, mk):
    a = row(daily(np.where(mk, base, 0)), TRAIN); b = row(daily(np.where(mk, base, 0)), TEST)
    say(f"{nm:22s} {mk.mean()*100:4.0f}% | {a['per_yr']:10,.0f} {a['longest_days']:9.0f} {a['ratio']:6.2f} | {b['per_yr']:11,.0f} {b['longest_days']:9.0f} {b['ratio']:6.2f}")
line("No filter", np.ones(len(base), bool))
for N in (10, 20, 30, 40):
    av = prior(rng, lambda s: s.rolling(N).mean())
    for thr in (0.8, 0.9, 1.0, 1.1, 1.2): line(f"N={N:2d} thr={thr:.1f}", f(prng < thr * av))
for n in (4, 7):
    mn = prior(rng, lambda s: s.rolling(n).min()); line(f"NR{n} (narrowest of {n})", f(prng <= mn))
mk = f(prng < avg20)

say("\n== Funded accounts at 3 MNQ, 2018-26 one run, blown accounts re-bought ==")
def eng(pnl, low, high, plan):
    m = dates >= "2018-01-01"; dd = dates[m]
    fin = ((pnl[m] + 3.24) / 2).astype(float); adv = np.zeros((m.sum(), 1), np.float32); fav = adv.copy()
    adv[:, 0] = (low[m] + 3.24) / 2; fav[:, 0] = high[m] / 2
    cal = ((dd - dd[0]).days).to_numpy().astype(np.int64); p = pf.PLANS[plan]; P = np.array([float(p[x]) for x in pf.FIELDS])
    r = pf.simulate(fin, adv, fav, np.ones(m.sum(), np.int64), cal, 0, 1, 1, P)
    return pd.Series(r[0], index=dd).groupby(level=0).last().reindex(BD).ffill().fillna(0)
curves = {}
for plan, tg in (("Lucid Flex 50K", 1.0), ("MFFU Builder 50K", np.nan)):
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, sd, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    pnl, low, high = usd(g, lo, hi, np.ones(len(d_)), "nq", 3)
    for lab, keep in (("all days", np.ones(len(d_), bool)), ("narrow-day filter", mk)):
        # skipped days are not traded at all: drop them from the trade list
        pnl_k, low_k, high_k = pnl[keep], low[keep], high[keep]
        dsave = dates; globals()["dates"] = dsave[keep]
        curves[f"{plan}, {lab}"] = eng(pnl_k, low_k, high_k, plan); globals()["dates"] = dsave
        if plan == "Lucid Flex 50K":
            curves[f"Own money 3 MNQ, {lab}"] = pd.Series(np.where(keep, pnl, 0), index=dates).groupby(level=0).sum().reindex(BD).fillna(0).cumsum()
C = pd.DataFrame(curves)
Y = C.groupby(C.index.year).last(); Y = Y.diff().fillna(Y).round(0).astype(int)
say(Y.T.to_string())
say("")
for c in C.columns:
    x = C[c].diff().fillna(C[c].iloc[0]); lg, pu, dd = downtime(x)
    t1 = C[c][C.index < "2023-01-01"].iloc[-1]
    say(f"{c:40s} total ${C[c].iloc[-1]:8,.0f}  (2018-22 ${t1:7,.0f}, 2023-26 ${C[c].iloc[-1]-t1:7,.0f})  worst fall ${dd:7,.0f}  longest without a new high {lg:4.0f} days")
C.to_csv("results/vb_narrow_curves.csv")
open("results/vb_downtime_check.txt", "w").write("\n".join(lines) + "\n")

say("\n== Next to ORB E and IBS (1 MNQ each; IBS GBP 2,000 a trade) ==")
orb = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"]); orb = orb.groupby(pd.DatetimeIndex(orb.time).normalize()).usd.sum().reindex(BD).fillna(0)
ibs = pd.read_csv("results/nq_ibs_app_trades.csv", parse_dates=["exit_time"]); ibs = (ibs.groupby(pd.DatetimeIndex(ibs.exit_time).normalize()).pnl.sum() * 25).reindex(BD).fillna(0)
for nm, x in (("ORB E + IBS", orb + ibs), ("VB all days + ORB E + IBS", daily(base) + orb + ibs), ("VB narrow-day + ORB E + IBS", daily(np.where(mk, base, 0)) + orb + ibs)):
    for lab, per in (("2018-22", TRAIN), ("2023-26", TEST), ("2018-26", ("2018-01-01", "2027-01-01"))):
        r = row(x, per); say(f"{nm:30s} {lab}: ${r['per_yr']:6,.0f}/yr  worst fall ${r['worst_dd']:7,.0f}  longest flat {r['longest_days']:4.0f} days  months up {r['months_pos']:3.0f}%")
open("results/vb_downtime_check.txt", "w").write("\n".join(lines) + "\n")
