"""Quick tests, no internet needed: python3 monthly_check/test_check.py"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as k
ok = 0
def t(name, cond):
    global ok
    if not cond: raise SystemExit("FAILED: " + name)
    ok += 1; print("ok  ", name)

def studies(pnl, dates, rule, year):                    # the rule as written in stop_rules_ibs_btc.py (10 Dec), last state
    eq = np.cumsum(pnl); me = np.r_[dates[1:].month != dates[:-1].month, True]; on, ev, peak = True, [], -1e18; sw = pd.Series(pnl).rolling(year, min_periods=year // 2).std().values * np.sqrt(year)
    for i in range(len(pnl)):
        peak = max(peak, eq[i])
        if not me[i]: continue
        r12 = eq[i] - eq[i - year] if i >= year else np.nan; dd = peak - eq[i]; big = dd > sw[i]
        if on:
            if big if rule == "C" else (r12 < 0 and big): on = False; ev.append(dates[i]); sd, se = dd, eq[i]
        elif (eq[i] >= se + .5 * sd) if rule == "C" else r12 > 0: on = True; ev.append(dates[i]); peak = eq[i]
    return on, ev[-1] if ev else None
rng = np.random.default_rng(1); same = stops = 0
for n in range(120):
    rule, year, d = ("C", 250, pd.bdate_range("2015-01-01", periods=1500)) if n % 2 else ("D", 365, pd.date_range("2015-01-01", periods=1500)); s = pd.Series(rng.normal(rng.normal(0, .06), 1, len(d)), d)
    end = d[rng.integers(500, 1499)]; end = end + pd.offsets.MonthEnd(0); a = k.stop_rule(s, year, rule == "D", end); x = s[s.index <= end]; b = studies(x.values, x.index, rule, year); same += (a["on"], a["since"]) == b; stops += not b[0]
t(f"stop rules match the 10 Dec studies on 120 random histories ({stops} ended stopped)", same == 120 and stops > 10)

T = pd.Timestamp; e = pd.DataFrame([dict(opened=T("2026-11-03 08:00"), closed=T("2026-11-05 08:00"), side=1, entry=100., exit=103., why="stop"), dict(opened=T("2026-11-10 08:00"), closed=T("2026-11-12 08:00"), side=-1, entry=100., exit=98., why="stop"), dict(opened=T("2026-11-20 08:00"), closed=T("2026-11-22 08:00"), side=1, entry=100., exit=99., why="stop"), dict(opened=T("2026-11-28 08:00"), closed=T("2026-12-01"), side=1, entry=100., exit=101., why="open")])
def me(*r): return pd.DataFrame(r, columns=["opened", "closed", "side", "entry", "exit", "profit", "currency"]).assign(opened=lambda x: pd.to_datetime(x.opened, format="ISO8601"), closed=lambda x: pd.to_datetime(x.closed, format="ISO8601"))
out = "\n".join(k.compare("BTC", e, me(("2026-11-03 08:03", "2026-11-05 08:20", 1, 100, 103, 3, "USD"), ("2026-11-10 08:01", "2026-11-10 12:00", -1, 100, 100.5, -1, "USD"), ("2026-11-15 08:00", "2026-11-16", 1, 100, 101, 1, "USD"), ("2026-11-28 08:00", None, 1, 100, None, 0, "USD")), T("2026-11-01"), T("2026-12-01")))
t("a good trade matches", "- Matches: 03 Nov" in out); t("an early exit is flagged", "**Different**: 10 Nov" in out); t("a missed trade is flagged", "**Missed:** 20 Nov" in out); t("an extra trade is flagged", "**Not in the rules:** 15 Nov" in out); t("a trade still open on both sides matches", "Matches, still open: 28 Nov" in out); t("wrong direction does not match", "Not in the rules" in "\n".join(k.compare("BTC", e, me(("2026-11-03 08:00", "2026-11-05", -1, 100, 99, 1, "USD")), T("2026-11-01"), T("2026-12-01"))))
f = "/tmp/_trades.csv"; open(f, "w").write("strategy,opened,closed,side,entry,exit,profit,currency\nbtc,2026-07-10 16:00,2026-07-11 16:00,Buy,1,2,1,USD\n"); x = k.my_trades(f); t("summer times are read as UK time", x.opened[0] == T("2026-07-10 15:00") and x.side[0] == 1); os.remove(f)
print(f"\nAll {ok} tests passed.")
