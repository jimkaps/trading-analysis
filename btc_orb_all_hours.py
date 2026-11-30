"""ORB on BTC (Binance spot 5m, 2020 - Oct 2026), every hour of the day. Results in R and % per trade after 0.10% round-trip cost.
Grid: range start 00:00-23:00 London (hourly) + 07:30; range 30/60 min (45 for 07:30); entry touch / 5m close;
stop 0.5x / 1x 14-day ADR or opposite side of range; TP none / 2R / 0.5x stop (user-style 205/411); exit 4h / 8h after range end.
Pick on 2020-23, check 2024-26. Conservative intrabar rules."""
import sys, itertools, numpy as np, pandas as pd
COST = 0.0010
m = pd.read_csv(sys.argv[1], index_col=0); m.index = pd.to_datetime(m.index, utc=True)
m = m[~m.index.duplicated()].sort_index()
O, H, L, C = (m[c].values for c in ["Open", "High", "Low", "Close"]); T = m.index.as_unit("ns").asi8
lond = m.index.tz_convert("Europe/London")
dly = m.resample("D").agg({"High": "max", "Low": "min", "Close": "last"}).dropna()
adrp = ((dly.High - dly.Low) / dly.Close).rolling(14).mean().shift(1)       
adrp.index = adrp.index.tz_localize(None)   # 14-day avg range as % (UTC days, completed)
days = pd.date_range("2020-01-20", "2026-10-30", freq="D")
mid = {d: pd.Timestamp(d.date(), tz="Europe/London") for d in days}
def first(x):
    w = np.flatnonzero(x); return w[0] if len(w) else None
def run(start_min, length, entry, stop, tp, exit_h):
    out = []
    for d in days:
        t0 = mid[d] + pd.Timedelta(minutes=start_min); t1 = t0 + pd.Timedelta(minutes=length); t2 = t1 + pd.Timedelta(hours=exit_h)
        a, b, e = np.searchsorted(T, [t0.value, t1.value, t2.value])
        if b - a < length // 5 - 1 or e - b < 6: continue
        A = adrp.get(t0.tz_convert("UTC").normalize().tz_localize(None), np.nan)
        if np.isnan(A): continue
        hi, lo = H[a:b].max(), L[a:b].min()
        if entry == "touch":
            up = H[b:e] >= hi; dn = L[b:e] <= lo; k = first(up | dn)
            if k is None: continue
            both = up[k] and dn[k]; k += b
            s = 1 if up[k - b] and (not dn[k - b] or abs(O[k] - hi) <= abs(O[k] - lo)) else -1
            px0 = max(O[k], hi) if s == 1 else min(O[k], lo); sc = k
        else:
            cl = C[b:e]; k = first((cl > hi) | (cl < lo))
            if k is None: continue
            k += b; s = 1 if C[k] > hi else -1; px0 = C[k]; sc = k + 1; both = False
            if sc >= e: continue
        dist = {"0.5xADR": 0.5 * A * px0, "1xADR": A * px0, "range": (px0 - lo) if s == 1 else (hi - px0)}[stop]
        if dist <= px0 * 0.0005: continue
        sl = px0 - s * dist; tpx = {"none": None, "2R": px0 + s * 2 * dist, "0.5x stop": px0 + s * 0.5 * dist}[tp]
        slh = (L[sc:e] <= sl) if s == 1 else (H[sc:e] >= sl); js = 0 if both else first(slh)
        jt = None
        if tpx is not None:
            th = (H[sc:e] >= tpx) if s == 1 else (L[sc:e] <= tpx)
            if entry == "touch": th[0] = False
            jt = first(th)
        if js is not None and (jt is None or js <= jt):
            j = sc + js; px = sl if (entry == "touch" and j == sc) else (min(O[j], sl) if s == 1 else max(O[j], sl))
        elif jt is not None: px = tpx
        else: px = C[e - 1]
        ret = (px / px0 - 1) * s - COST
        out.append((d, ret, ret / (dist / px0)))
    return pd.DataFrame(out, columns=["date", "ret", "R"])
starts = [h * 60 for h in range(24)]
grid = [(st, ln, en, sp, tp, ex) for st in starts for ln in (30, 60) for en in ("touch", "close5") for sp in ("0.5xADR", "1xADR", "range")
        for tp in ("none", "2R", "0.5x stop") for ex in (4, 8)]
grid += [(450, 45, "close5", sp, tp, ex) for sp in ("0.5xADR", "1xADR", "range") for tp in ("none", "2R", "0.5x stop") for ex in (4, 8)]
rows = []
ts = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan
for n, g in enumerate(grid):
    t = run(*g); tr, te = t[t.date < "2024-01-01"], t[t.date >= "2024-01-01"]
    rows.append(dict(start=f"{g[0]//60:02d}:{g[0]%60:02d}", length=g[1], entry=g[2], stop=g[3], tp=g[4], exit_h=g[5], trades=len(t),
                     win=(t.ret > 0).mean(), avg_pct=t.ret.mean() * 100, R_train=tr.R.mean(), R_test=te.R.mean(), t_train=ts(tr.R), t_test=ts(te.R),
                     pct_yr_train=tr.ret.sum() * 100 / 3.95, pct_yr_test=te.ret.sum() * 100 / 2.83))
    if n % 200 == 0: print(n, "of", len(grid), flush=True)
r = pd.DataFrame(rows); r.to_csv("btc_orb_all_hours_results.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
cols = ["start", "length", "entry", "stop", "tp", "exit_h", "trades", "win", "avg_pct", "R_train", "R_test", "t_train", "t_test", "pct_yr_train", "pct_yr_test"]
print("\nUSER-STYLE ORB on BTC (07:30-08:15 London, 5m close):"); print(r[r.start == "07:30"][cols].round(3).to_string(index=False))
print("\nTOP 20 by 2020-23 t-stat -> 2024-26:"); print(r.sort_values("t_train", ascending=False).head(20)[cols].round(3).to_string(index=False))
print("\nBy range start hour (London), average over all settings, R per trade train/test:")
print(r.groupby("start")[["R_train", "R_test"]].mean().round(3).T.to_string())
sel = r[r.t_train > 2]; print(f"\nt_train>2: {len(sel)} of {len(r)}; of those test R>0: {(sel.R_test>0).sum()}, test t>2: {(sel.t_test>2).sum()}; all with test R>0: {(r.R_test>0).mean():.2f}")
