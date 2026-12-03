"""Market Profile (TPO) day-trading rules on Nasdaq-100 and S&P 500, 1-minute Dukascopy data.

Rules were written down before running (no tuning):

Profile: prior day's regular session (09:30-16:00 New York), 30-minute TPO periods, price bins of 0.05%
of price. POC = bin with most TPOs; value area (VA) = 70% of TPOs, grown from the POC one bin at a time
toward the side with more TPOs.

S1  80% rule (Dalton): today opens outside yesterday's VA, then two consecutive 30-min periods close
    inside it -> trade toward the far edge. Entry at the next 1-min open after the 2nd period closes
    (last entry 15:00). Target = far VA edge. Stop = today's extreme outside the VA so far. Flat 15:55.
S1b Same with one 30-min period closing inside (the popular short version).
S2  Inside-value rotation: open inside VA; first touch of VAL (VAH) after 10:00 -> buy (sell) with a limit
    at the edge (filled only if price trades 1 tick through). Target = POC, stop 0.5 x VA width beyond the
    edge. Flat 15:55.
S3  Acceptance outside value: open outside VA and the first 30-min period closes outside on the same side
    -> trade away from value at 10:00. Stop = the VA edge. No target; flat 15:55.

Costs a round trip: NQ 1.62 points (2 ticks slippage a side + $1.24 on MNQ at $2/pt), ES 1.25 points
(MES $5/pt). Limit entries (S2) pay slippage on the exit only.
Luck check: same days and side, entry at a random minute 10:00-15:00, same stop/target levels, 100 draws.
Stop and target in the same minute -> stop.
Usage: python market_profile/mp_test.py
"""
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "mp"
OUT = Path(__file__).resolve().parent
MKT = {"NQ": dict(files=["NQ_a.parquet", "NQ_b.parquet"], tick=0.25, cost_mkt=1.62, cost_lim=1.12, usd=2),
       "ES": dict(files=["ES.parquet"], tick=0.25, cost_mkt=1.25, cost_lim=0.75, usd=5)}
rng = np.random.default_rng(11)
import os
BIN = float(os.environ.get("MP_BIN", "0.0005"))   # bin size as a fraction of price


def load(files):
    m = pd.concat([pd.read_parquet(D / f) for f in files]).sort_index()
    m = m[~m.index.duplicated()]
    idx = m.index.tz_localize("UTC") if m.index.tz is None else m.index
    m.index = idx.tz_convert("America/New_York")
    t = m.index.hour * 60 + m.index.minute
    return m[(t >= 570) & (t < 960)]


def profile(day):
    """POC, VAL, VAH from 30-min TPO periods of one regular session."""
    step = day.close.iloc[0] * BIN
    per = day.groupby((day.index.hour * 60 + day.index.minute - 570) // 30).agg(high=("high", "max"), low=("low", "min"))
    lo = np.floor(per.low.min() / step)
    hi = np.floor(per.high.max() / step)
    n = int(hi - lo) + 1
    cnt = np.zeros(n)
    for h, l in zip(per.high, per.low):
        cnt[int(np.floor(l / step) - lo): int(np.floor(h / step) - lo) + 1] += 1
    mid = n / 2
    poc = max(range(n), key=lambda i: (cnt[i], -abs(i - mid)))
    a = b = poc
    tot, need = cnt[poc], 0.7 * cnt.sum()
    while tot < need:
        up = cnt[b + 1] if b + 1 < n else -1
        dn = cnt[a - 1] if a - 1 >= 0 else -1
        if up >= dn:
            b += 1; tot += up
        else:
            a -= 1; tot += dn
    px = lambda i: (lo + i + 0.5) * step
    return px(poc), (lo + a) * step, (lo + b + 1) * step


def walk(H, L, C, O, start, d, stop, target, tick):
    """From 1-min bar `start` (entry at its open) to 15:55. Returns exit price, kind."""
    end = len(C) - 5                                   # 15:55 bar
    for j in range(start, end):
        if (d > 0 and L[j] <= stop) or (d < 0 and H[j] >= stop):
            return (min(O[j], stop) if d > 0 else max(O[j], stop)), "stop"
        if target is not None and ((d > 0 and H[j] >= target + tick) or (d < 0 and L[j] <= target - tick)):
            return target, "target"
    return O[end], "close"


def run(name):
    cfg = MKT[name]
    m = load(cfg["files"])
    days = [g for _, g in m.groupby(m.index.date) if len(g) > 350]
    rows, rand = [], []
    for prev, day in zip(days[:-1], days[1:]):
        poc, val, vah = profile(prev)
        O, H, L, C = (day[c].to_numpy() for c in ("open", "high", "low", "close"))
        mins = day.index.hour * 60 + day.index.minute - 570
        o = O[0]
        date = day.index[0].date()
        p_close = C[np.r_[np.where(np.diff(mins // 30) != 0)[0], len(C) - 1]]   # 30-min closes
        p_end = np.r_[np.where(np.diff(mins // 30) != 0)[0], len(C) - 1]       # their last bar index
        trades = []
        outside = 1 if o > vah else (-1 if o < val else 0)
        if outside:
            inside = (p_close > val) & (p_close < vah)
            for k, nm in ((2, "S1 80% rule (2 periods)"), (1, "S1b 80% rule (1 period)")):
                for i in range(k - 1, len(p_close)):
                    if inside[i - k + 1: i + 1].all():
                        e = p_end[i] + 1
                        if e < len(C) and mins[e] <= 330:
                            d = -outside
                            stop = H[:e].max() if outside > 0 else L[:e].min()
                            tgt = val if d < 0 else vah
                            trades.append((nm, e, d, O[e], stop, tgt, cfg["cost_mkt"]))
                        break
            if (outside > 0 and p_close[0] > vah) or (outside < 0 and p_close[0] < val):
                e = p_end[0] + 1
                d = outside
                trades.append(("S3 acceptance outside value", e, d, O[e], vah if d > 0 else val, None, cfg["cost_mkt"]))
        else:
            w = vah - val
            for j in range(30, len(C) - 5):
                if L[j] < val - cfg["tick"]:
                    trades.append(("S2 inside-value rotation", j, 1, val, val - 0.5 * w, poc, cfg["cost_lim"]))
                    break
                if H[j] > vah + cfg["tick"]:
                    trades.append(("S2 inside-value rotation", j, -1, vah, vah + 0.5 * w, poc, cfg["cost_lim"]))
                    break
        for nm, e, d, entry, stop, tgt, cost in trades:
            if (stop - entry) * d >= 0 or (tgt is not None and (tgt - entry) * d <= 0):
                continue                                   # already through stop/target at entry
            if nm.startswith("S2"):                        # limit fill bar: check the stop in the fill bar
                Oe = O.copy(); Oe[e] = entry
                xp, kind = walk(H, L, C, Oe, e, d, stop, tgt, cfg["tick"])
            else:
                xp, kind = walk(H, L, C, O, e, d, stop, tgt, cfg["tick"])
            rows.append(dict(mkt=name, date=date, rule=nm, dir=d, entry=entry, exit=xp, kind=kind,
                             pts=d * (xp - entry) - cost, risk=abs(entry - stop),
                             reached_far=(None if tgt is None else bool((H[e:].max() >= tgt) if d > 0 else (L[e:].min() <= tgt)))))
            # luck: random entry minute, same side, same stop/target levels
            ok = np.where((mins >= 30) & (mins <= 330))[0]
            r = []
            for _ in range(100):
                j = rng.choice(ok)
                if (stop - O[j]) * d >= 0 or (tgt is not None and (tgt - O[j]) * d <= 0):
                    continue
                xp2, _ = walk(H, L, C, O, j, d, stop, tgt, cfg["tick"])
                r.append(d * (xp2 - O[j]) - cfg["cost_mkt"])
            rand.append(dict(mkt=name, date=date, rule=nm, rand_pts=np.mean(r) if r else np.nan))
    t = pd.DataFrame(rows)
    t["rand_pts"] = pd.DataFrame(rand).rand_pts.to_numpy()
    t["usd"] = t.pts * cfg["usd"]
    return t


def report(t):
    t["year"] = pd.to_datetime(t.date).dt.year
    t["period"] = np.where(t.year < 2020, "2013-19", "2020-26")
    out = []
    for (mk, rule, per), g in t.groupby(["mkt", "rule", "period"]):
        eq = g.usd.cumsum()
        by = g.groupby("year").usd.sum()
        out.append(dict(mkt=mk, rule=rule, period=per, trades=len(g), per_yr=len(g) / g.year.nunique(),
                        far_side_hit=g.reached_far.mean() if g.reached_far.notna().any() else np.nan,
                        win=(g.pts > 0).mean(), pts=g.pts.mean(), rand_pts=g.rand_pts.mean(),
                        t=g.pts.mean() / g.pts.std() * np.sqrt(len(g)), usd_yr=by.mean(),
                        worst_dd=(eq.cummax().clip(lower=0) - eq).max(), yrs_pos=f"{(by > 0).sum()}/{len(by)}"))
    return pd.DataFrame(out)


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    t = pd.concat([run(k) for k in MKT], ignore_index=True)
    t.to_csv(OUT / "mp_trades.csv", index=False, float_format="%.3f")
    r = report(t)
    r.to_csv(OUT / "mp_results.csv", index=False, float_format="%.3f")
    print(r.round(3).to_string(index=False))
    print("\nby year, $ on 1 micro:")
    print(t.pivot_table(index="year", columns=["mkt", "rule"], values="usd", aggfunc="sum").round(0).to_string())
