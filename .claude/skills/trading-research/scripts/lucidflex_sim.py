#!/usr/bin/env python3
"""Lucid Flex 50K simulator: evaluations, funded account, payouts and breaches from daily P&L.

Rules follow references/prop-firms.md (third-party summaries + the user's dashboard, Nov 2026).
Every number is a parameter because several rules are unconfirmed ([VERIFY] there).

Input CSV columns (header required):
  date        YYYY-MM-DD, one row per trading day (days with no trade can be omitted or 0)
  pnl         the day's net P&L in $ after commissions, at the size traded
  low         optional: the day's worst running P&L (<= 0), for the intraday breach check;
              defaults to min(pnl, 0)
  pnl_eval    optional: P&L to use in the evaluation phase (e.g. with a daily profit cap);
              defaults to pnl
  low_eval    optional, as low for the evaluation phase

Usage:
  python lucidflex_sim.py daily.csv                      # one run from the first date
  python lucidflex_sim.py daily.csv --start-every 2      # a run starting every 2 months
  python lucidflex_sim.py daily.csv --log                # print every event
"""
import argparse
import csv
import statistics
import sys
from dataclasses import dataclass, field
from datetime import date


@dataclass
class Rules:
    start: float = 50_000
    mll: float = 2_000              # max loss limit below the end-of-day peak
    lock_offset: float = 100        # floor stops at start + lock_offset
    eval_target: float = 3_000
    eval_consistency: float = 0.40  # best day <= this share of total profit
    eval_min_days: int = 3
    eval_cost: float = 88           # reset / evaluation price with coupon
    activation_cost: float = 0
    min_profit_day: float = 150
    qualifying_days: int = 5
    payout_min: float = 500
    payout_max: float = 2_000
    payout_share: float = 0.50      # of cycle profit
    split: float = 0.90
    max_payouts: int = 5            # then the account moves toward live
    min_cushion: float = 1_000      # policy: keep this much above the floor after a payout
    lock_on_request: bool = True    # floor jumps to the lock level at a payout request [VERIFY]

    @property
    def lock(self):
        return self.start + self.lock_offset


@dataclass
class Result:
    evals_bought: int = 0
    passes: int = 0
    funded_breaches: int = 0
    graduated: int = 0
    payouts: int = 0
    gross_paid: float = 0.0
    received: float = 0.0
    fees: float = 0.0
    days: int = 0
    events: list = field(default_factory=list)

    @property
    def net(self):
        return self.received - self.fees


def load(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            pnl = float(r["pnl"])
            low = float(r["low"]) if r.get("low") not in (None, "") else min(pnl, 0.0)
            has_pe = r.get("pnl_eval") not in (None, "")
            pe = float(r["pnl_eval"]) if has_pe else pnl
            if r.get("low_eval") not in (None, ""):
                le = float(r["low_eval"])
            else:
                le = min(pe, 0.0) if has_pe else low
            rows.append((date.fromisoformat(r["date"][:10]), pnl, min(low, 0.0), pe, min(le, 0.0)))
    rows.sort()
    return rows


def simulate(rows, rules: Rules, log=False):
    res = Result()
    phase = None
    st = {}

    def note(d, msg):
        if log:
            res.events.append(f"{d}  {msg}")

    def new_eval(d):
        nonlocal phase, st
        phase = "eval"
        res.evals_bought += 1
        res.fees += rules.eval_cost
        st = dict(bal=rules.start, peak=rules.start, floor=rules.start - rules.mll, best=0.0, days=0)
        note(d, f"buy evaluation #{res.evals_bought}")

    def new_funded(d):
        nonlocal phase, st
        phase = "funded"
        res.fees += rules.activation_cost
        st = dict(bal=rules.start, peak=rules.start, floor=rules.start - rules.mll,
                  cycle=0.0, qdays=0, payouts=0)
        note(d, "funded account starts")

    def eod_floor():
        st["peak"] = max(st["peak"], st["bal"])
        st["floor"] = max(st["floor"], min(st["peak"] - rules.mll, rules.lock))

    for d, pnl, low, pnl_e, low_e in rows:
        res.days += 1
        if phase is None:
            new_eval(d)
        if phase == "eval":
            if st["bal"] + low_e <= st["floor"]:
                note(d, f"evaluation failed (balance {st['bal']:.0f}, floor {st['floor']:.0f})")
                new_eval(d)
                continue
            st["bal"] += pnl_e
            if pnl_e != 0:
                st["days"] += 1
            st["best"] = max(st["best"], pnl_e)
            eod_floor()
            profit = st["bal"] - rules.start
            if (profit >= rules.eval_target and st["days"] >= rules.eval_min_days
                    and st["best"] <= rules.eval_consistency * profit):
                res.passes += 1
                note(d, f"evaluation passed (profit {profit:.0f}, best day {st['best']:.0f})")
                new_funded(d)
            continue

        # funded
        if st["bal"] + low <= st["floor"]:
            res.funded_breaches += 1
            note(d, f"funded account breached (balance {st['bal']:.0f}, floor {st['floor']:.0f})")
            new_eval(d)
            continue
        st["bal"] += pnl
        st["cycle"] += pnl
        if pnl >= rules.min_profit_day:
            st["qdays"] += 1
        eod_floor()
        if st["qdays"] >= rules.qualifying_days and st["cycle"] > 0:
            floor_after = max(st["floor"], rules.lock) if rules.lock_on_request else st["floor"]
            room = st["bal"] - floor_after - rules.min_cushion
            amount = min(rules.payout_share * st["cycle"], rules.payout_max, room)
            if amount >= rules.payout_min:
                amount = float(int(amount))
                st["bal"] -= amount
                st["floor"] = floor_after
                st["cycle"], st["qdays"] = 0.0, 0
                st["payouts"] += 1
                res.payouts += 1
                res.gross_paid += amount
                res.received += amount * rules.split
                note(d, f"payout {st['payouts']}: {amount:.0f} (you get {amount * rules.split:.0f}), "
                        f"cushion now {st['bal'] - st['floor']:.0f}")
                if st["payouts"] >= rules.max_payouts:
                    res.graduated += 1
                    note(d, "5 payouts: account moves toward live; starting a new evaluation")
                    phase = None
    return res


def years(rows):
    if not rows:
        return 0.0
    return max((rows[-1][0] - rows[0][0]).days / 365.25, 1 / 365.25)


def summary(res, yrs):
    return (f"evaluations bought {res.evals_bought}, passed {res.passes}, funded breaches "
            f"{res.funded_breaches}, payouts {res.payouts} (gross ${res.gross_paid:,.0f}), "
            f"received ${res.received:,.0f}, fees ${res.fees:,.0f}, net ${res.net:,.0f} "
            f"(${res.net / yrs:,.0f}/yr over {yrs:.1f} yrs)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--start-every", type=int, default=0, metavar="MONTHS",
                    help="run once from each start date this many months apart and report the spread")
    ap.add_argument("--log", action="store_true", help="print every event (single run only)")
    for name, val in vars(Rules()).items():
        ap.add_argument("--" + name.replace("_", "-"), type=type(val) if not isinstance(val, bool) else int,
                        default=val)
    a = ap.parse_args(argv)
    rules = Rules(**{k: (bool(v) if isinstance(getattr(Rules(), k), bool) else v)
                     for k, v in vars(a).items() if hasattr(Rules(), k)})
    rows = load(a.csv)
    if not rows:
        sys.exit("no rows")

    if not a.start_every:
        res = simulate(rows, rules, log=a.log)
        for e in res.events:
            print(e)
        print(summary(res, years(rows)))
        return

    first, last = rows[0][0], rows[-1][0]
    starts, y, m = [], first.year, first.month
    while date(y, m, 1) <= last:
        starts.append(date(y, m, 1))
        m += a.start_every
        y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    per_year = []
    for s in starts:
        sub = [r for r in rows if r[0] >= s]
        if years(sub) < 0.5:
            continue
        res = simulate(sub, rules)
        per_year.append(res.net / years(sub))
        print(f"start {s}: {summary(res, years(sub))}")
    if per_year:
        print(f"\nnet per year across {len(per_year)} starts: median ${statistics.median(per_year):,.0f}, "
              f"worst ${min(per_year):,.0f}, best ${max(per_year):,.0f}")


if __name__ == "__main__":
    main()
