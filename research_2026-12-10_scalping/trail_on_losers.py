"""Can a trailing stop turn a losing strategy into a winner? (12 Dec 2026)

The losing scalps from 10 Dec are re-run with their exact entries. Only the exit changes: lib.run_trade is swapped
for a trailing version before each script runs, so every entry, time cap and cost stays as it was.
  S1 NQ   round-number fade / breakout (levels every 100 points; control levels offset by 37 / 63)
  S1 BTC  round-number fade / breakout ($1,000 levels; controls offset $370 / $630)
  S3 NQ   night-session fade to the session average
  S4 BTC  fade the weekend "CME gap"
plus ORB preset E rules on the S&P 500 (lost before) and a random-entry control on NQ.

Rules written before running. R = the trade's own initial risk (|entry - stop|). The original stop stays in place;
the trail only tightens it, and a trail move acts from the next minute.
  base                       : the script's own exit (stop, target, time cap)
  trail 1R, target kept      : add a trail 1R behind the best price since entry
  trail 0.5R / 1R / 2R       : drop the target; trail k x R behind the best price; same time cap
  start at +1R, trail 1R     : drop the target; no trail until the trade is +1R, then 1R behind the best price
Strategies without a stop (S5, some S2 variants) can't use an R-based trail and are left out; S6 doesn't use
run_trade. Judged per setting on both halves (A = to 2021, B = 2022-26) after costs.
Usage: python trail_on_losers.py
"""
import contextlib
import io
import os
import runpy
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = "/tmp/claude-0/s/929818008977/scratchpad/trail_runs"
os.makedirs(SCRATCH, exist_ok=True)
sys.path.insert(0, HERE)
import lib  # noqa: E402

ORIG = lib.run_trade


def make(mode, k):
    """mode 0: base; 1: trail k, keep target; 2: trail k, no target; 3: start at +1R then trail k, no target."""
    @njit(cache=False)
    def rt(hi, lo, op, cl, i0, entry, side, stop, target, last):
        if np.isnan(stop) or mode == 0:
            # no stop -> R undefined: fall back to the original rule
            for j in range(i0, last + 1):
                if side == 1:
                    if not np.isnan(stop) and lo[j] <= stop:
                        return (stop if (j == i0 or op[j] > stop) else op[j]), j, 1
                    if not np.isnan(target) and hi[j] >= target and j > i0:
                        return (target if op[j] < target else op[j]), j, 2
                else:
                    if not np.isnan(stop) and hi[j] >= stop:
                        return (stop if (j == i0 or op[j] < stop) else op[j]), j, 1
                    if not np.isnan(target) and lo[j] <= target and j > i0:
                        return (target if op[j] > target else op[j]), j, 2
            return cl[last], last, 0
        R = abs(entry - stop)
        tgt = target if mode == 1 else np.nan
        st = stop
        best = entry
        for j in range(i0, last + 1):
            if side == 1:
                if lo[j] <= st:
                    return (st if (j == i0 or op[j] > st) else op[j]), j, 1
                if not np.isnan(tgt) and hi[j] >= tgt and j > i0:
                    return (tgt if op[j] < tgt else op[j]), j, 2
                best = max(best, hi[j])
            else:
                if hi[j] >= st:
                    return (st if (j == i0 or op[j] < st) else op[j]), j, 1
                if not np.isnan(tgt) and lo[j] <= tgt and j > i0:
                    return (tgt if op[j] > tgt else op[j]), j, 2
                best = min(best, lo[j])
            if mode == 3 and side * (best - entry) < R:
                continue
            new = best - side * k * R
            st = max(st, new) if side == 1 else min(st, new)
        return cl[last], last, 0
    return rt


VARIANTS = [("base", 0, 0.0), ("trail 1R, target kept", 1, 1.0), ("trail 0.5R, no target", 2, 0.5),
            ("trail 1R, no target", 2, 1.0), ("trail 2R, no target", 2, 2.0), ("start at +1R, trail 1R", 3, 1.0)]
SCRIPTS = [("S1 NQ round numbers", "s1_round_numbers.py", ["nq"]),
           ("S1 BTC round numbers", "s1_round_numbers.py", ["btc"]),
           ("S3 NQ night fade", "s3_asia_fade.py", []),
           ("S4 BTC weekend gap", "s4_btc_cme_gap.py", [])]


def run_script(path, argv, rt):
    lib.run_trade = rt
    old_argv, old_cwd = sys.argv, os.getcwd()
    sys.argv = [path] + argv
    os.chdir(SCRATCH)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            g = runpy.run_path(os.path.join(HERE, path), run_name="__main__")
    finally:
        sys.argv = old_argv; os.chdir(old_cwd); lib.run_trade = ORIG
    f = {"s1_round_numbers.py": f"s1_round_{argv[0] if argv else ''}_results.csv",
         "s3_asia_fade.py": "s3_asia_fade_results.csv", "s4_btc_cme_gap.py": "s4_btc_cme_gap_results.csv"}[path]
    return pd.read_csv(os.path.join(SCRATCH, f))


def setting_cols(res):
    return [c for c in ("kind", "S", "T", "offset", "k", "m", "H") if c in res.columns]


rows = []
for sname, path, argv in SCRIPTS:
    base = None
    for vname, mode, k in VARIANTS:
        res = run_script(path, argv, make(mode, k))
        if "offset" in res.columns:
            res = res[res.offset == 0]                     # the real round-number levels only
        keys = setting_cols(res)
        if base is None:
            base = res.set_index(keys)
        r = res.set_index(keys)
        both = ((r.avg_A > 0) & (r.avg_B > 0))
        rows.append(dict(strategy=sname, exit=vname, settings=len(r),
                         best_A=r.avg_A.max(), best_B=r.avg_B.max(),
                         median_A=r.avg_A.median(), median_B=r.avg_B.median(),
                         positive_both=f"{int(both.sum())}/{len(r)}",
                         improved_both=f"{int(((r.avg_A > base.avg_A) & (r.avg_B > base.avg_B)).sum())}/{len(r)}",
                         best_setting=str(r.index[(r.avg_A + r.avg_B).argmax()])))
    print(f"done {sname}", flush=True)
out = pd.DataFrame(rows)

# ---------------- ORB E rules on the S&P 500, and a random-entry control on NQ
sys.path.insert(0, "/home/user/trading-analysis/research_2026-12-09_exits")
import orb_trails as ot  # noqa: E402


@njit
def random_entries(O, H, L, C, adr, seed, k, mode):
    """One random long-or-short entry a day at a random minute 10:00-14:00 NY, stop 0.25 x ADR, exit 15:55;
    mode 0 = stop only, 2 = trail k R, 3 = start at +1R then trail k R. Returns points."""
    np.random.seed(seed)
    nd = O.shape[0]
    out = np.full(nd, np.nan)
    for d in range(nd):
        m0 = 600 + np.random.randint(0, 240)
        side = 1 if np.random.random() < 0.5 else -1
        if not adr[d] > 0 or O[d, m0] != O[d, m0]:
            continue
        R = 0.25 * adr[d]
        tr = np.nan if mode == 0 else k * R
        st = R if mode == 3 else 0.0
        out[d] = ot.manage(O, H, L, C, d, m0, side, O[d, m0], R, np.nan, 954, tr, st, 0)
    return out


def periods(usd, lab):
    a = usd[usd.index < "2022-01-01"].dropna(); b = usd[usd.index >= "2022-01-01"].dropna()
    return dict(strategy=lab, avg_A=a.mean(), avg_B=b.mean(), n_A=len(a), n_B=len(b))


extra = []
es = pd.read_parquet("/home/user/trading-analysis/data/es_1m_2016.parquet")
es.columns = [c.lower() for c in es.columns]
days, O, H, L, C = ot.day_matrix(es, "Europe/London")
wk = days.weekday < 5
days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
rng = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
adr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
ny = pd.DatetimeIndex([pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55)
                       for d in days]).tz_convert("Europe/London")
exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
for vname, k, a in (("base", np.nan, 0.0), ("trail 0.5R, no target", 0.5, 0.0), ("trail 1R, no target", 1.0, 0.0),
                    ("trail 2R, no target", 2.0, 0.0), ("start at +1R, trail 1R", 1.0, 1.0)):
    pts = ot.orb_e(O, H, L, C, exm, adr, k, a, 0)
    usd = pd.Series((pts - 0.75) * 5, index=days)          # MES: $5 a point, 0.75 pts a round trip
    extra.append(dict(exit=vname, **periods(usd, "ORB E rules on S&P 500 ($/trade, 1 MES)")))

nq = pd.read_parquet("/home/user/trading-analysis/data/nq_1m_2013_2026.parquet")
nq.columns = [c.lower() for c in nq.columns]
nq = nq[nq.index >= "2016-12-01"]
days, O, H, L, C = ot.day_matrix(nq, "America/New_York")
wk = days.weekday < 5
days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
rng = np.nanmax(H[:, 570:960], axis=1) - np.nanmin(L[:, 570:960], axis=1)
adr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
for vname, mode, k in (("base (stop only)", 0, 0.0), ("trail 0.5R, no target", 2, 0.5), ("trail 1R, no target", 2, 1.0),
                       ("trail 2R, no target", 2, 2.0), ("start at +1R, trail 1R", 3, 1.0)):
    vals = [pd.Series(random_entries(O, H, L, C, adr, s, k, mode) - 1.62, index=days) for s in range(50)]
    allv = pd.concat(vals)
    extra.append(dict(exit=vname, **periods(allv, "Random entries on NQ, 50 runs (points/trade)")))
extra = pd.DataFrame(extra)

pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 40)
print("Losing scalps from 10 Dec with trailing stops. avg per trade after costs (NQ points, BTC %); "
      "A = to 2021, B = 2022-26.\n")
print(out.round(3).to_string(index=False))
print("\nORB rules on the S&P 500, and random entries on NQ:")
print(extra.round(2).to_string(index=False))
out.to_csv(os.path.join(HERE, "trail_on_losers_results.csv"), index=False)
extra.to_csv(os.path.join(HERE, "trail_on_losers_extra.csv"), index=False)
