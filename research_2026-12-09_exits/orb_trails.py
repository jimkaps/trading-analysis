"""Classic trailing stops not tested before, on NQ ORB preset E and on the user's 211/205 London ORB (12 Dec 2026).

Already tested (orb_exits.py, orb_swing1h.py, FINDINGS_orb_prop.md): 9 moving-average / VWAP trails, swing trails
(5/15-min, 1h), Parabolic SAR, break-even, partials. Not tested: a stop that trails a fixed distance behind the
best price since entry (chandelier), or that only starts trailing after a profit.

Rules written before running. Data: Dukascopy Nasdaq-100 1-min Jul 2013 - Nov 2026 (data/nq_1m_2013_2026.parquet).
Costs 1 point + $1.24 a round trip per MNQ (as orb_exits.py). Minute fills; stop counted first; a stop that the
minute opens through fills at the open; trail moves act from the next minute.
  ORB E    range 07:30-08:30 London, stop orders at the range high/low, first fill only, stop 1 x ADR(14), no target,
           flat at 15:55 NY.
           trail k ADR        : best high (low) since entry - k x ADR, every minute         k = 0.25, 0.5, 0.75, 1.0, 1.5
           trail k ADR 5m     : same, but the best price is the best 5-minute close           k = 0.25, 0.5, 0.75, 1.0
           start at +a, trail k: no trail until the trade is +a x ADR, then trail k x ADR     (a, k) = (0.5, 0.5),
                                                                                           (0.5, 1.0), (1.0, 0.5), (1.0, 1.0)
  London   range 02:30-03:20 ET (ten 5-min bars); entry at the next 5-min open after the first 5-min close outside
  211/205  the range (signals until 12:00 ET); stop 211, target 205 points; flat at the 15:55 bar close (16:00).
           trail D pts (target kept)      D = 100, 150, 211
           trail D pts, no target         D = 100, 150, 211, 300
           start at +100, trail D, no target   D = 100, 150
           no target, no trail (reference)
Periods: 2013-19, 2020-23, 2024-26. "Beats base" = more $ a year in all three periods.
Usage: python orb_trails.py
"""
import numpy as np
import pandas as pd
from numba import njit

ROOT = "/home/user/trading-analysis/"
COST_PTS, COST_USD = 1.0, 1.24
PERIODS = [("2013-19", "2013-07-01", "2020-01-01"), ("2020-23", "2020-01-01", "2024-01-01"),
           ("2024-26", "2024-01-01", "2027-01-01")]


def day_matrix(df, tz):
    loc = df.tz_convert(tz)
    d = loc.index.normalize()
    mins = (loc.index.hour * 60 + loc.index.minute).to_numpy()
    days, di = np.unique(d.tz_localize(None).to_numpy(), return_inverse=True)
    out = []
    for col in ("open", "high", "low", "close"):
        a = np.full((len(days), 1440), np.nan)
        a[di, mins] = loc[col].to_numpy()
        out.append(a)
    return pd.DatetimeIndex(days), *out


@njit
def manage(O, H, L, C, d, ent, side, px, sd, tp, last, trail, start, step5):
    """Run one trade from minute ent (filled at px, entry minute counts) to the close of minute last.
    sd stop distance, tp target distance (nan = none), trail distance (nan = none), start = profit before the
    trail starts, step5 = 1 to trail from the best 5-minute close. Returns points."""
    stop = px - side * sd
    tgt = px + side * tp if tp == tp else np.nan
    best = px; best5 = px
    for m in range(ent, last + 1):
        h = H[d, m]
        if h != h:
            continue
        o = O[d, m]; lo = L[d, m]
        if m > ent and (side > 0 and o <= stop or side < 0 and o >= stop):
            return side * (o - px)
        if side > 0 and lo <= stop or side < 0 and h >= stop:
            return side * (stop - px)
        if tgt == tgt and (side > 0 and h >= tgt or side < 0 and lo <= tgt):
            return side * (tgt - px)
        # end of minute: update trail (acts from the next minute)
        if trail == trail:
            if step5 == 1:
                if (m + 1) % 5 == 0:
                    c = C[d, m]
                    best5 = max(best5, c) if side > 0 else min(best5, c)
                ref = best5
            else:
                best = max(best, h) if side > 0 else min(best, lo)
                ref = best
            if side * (ref - px) >= start:
                new = ref - side * trail
                stop = max(stop, new) if side > 0 else min(stop, new)
    # flat at the close of the last minute with data
    for m in range(last, ent - 1, -1):
        if C[d, m] == C[d, m]:
            return side * (C[d, m] - px)
    return 0.0


@njit
def orb_e(O, H, L, C, exm, adr, trail_k, start_a, step5):
    nd = O.shape[0]
    out = np.full(nd, np.nan)
    for d in range(nd):
        if not adr[d] > 0:
            continue
        rh = -1e18; rl = 1e18; nbar = 0; nflat = 0
        for m in range(450, 510):
            h = H[d, m]
            if h == h:
                nbar += 1
                rh = max(rh, h); rl = min(rl, L[d, m])
                if h == L[d, m]: nflat += 1
        if nbar < 48 or nflat > nbar * 0.5 or rh <= rl:
            continue
        side = 0; ent = -1; px = 0.0
        for m in range(510, exm[d]):
            h = H[d, m]
            if h != h:
                continue
            o = O[d, m]; a = h >= rh; b = L[d, m] <= rl
            if a or b:
                if o >= rh: side = 1; px = o
                elif o <= rl: side = -1; px = o
                elif a and b:
                    if rh - o <= o - rl: side = 1; px = rh
                    else: side = -1; px = rl
                elif a: side = 1; px = rh
                else: side = -1; px = rl
                ent = m
                break
        if ent < 0:
            continue
        tr = trail_k * adr[d] if trail_k == trail_k else np.nan
        out[d] = manage(O, H, L, C, d, ent, side, px, adr[d], np.nan, exm[d] - 1, tr, start_a * adr[d], step5)
    return out


@njit
def london(O, H, L, C, tp, trail, start):
    nd = O.shape[0]
    out = np.full(nd, np.nan)
    for d in range(nd):
        rh = -1e18; rl = 1e18; nb = 0
        for k in range(30, 40):                      # 5-min bars 02:30..03:15 ET
            bh = -1e18; bl = 1e18; ok = False
            for m in range(k * 5, k * 5 + 5):
                if H[d, m] == H[d, m]:
                    ok = True; bh = max(bh, H[d, m]); bl = min(bl, L[d, m])
            if ok:
                nb += 1; rh = max(rh, bh); rl = min(rl, bl)
        if nb < 8:
            continue
        side = 0; ent = -1
        for k in range(40, 144):                     # signal bars 03:20..11:55 ET
            c = np.nan
            for m in range(k * 5 + 4, k * 5 - 1, -1):
                if C[d, m] == C[d, m]:
                    c = C[d, m]; break
            if c != c:
                continue
            if c > rh or c < rl:
                side = 1 if c > rh else -1
                for m in range(k * 5 + 5, 960):      # next bar's open
                    if O[d, m] == O[d, m]:
                        ent = m; break
                break
        if ent < 0 or ent > 955:
            continue
        px = O[d, ent]
        out[d] = manage(O, H, L, C, d, ent, side, px, 211.0, tp, 959, trail, start, 0)
    return out


def score(usd, base):
    rows = []
    for lab, lo, hi in PERIODS:
        v = usd[(usd.index >= lo) & (usd.index < hi)].dropna()
        yrs = (min(pd.Timestamp(hi), v.index[-1]) - max(pd.Timestamp(lo), v.index[0])).days / 365.25
        eq = v.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
        bv = base.reindex(v.index)
        y = v.groupby(v.index.year).sum()
        rows.append(dict(period=lab, per_yr=v.sum() / yrs, dd=dd, d_yr=(v - bv).sum() / yrs,
                         t=v.mean() / v.std() * np.sqrt(len(v)), yrs_pos=f"{(y > 0).sum()}/{len(y)}"))
    return rows


def main():
    df = pd.read_parquet(ROOT + "data/nq_1m_2013_2026.parquet")
    df.columns = [c.lower() for c in df.columns]
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    allrows = []

    # ---------------- ORB E
    days, O, H, L, C = day_matrix(df, "Europe/London")
    wk = days.weekday < 5
    days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    rng = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
    adr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
    ny = pd.DatetimeIndex([pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=15, minutes=55)
                           for d in days]).tz_convert("Europe/London")
    exm = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
    meth = [("E base (1 ADR stop, no trail)", np.nan, 0.0, 0)]
    meth += [(f"trail {k} ADR", k, 0.0, 0) for k in (0.25, 0.5, 0.75, 1.0, 1.5)]
    meth += [(f"trail {k} ADR, 5-min closes", k, 0.0, 1) for k in (0.25, 0.5, 0.75, 1.0)]
    meth += [(f"start at +{a} ADR, trail {k} ADR", k, a, 0) for a, k in ((0.5, 0.5), (0.5, 1.0), (1.0, 0.5), (1.0, 1.0))]
    base = None
    for name, k, a, s5 in meth:
        pts = orb_e(O, H, L, C, exm, adr, k, a, s5)
        usd = pd.Series((pts - COST_PTS) * 2 - COST_USD, index=days)
        if base is None:
            base = usd
        for r in score(usd, base):
            allrows.append(dict(strategy="ORB E", method=name, **r))

    # ---------------- London 211/205
    days, O, H, L, C = day_matrix(df, "America/New_York")
    wk = days.weekday < 5
    days, O, H, L, C = days[wk], O[wk], H[wk], L[wk], C[wk]
    meth = [("London base (211 stop, 205 target)", 205.0, np.nan, 0.0),
            ("no target, no trail", np.nan, np.nan, 0.0)]
    meth += [(f"trail {D} pts, target kept", 205.0, float(D), 0.0) for D in (100, 150, 211)]
    meth += [(f"trail {D} pts, no target", np.nan, float(D), 0.0) for D in (100, 150, 211, 300)]
    meth += [(f"start at +100, trail {D} pts, no target", np.nan, float(D), 100.0) for D in (100, 150)]
    base = None
    for name, tp, tr, st in meth:
        pts = london(O, H, L, C, tp, tr, st)
        usd = pd.Series((pts - COST_PTS) * 2 - COST_USD, index=days)
        if base is None:
            base = usd
            print(f"London base check: {usd.notna().sum()} trades; May 2019 - Nov 2026 "
                  f"{usd[usd.index >= '2019-05-01'].notna().sum()} trades, ${usd[usd.index >= '2019-05-01'].sum():,.0f} "
                  f"(TradingView: 1,898 trades, +$36.1k; 11 Dec rebuild 1,953, +$35.3k)")
        for r in score(usd, base):
            allrows.append(dict(strategy="London 211/205", method=name, **r))

    res = pd.DataFrame(allrows)
    res.to_csv(ROOT + "research_2026-12-09_exits/orb_trails_results.csv", index=False)
    for st in ("ORB E", "London 211/205"):
        g = res[res.strategy == st]
        piv = pd.concat({"$/yr": g.pivot_table(index="method", columns="period", values="per_yr", sort=False),
                         "vs base $/yr": g.pivot_table(index="method", columns="period", values="d_yr", sort=False),
                         "worst DD $": g.pivot_table(index="method", columns="period", values="dd", sort=False),
                         "yrs +": g.pivot_table(index="method", columns="period", values="yrs_pos", aggfunc="first",
                                                sort=False)}, axis=1)
        dyr = g.pivot_table(index="method", columns="period", values="d_yr", sort=False)
        piv["beats 3/3"] = (dyr > 0).all(axis=1)
        print(f"\n=== {st}: $ per 1 MNQ after costs")
        print(piv.round(0).to_string())


if __name__ == "__main__":
    main()
