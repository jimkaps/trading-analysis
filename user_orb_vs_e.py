"""User's London ORB vs preset E on NQ 5m (HistData Nasdaq-100 index, 2020-2026). 1 MNQ = $2/pt, cost 1.5 pts round trip.
User ORB: range 07:30-08:15 London; first candle (5m or 15m) that CLOSES outside -> enter at that close; SL 411 / TP 205 pts; one trade a day.
E: range 07:30-08:30 London; buy/sell stop at range high/low (first fill); SL = 1 x 14-day avg daily range; no TP; flat 15:55 NY.
Conservative: if SL and TP both inside one bar, SL counts first."""
import sys, numpy as np, pandas as pd
COST, USD = 1.5, 2.0
m = pd.read_csv(sys.argv[1], index_col=0); m.index = pd.to_datetime(m.index, utc=True)
m = m.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); m = m[~m.index.duplicated()].sort_index()
lon = m.index.tz_convert("Europe/London"); ny = m.index.tz_convert("America/New_York")
O, H, L, C = (m[c].values for c in ["open", "high", "low", "close"])
lmin = (lon.hour * 60 + lon.minute).values; nmin = (ny.hour * 60 + ny.minute).values
ldate = np.array(lon.date); nydate = np.array(ny.date)
# 14-day average daily range from the NY trading day (18:00-17:00), completed days only
td = (m.index.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)).floor("D")
dr = pd.DataFrame({"h": m.high.values, "l": m.low.values}, index=td).groupby(level=0).agg({"h": "max", "l": "min"})
adr = (dr.h - dr.l).rolling(14).mean().shift(1)
days = sorted(set(ldate)); pos = {}
for i, d in enumerate(ldate): pos.setdefault(d, []).append(i)

def exit_scan(k0, s, entry, sl, tp, end):
    for j in range(k0, end):
        if (L[j] <= sl) if s == 1 else (H[j] >= sl): return (min(O[j], sl) if s == 1 else max(O[j], sl)), "SL", j
        if tp is not None and ((H[j] >= tp) if s == 1 else (L[j] <= tp)): return tp, "TP", j
    return C[end - 1], "time", end - 1

def day_end(ix, exit_ny=955):
    e = [i for i in ix if nmin[i] < exit_ny and nydate[i] == ldate[ix[0]]]
    return (e[-1] + 1) if e else None

def user_orb(d, tf=5, sl_pts=411, tp_pts=205, exit_ny=955, last_entry_ny=None):
    ix = pos[d]; r = [i for i in ix if 450 <= lmin[i] < 495]
    if len(r) < 6: return None
    hi, lo = H[r].max(), L[r].min(); end = day_end(ix, exit_ny)
    if end is None: return None
    after = [i for i in ix if lmin[i] >= 495 and i < end]
    # build candles of tf minutes from 08:15 London
    k = 0
    while k < len(after):
        grp = [after[k]]; base = lmin[after[k]] - (lmin[after[k]] - 495) % tf
        while k + 1 < len(after) and lmin[after[k + 1]] < base + tf: k += 1; grp.append(after[k])
        k += 1; c = C[grp[-1]]
        if last_entry_ny is not None and nmin[grp[-1]] >= last_entry_ny: return None
        s = 1 if c > hi else -1 if c < lo else 0
        if s:
            e = grp[-1] + 1
            if e >= end: return None
            entry = c; sl = entry - s * sl_pts; tp = entry + s * tp_pts if tp_pts else None
            px, why, j = exit_scan(e, s, entry, sl, tp, end)
            return dict(date=d, side=s, entry=entry, exit=px, why=why, pts=(px - entry) * s - COST, t=lon[grp[-1]].strftime("%H:%M"))
    return None

def preset_e(d, exit_ny=955):
    ix = pos[d]; r = [i for i in ix if 450 <= lmin[i] < 510]
    if len(r) < 6: return None
    hi, lo = H[r].max(), L[r].min(); end = day_end(ix, exit_ny)
    a = adr.get(td[r[-1]], np.nan)
    if end is None or np.isnan(a): return None
    for i in [i for i in ix if lmin[i] >= 510 and i < end]:
        up, dn = H[i] >= hi, L[i] <= lo
        if not (up or dn): continue
        s = 1 if up and (not dn or abs(O[i] - hi) <= abs(O[i] - lo)) else -1
        entry = max(O[i], hi) if s == 1 else min(O[i], lo); sl = entry - s * a
        if (L[i] <= sl) if s == 1 else (H[i] >= sl): px, why = sl, "SL"
        elif up and dn: px, why = (lo if s == 1 else hi), "both broke"   # other side hit in same bar: conservative loss to the other level
        else: px, why, _ = exit_scan(i + 1, s, entry, sl, None, end)
        return dict(date=d, side=s, entry=entry, exit=px, why=why, pts=(px - entry) * s - COST, risk=a)
    return None

def stats(t, name):
    t = t.copy(); t["usd"] = t.pts * USD; t["y"] = pd.to_datetime(t.date).dt.year
    eq = t.usd.cumsum(); dd = (eq - eq.cummax()).min(); yrs = (pd.Timestamp(t.date.iloc[-1]) - pd.Timestamp(t.date.iloc[0])).days / 365.25
    by = t.groupby("y").usd.sum().round(0).astype(int)
    print(f"{name}: {len(t)} trades ({len(t)/yrs:.0f}/yr), win {(t.pts>0).mean():.0%}, ${t.usd.sum():,.0f} total, ${t.usd.sum()/yrs:,.0f}/yr, "
          f"avg ${t.usd.mean():.0f}/trade, worst DD ${dd:,.0f}, exits {t.why.value_counts().to_dict()}")
    print("   by year:", by.to_dict())
    return t

T = {}
T["U5"] = stats(pd.DataFrame([x for d in days if (x := user_orb(d, 5))]), "YOUR ORB, 5-min candle close")
T["U15"] = stats(pd.DataFrame([x for d in days if (x := user_orb(d, 15))]), "YOUR ORB, 15-min candle close")
T["U1"] = stats(pd.DataFrame([x for d in days if (x := user_orb(d, 5, exit_ny=1640))]), "YOUR ORB, 5-min, hold to 16:40 NY (Lucid cut-off)")
T["E"] = stats(pd.DataFrame([x for d in days if (x := preset_e(d))]), "PRESET E (same data)")
print("\nYour ORB variations (5-min candle, flat 15:55 NY):")
for sl_, tp_ in [(411, 205), (300, 150), (411, 411), (205, 205), (411, 0)]:
    t = pd.DataFrame([x for d in days if (x := user_orb(d, 5, sl_, tp_))]); yrs = 6.85
    a, b = t[pd.to_datetime(t.date).dt.year < 2024], t[pd.to_datetime(t.date).dt.year >= 2024]
    print(f"  SL {sl_} / TP {tp_ or 'none'}: win {(t.pts>0).mean():.0%}, ${t.pts.sum()*USD/yrs:,.0f}/yr, 2020-23 ${a.pts.sum()*USD/4:,.0f}/yr, 2024-26 ${b.pts.sum()*USD/2.85:,.0f}/yr")
u, e = T["U5"].set_index("date"), T["E"].set_index("date"); both = u.join(e, lsuffix="_u", rsuffix="_e", how="inner")
print(f"\nSame days: {len(both)} of {len(u)} of your trades; OPPOSITE direction on {(both.side_u != both.side_e).sum()} days ({(both.side_u != both.side_e).mean():.0%}); "
      f"daily P&L correlation {both.pts_u.corr(both.pts_e):.2f}")
print("E stop size in points: median %.0f, 2026 median %.0f, max %.0f" % (T["E"].risk.median(), T["E"][pd.to_datetime(T["E"].date).dt.year == 2026].risk.median(), T["E"].risk.max()))
