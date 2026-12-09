"""BTC strategies on crypto prop-firm accounts: challenge -> funded -> breach -> buy again, Sep 2020 - Oct 2026.

Firm rules could not be read from the firms' own sites (blocked from this session); they come from 2026
third-party reviews found by web search, which conflict. Treat every number as UNVERIFIED and a parameter:
  breakout_1s : Breakout Classic 1-step, $10k: target 10%, daily loss 3% of the day's starting BALANCE
                (00:30 UTC; open trades excluded from the reference but counted for the breach), max loss 6%
                static from the initial balance, fee $85, 80% split, payouts on demand.
  hyro_1s     : HyroTrader 1-step, $10k: target 10%, daily 4% of 00:00 UTC equity, max loss 6% static,
                fee $159, 80% split.
  hyro_2s     : HyroTrader 2-step, $10k: 10% then 5%, daily 5% of 00:00 UTC equity, max 10% static, fee $159.
  trail_1s    : a 1-step with a 6% TRAILING max loss (from the highest equity), 4% daily (Crypto Fund Trader
                1-phase style), fee $120, 80% split.
Assumed for all: at least 5 days with a position open to pass a phase (lenient proxy for "trading days");
the daily-loss reference is the equity at the day boundary for every firm (Breakout uses balance without
open P&L: more lenient when open trades are in profit, stricter when they are losing); no time limit; the same limits in the
funded account; payouts at each month end of 100% of the profit above the starting balance (trader keeps
80%) when it is at least $100, after which the balance is back at $10,000 (static floors don't move).
Breaches are checked on every 4h bar against the worst equity inside the bar (open P&L included).
Strategy P&L: rebuilt trade by trade (crypto_prop_paths.py trade lists) so every new challenge, phase and funded
account starts flat and only counts trades opened after it starts; 1 unit = r% of the $10k initial balance.
Usage: python crypto_prop_sim.py
"""
import numpy as np
import pandas as pd

import crypto_prop_paths as cp

P = pd.read_csv("crypto_prop_paths.csv", index_col=0, parse_dates=True)  # only for the own-account comparison
BARS = cp.bars[cp.bars.index >= "2020-09-01"]
START = 10_000.0
RULES = {
    "breakout_1s": dict(targets=[0.10], daily=0.03, maxl=0.06, trail=False, ref="balance", day_off="30min", fee=85),
    "hyro_1s": dict(targets=[0.10], daily=0.04, maxl=0.06, trail=False, ref="equity", day_off="0min", fee=159),
    "hyro_2s": dict(targets=[0.10, 0.05], daily=0.05, maxl=0.10, trail=False, ref="equity", day_off="0min", fee=159),
    "trail_1s": dict(targets=[0.10], daily=0.04, maxl=0.06, trail=True, ref="equity", day_off="0min", fee=120),
}


def trade_table(strat):
    """Per-trade per-bar contributions in risk units: list of (i0, i1, close_units[], worst_units[], realised)."""
    tr = cp.sfp_vol_trades() if strat == "sfpvol" else cp.bbb_trades()
    idx = BARS.index
    pos = {t: i for i, t in enumerate(idx)}
    h, l, c = (BARS[x].values for x in ("high", "low", "close"))
    out = []
    for r in tr.itertuples():
        if r.entry_t not in pos or r.exit_t not in pos:
            continue
        i0, i1 = pos[r.entry_t], pos[r.exit_t]
        fee_in = cp.FEE * r.entry / r.dist
        js = np.arange(i0, i1)
        cu = r.w * (r.side * (c[js] - r.entry) / r.dist - fee_in)
        adv = np.where(r.side > 0, l[js], h[js])
        wu = r.w * (r.side * (adv - r.entry) / r.dist - fee_in)
        res = r.w * (r.side * (r.exit - r.entry) / r.dist - fee_in - cp.FEE * r.exit / r.dist)
        out.append((i0, i1, cu, wu, res))
    out.sort(key=lambda x: x[0])
    return out


TT = {}


def phase_path(strat, s, e):
    """Equity (close, worst) for bars s..e-1 from trades OPENED at bar >= s, all starting flat at 0."""
    n = e - s
    cl, wo, real = np.zeros(n), np.zeros(n), np.zeros(n)
    for i0, i1, cu, wu, res in TT[strat]:
        if i0 < s:
            continue
        if i0 >= e:
            break
        a, b = i0 - s, min(i1, e) - s
        cl[a:b] += cu[: b - a]; wo[a:b] += wu[: b - a]
        if i1 < e:
            real[i1 - s] += res
    cr = np.cumsum(real)
    prev = np.r_[0.0, cr[:-1]]
    close = cr + cl
    worst = np.minimum(prev + wo, close)
    active = (cl != 0) | (real != 0)
    return close, worst, active


def simulate(strat, risk, rule, start=None, end=None):
    idx = BARS.index
    day = (idx - pd.Timedelta(rule["day_off"])).normalize()
    t0 = 0 if start is None else idx.searchsorted(start)
    t1 = len(idx) if end is None else idx.searchsorted(end)
    fees = payouts = 0.0
    n_chal = n_pass = n_funded_breach = 0
    events = []
    i = t0
    while i < t1 - 1:
        fees += rule["fee"]; n_chal += 1
        passed = True
        for tgt in rule["targets"]:
            close, worst, active = phase_path(strat, i, t1)
            close, worst = close * risk * START, worst * risk * START
            peak = 0.0; tdays = set(); cur = None; ref = 0.0; ok = None
            for k in range(len(close)):
                d = day[i + k]
                if d != cur:
                    cur = d; ref = close[k - 1] if k > 0 else 0.0
                if active[k]:
                    tdays.add(d)
                floor = (peak if rule["trail"] else 0.0) - rule["maxl"] * START
                if worst[k] <= floor or worst[k] <= ref - rule["daily"] * START:
                    ok = False; break
                peak = max(peak, close[k])
                if close[k] >= tgt * START and len(tdays) >= 5:
                    ok = True; break
            if ok is None:
                return fees, payouts, n_chal, n_pass, n_funded_breach, events, True
            i = i + k + 1
            if not ok:
                passed = False; break
        events.append((idx[min(i, len(idx) - 1)], "pass" if passed else "fail"))
        if not passed:
            continue
        n_pass += 1
        # funded account: starts flat; payouts at month ends from closed equity (open trades count, as the
        # firm would see them; the payout is 80% of equity above the start)
        close, worst, active = phase_path(strat, i, t1)
        close, worst = close * risk * START, worst * risk * START
        base = 0.0; peak = 0.0; cur = None; ref = 0.0; month = idx[i].to_period("M"); breached = False
        for k in range(len(close)):
            d = day[i + k]
            eq_c, eq_w = close[k] - base, worst[k] - base
            if d != cur:
                cur = d; ref = (close[k - 1] - base) if k > 0 else 0.0
            floor = (peak if rule["trail"] else 0.0) - rule["maxl"] * START
            if eq_w <= floor or eq_w <= ref - rule["daily"] * START:
                n_funded_breach += 1; events.append((idx[i + k], f"funded breach (paid so far {payouts:,.0f})"))
                breached = True; break
            peak = max(peak, eq_c)
            m = idx[i + k].to_period("M")
            if m != month:
                month = m
                if eq_c >= 100:
                    payouts += 0.8 * eq_c
                    base += eq_c; ref -= eq_c; peak = 0.0
        i = i + k + 1
        if not breached:
            break
    return fees, payouts, n_chal, n_pass, n_funded_breach, events, False


for _s in ("sfpvol", "bbb"):
    TT[_s] = trade_table(_s)


rows = []
yrs = (BARS.index[-1] - BARS.index[0]).days / 365.25
for strat in ("sfpvol", "bbb"):
    for rname, rule in RULES.items():
        for risk in (0.0025, 0.005, 0.0075, 0.01, 0.015):
            fees, pay, nc, npass, nfb, ev, _ = simulate(strat, risk, rule)
            rows.append(dict(strategy=strat, firm=rname, risk=f"{risk:.2%}", challenges=nc, passed=npass,
                             funded_breaches=nfb, fees=round(fees), payouts=round(pay), net=round(pay - fees),
                             net_per_year=round((pay - fees) / yrs)))
res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(f"Continuous run Sep 2020 - Oct 2026 ({yrs:.1f} years), one account at a time, $10k accounts:")
print(res.to_string(index=False))
res.to_csv("crypto_prop_sim_results.csv", index=False)

# own-account comparison: the same risk on your own $10k, no firm rules
print("\nOwn $10k account, same fixed risk (no limits), profit per year and worst drop:")
for strat in ("sfpvol", "bbb"):
    for risk in (0.0025, 0.005, 0.0075, 0.01):
        c = P[f"{strat}_close"] * risk * START
        w = P[f"{strat}_worst"] * risk * START
        print(f"  {strat:6s} risk {risk:.2%}: ${c.iloc[-1] / yrs:,.0f}/yr, worst drop ${(w - c.cummax()).min():,.0f} "
              f"({(w - c.cummax()).min() / START:.1%}), worst day ${(c.resample('1D').last().diff()).min():,.0f}")

# robustness: start a fresh 12-month run at each month (Sep 2020 - Oct 2025)
print("\n12-month runs started every month (61 starts): median and worst net $, share of runs with net > 0")
for strat in ("sfpvol", "bbb"):
    for rname, rule in RULES.items():
        for risk in (0.005, 0.0075, 0.01):
            nets = []
            for s in pd.date_range("2020-09-01", "2025-10-01", freq="MS"):
                f, p, *_ = simulate(strat, risk, rule, start=s, end=s + pd.DateOffset(months=12))
                nets.append(p - f)
            nets = np.array(nets)
            print(f"  {strat:6s} {rname:12s} risk {risk:.2%}: median ${np.median(nets):+,.0f}, worst ${nets.min():+,.0f}, "
                  f"best ${nets.max():+,.0f}, positive {np.mean(nets > 0):.0%}")
