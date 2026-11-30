"""Combine the user's ORB and preset E: grid over range end, entry type, stop, take-profit, exit time.
Pick on 2020-23, check on 2024-26. 1 MNQ, 1.5 pt cost. Conservative intrabar rules."""
import sys, itertools, numpy as np, pandas as pd
COST, USD = 1.5, 2.0
m = pd.read_csv(sys.argv[1], index_col=0); m.index = pd.to_datetime(m.index, utc=True)
m = m.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); m = m[~m.index.duplicated()].sort_index()
lon = m.index.tz_convert("Europe/London"); ny = m.index.tz_convert("America/New_York")
O, H, L, C = (m[c].values for c in ["open", "high", "low", "close"])
lmin = (lon.hour * 60 + lon.minute).values; nmin = (ny.hour * 60 + ny.minute).values
ldate = np.array(lon.date); nyd = np.array(ny.date)
td = (ny.tz_localize(None) + pd.Timedelta(hours=6)).floor("D")
dr = pd.DataFrame({"h": H, "l": L}, index=td).groupby(level=0).agg({"h": "max", "l": "min"})
adr = (dr.h - dr.l).rolling(14).mean().shift(1)
D = {}
for i, d in enumerate(ldate): D.setdefault(d, [i, i]); D[d][1] = i + 1
days = sorted(D)
pre = {}
for d in days:
    a, b = D[d]; ix = np.arange(a, b)
    ends = {x: (ix[(nmin[ix] < x) & (nyd[ix] == d)][-1] + 1 if ((nmin[ix] < x) & (nyd[ix] == d)).any() else None) for x in (955, 1640)}
    pre[d] = (a, b, ends, adr.get(td[a + np.searchsorted(lmin[a:b], 450)] if (lmin[a:b] >= 450).any() else td[a], np.nan))

def first(mask):
    w = np.flatnonzero(mask); return w[0] if len(w) else None

def run(d, rend, entry, stop, tp, ex):
    a, b, ends, A = pre[d]; end = ends[ex]
    if end is None or np.isnan(A): return None
    lm = lmin[a:b]; r = np.flatnonzero((lm >= 450) & (lm < rend)) + a
    if len(r) < 6: return None
    hi, lo = H[r].max(), L[r].min(); s0 = r[-1] + 1
    if s0 >= end: return None
    if entry == "touch":
        up = H[s0:end] >= hi; dn = L[s0:end] <= lo; k = first(up | dn)
        if k is None: return None
        k += s0; both = up[k - s0] and dn[k - s0]
        s = 1 if up[k - s0] and (not dn[k - s0] or abs(O[k] - hi) <= abs(O[k] - lo)) else -1
        e_px = max(O[k], hi) if s == 1 else min(O[k], lo); scan0 = k   # entry bar included (conservative)
    else:
        cl = C[s0:end]; k = first((cl > hi) | (cl < lo))
        if k is None: return None
        k += s0; s = 1 if C[k] > hi else -1; e_px = C[k]; scan0 = k + 1; both = False
        if scan0 >= end: return None
    dist = {"411pts": 411.0, "1.0xADR": A, "0.75xADR": 0.75 * A, "1.5xADR": 1.5 * A, "1.5%": 0.015 * e_px, "range": (e_px - lo) if s == 1 else (hi - e_px)}[stop]
    if dist <= 5: return None
    sl = e_px - s * dist
    tpd = {"none": None, "205pts": 205.0, "0.5xADR": 0.5 * A, "1xADR": A, "1R": dist, "2R": 2 * dist}[tp]
    tpx = None if tpd is None else e_px + s * tpd
    seg = slice(scan0, end)
    slh = (L[seg] <= sl) if s == 1 else (H[seg] >= sl)
    j_sl = first(slh)
    if entry == "touch" and both: j_sl = 0
    j_tp = None
    if tpx is not None:
        tph = (H[seg] >= tpx) if s == 1 else (L[seg] <= tpx)
        if entry == "touch": tph[0] = False      # no target in the fill bar
        j_tp = first(tph)
    if j_sl is not None and (j_tp is None or j_sl <= j_tp):
        j = j_sl + scan0; px = sl if (entry == "touch" and j == scan0) else (min(O[j], sl) if s == 1 else max(O[j], sl))
    elif j_tp is not None: px = tpx
    else: px = C[end - 1]
    return (d, (px - e_px) * s - COST)

grid = list(itertools.product([495, 510, 525], ["touch", "close5"], ["411pts", "1.0xADR", "0.75xADR", "1.5xADR", "1.5%", "range"],
                              ["none", "205pts", "0.5xADR", "1xADR", "1R", "2R"], [955, 1640]))
rows = []
for g in grid:
    t = pd.DataFrame([x for d in days if (x := run(d, *g))], columns=["date", "pts"]); y = pd.to_datetime(t.date).dt.year
    usd = t.pts * USD; eq = usd.cumsum(); dd = (eq - eq.cummax()).min()
    tr, te = usd[y < 2024], usd[y >= 2024]
    rows.append(dict(range_end={495: "08:15", 510: "08:30", 525: "08:45"}[g[0]], entry=g[1], stop=g[2], tp=g[3], exit={955: "15:55", 1640: "16:40"}[g[4]],
                     usd_yr_train=tr.sum() / 4, usd_yr_test=te.sum() / 2.85, usd_yr=usd.sum() / 6.85, maxdd=dd, win=(t.pts > 0).mean(),
                     t_train=tr.mean() / tr.std() * np.sqrt(len(tr)), t_test=te.mean() / te.std() * np.sqrt(len(te)),
                     yrs_pos=int((usd.groupby(y).sum() > 0).sum())))
r = pd.DataFrame(rows); r["ret_dd"] = r.usd_yr / -r.maxdd
r.to_csv("orb_blend_results.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
ref = lambda q: r.query(q).round(2).to_string(index=False)
print("REFERENCES:"); print(ref("range_end=='08:15' and entry=='close5' and stop=='411pts' and tp=='205pts' and exit=='15:55'"))
print(ref("range_end=='08:30' and entry=='touch' and stop=='1.0xADR' and tp=='none' and exit=='15:55'"))
print("\nTOP 15 picked on 2020-23 (train) -> 2024-26 (test):")
print(r.sort_values("usd_yr_train", ascending=False).head(15).round(2).to_string(index=False))
print("\nAverage by each choice (all other settings mixed) - train / test $/yr:")
for c in ["range_end", "entry", "stop", "tp", "exit"]:
    print(r.groupby(c)[["usd_yr_train", "usd_yr_test", "maxdd"]].mean().round(0).to_string(), "\n")
