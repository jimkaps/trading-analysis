"""Idea 4: BTC "CME gap fill" (9 Dec 2026).

Folk claim: BTC returns to the CME futures Friday close after the weekend ("CME gaps always fill").
Approximation: CME BTC futures closed Friday 16:00 Chicago and reopened Sunday 17:00 Chicago
(Dec 2017 - May 2026; CME went 24/7 for crypto from 29 May 2026, so the gaps stop there).
Gap = Binance BTCUSDT spot price at the Sunday reopen / spot price at the Friday close - 1
(the futures basis barely moves over a weekend, so the spot move is the futures gap).

Trade   at the Sunday-reopen hour, if |gap| >= thr:
          fade   = trade back toward the Friday close; target = f x gap back
          follow = trade with the gap; target = f x gap further
        stop = s x |gap| against the entry (or none), time exit after H hours.
        1-h bars; stop counted first when stop and target share a bar.
Grid    thr 0.5/1/2/3/5%, side fade/follow, f 0.5/1.0, s 0.5/1/2/none, H 12/24/48/120 h = 320 cells.
Costs   0.10% a round trip (taker both sides); maker exits would cut this to ~0.06%.
Periods IS Dec 2017 - 2021, OOS 2022 - May 2026. Pick = best IS t with >= 30 IS trades.
Luck    the same grid on 70 placebo "weekends": the same 49-hour window shifted 49..118 hours later
        (Sunday night to Friday, no CME closure inside). Also the plain fill rate vs placebo.

Usage: python cme_gap.py BTC_1H_CSV OUT_DIR
"""
import sys, itertools, os
import numpy as np
import pandas as pd
from common import trade_stats, flatten, summarise_grid, tstat, pct

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
PER = [("2017-12-15", "2021-12-31", "IS"), ("2022-01-01", "2026-05-28", "OOS")]
COST = 0.0010
GRID = list(itertools.product([.005, .01, .02, .03, .05], ["fade", "follow"], [0.5, 1.0], [0.5, 1, 2, None], [12, 24, 48, 120]))

b = pd.read_csv(SRC, index_col=0)
b.index = pd.to_datetime(b.index, utc=True, format="ISO8601").as_unit("ns").floor("1h")
b = b[~b.index.duplicated()]
b = b.reindex(pd.date_range(b.index[0], b.index[-1], freq="1h"))   # gaps in Binance data -> NaN rows
O, H, L, C = (b[c].values for c in ["open", "high", "low", "close"])
pos = pd.Series(np.arange(len(b)), index=b.index)


def weekends(shift_h=0):
    """(fri_close_idx, reopen_idx) pairs in bar positions. Friday close price = close of the bar that
    ends at Fri 16:00 Chicago; entry = open of the bar starting Sun 17:00 Chicago."""
    out = []
    fris = pd.date_range("2017-12-15", "2026-05-22", freq="W-FRI")
    for f in fris:
        fc = pd.Timestamp(f.date()).tz_localize("America/Chicago") + pd.Timedelta(hours=16)
        ro = (pd.Timestamp(f.date()) + pd.Timedelta(days=2, hours=17)).tz_localize("America/Chicago")
        fc_u = fc.tz_convert("UTC") + pd.Timedelta(hours=shift_h)
        ro_u = ro.tz_convert("UTC") + pd.Timedelta(hours=shift_h)
        i = pos.get(fc_u - pd.Timedelta(hours=1)); j = pos.get(ro_u)
        if i is None or j is None or j + 121 >= len(b) or np.isnan(C[i]) or np.isnan(O[j]):
            continue
        out.append((int(i), int(j)))
    return out


def sim(events, thr, side, f, s, Hh):
    rets, times = [], []
    for i, j in events:
        pf, pe = C[i], O[j]
        g = pe / pf - 1
        if abs(g) < thr:
            continue
        d = -np.sign(g) if side == "fade" else np.sign(g)        # +1 long, -1 short
        gap_abs = abs(pe - pf)
        tgt = pe + d * f * gap_abs
        stp = None if s is None else pe - d * s * gap_abs
        ex = None
        for k in range(j, j + Hh):
            hi, lo = H[k], L[k]
            if np.isnan(hi):
                continue
            if stp is not None and ((d > 0 and lo <= stp) or (d < 0 and hi >= stp)):
                ex = stp; break
            if (d > 0 and hi >= tgt) or (d < 0 and lo <= tgt):
                ex = tgt; break
        if ex is None:
            k = j + Hh - 1
            while np.isnan(C[k]): k -= 1
            ex = C[k]
        rets.append(d * (ex / pe - 1) - COST)
        times.append(b.index[k])
    return pd.Series(rets, index=pd.DatetimeIndex(times), dtype=float)


def grid(events, full=True):
    out = []
    for thr, side, f, s, Hh in GRID:
        r = sim(events, thr, side, f, s, Hh)
        if full:
            out.append(dict(thr=thr, side=side, f=f, s=s if s else "none", H=Hh, **flatten(trade_stats(r, PER))))
        else:
            row = []
            for lo, hi, _ in PER:
                x = r.loc[lo:hi].values
                row += [len(x), tstat(x), x.mean() if len(x) else np.nan]
            out.append(row)
    return pd.DataFrame(out) if full else np.array(out)


def fill_rate(events, thr=0.01, hours=168):
    """Share of |gap| >= thr that trade back to the Friday close within `hours`."""
    hit = tot = 0
    for i, j in events:
        pf, pe = C[i], O[j]
        if abs(pe / pf - 1) < thr:
            continue
        tot += 1
        w = slice(j, j + hours)
        if np.nanmin(L[w]) <= pf <= np.nanmax(H[w]):
            hit += 1
    return hit / tot if tot else np.nan, tot


if __name__ == "__main__":
    ev = weekends()
    lines = [f"{len(ev)} CME weekends Dec 2017 - May 2026"]
    gaps = np.array([O[j] / C[i] - 1 for i, j in ev])
    lines.append(f"|gap| >= 1%: {np.mean(np.abs(gaps) >= .01):.0%} of weekends; median |gap| {np.median(np.abs(gaps)):.2%}")
    for thr in [.005, .01, .02, .03]:
        fr, n = fill_rate(ev, thr)
        pl = [fill_rate(weekends(k), thr)[0] for k in range(49, 119, 3)]
        lines.append(f"Fill within 1 week, |gap| >= {thr:.1%}: real {fr:.0%} (n={n}) vs placebo windows {np.nanmean(pl):.0%} "
                     f"(range {np.nanmin(pl):.0%}-{np.nanmax(pl):.0%})")
    res = grid(ev)
    res.to_csv(f"{OUT}/cme_gap_grid.csv", index=False)
    best, rob = summarise_grid(res, "IS", ["OOS"], min_n=30)
    lines.append(f"\n=== Grid: {len(res)} cells ===")
    lines.append(f"Best IS cell: thr={best.thr} side={best.side} f={best.f} stop={best.s} H={best.H}")
    for p in ["IS", "OOS"]:
        lines.append(f"  {p}: n={best[p+'_n']:.0f} mean={pct(best[p+'_mean'])} t={best[p+'_t']:.2f} win={best[p+'_win']:.2f} "
                     f"$/yr on $10k={best[p+'_pnl_yr']:.0f} dd=${best[p+'_dd']:.0f} yrs_up={best[p+'_yrs_up']}")
    lines.append("  robustness: " + ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in rob.items()))
    top = res[res.IS_n >= 30].sort_values("IS_t", ascending=False).head(10)
    lines.append("  top-10 IS cells:\n" + top[["thr", "side", "f", "s", "H", "IS_n", "IS_t", "IS_mean", "OOS_n", "OOS_t", "OOS_mean"]].round(4).to_string(index=False))
    for sd in ["fade", "follow"]:
        sub = res[(res.side == sd) & (res.IS_n >= 30)]
        lines.append(f"  {sd}: share of cells positive IS {(sub.IS_mean > 0).mean():.0%}, OOS {(sub.OOS_mean > 0).mean():.0%}")
    pl = []
    for k in range(49, 119):
        a = grid(weekends(k), full=False)
        a = a[a[:, 0] >= 30]
        if len(a):
            bb = a[np.argmax(a[:, 1])]
            pl.append((k, bb[1], bb[4], bb[5]))
    pl = pd.DataFrame(pl, columns=["shift_h", "IS_t", "OOS_t", "OOS_mean"])
    pl.to_csv(f"{OUT}/cme_gap_placebo.csv", index=False)
    lines.append(f"  LUCK ({len(pl)} placebo windows): best-IS t real={best.IS_t:.2f} vs placebo median {pl.IS_t.median():.2f}, "
                 f"95th pct {pl.IS_t.quantile(.95):.2f}; share >= real {(pl.IS_t >= best.IS_t).mean():.2f}; "
                 f"placebo picks OOS t median {pl.OOS_t.median():.2f} vs real {best.OOS_t:.2f}")
    txt = "\n".join(lines)
    print(txt)
    open(f"{OUT}/cme_gap_output.txt", "w").write(txt)
