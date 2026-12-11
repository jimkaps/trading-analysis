"""Other BTC ideas from the repo, split 2018-22 / 2023-26 (Binance BTCUSDT spot 1-min).
1. Wick catcher (candidate): post-only buy `depth` below the previous 1-min close, sell at market `hold` min after
   the fill, one position at a time. Fees 0.01 % maker + 0.06 % taker. Grid depth x hold, pick on 2018-22.
2. BTC ORB at every UTC hour (rejected): range = first 30/60 min of the hour, stop entries, stop = other side of the
   range (or half way), exit 4 or 8 h after the range. 0.12 % a round trip.
3. BTC IBS (rejected): daily UTC bars, app rule and IBS<0.2 next close, 0.12 % + funding.
4. Bollinger fade 15-min (rejected): close outside BB(20,k) -> fade to the middle band, 1.5 ATR stop, 8-bar limit.
5. Hour of day (rejected): long the 3 best UTC hours chosen on 2018-22.
6. The Strat 2-1-2 on 4h (rejected): break of an inside bar in the direction of the prior bar, stop at the inside bar,
   target 2R, 6-bar limit.
7. Monday range deviation (rejected, Chart Champions): 4h close back inside Monday's range after trading outside it
   -> fade to Monday's midpoint, stop at the deviation extreme, until Sunday."""
import warnings; warnings.filterwarnings("ignore")
import itertools
import numpy as np, pandas as pd
from numba import njit
from btc_lib import m1, bars, atr, run, TAKER, MAKER
from common import row, fmt_row, grid_report, both, by_year, tstat, TRAIN, TEST

lines, rows = [], []
def say(s): lines.append(s); print(s, flush=True)
def rep(name, t, unit="%/trade"):
    r = row(name, t, unit); rows.append(r); say(fmt_row(r)); return r

df = m1()
full = pd.date_range(df.index[0], df.index[-1], freq="1min")
g = df.reindex(full)
O, H, L, C = (g[c].to_numpy(float) for c in ("open", "high", "low", "close"))
T = full

# ---------------- 1. wick catcher ----------------
@njit(cache=True)
def wick(O, L, C, depth, hold):
    n = len(O); ent = []; ex = []; px_e = []; px_x = []
    i = 1
    while i < n - hold - 1:
        pc = C[i - 1]
        if pc == pc and O[i] == O[i]:
            lvl = pc * (1 - depth)
            if O[i] > lvl and L[i] < lvl:
                j = i + hold
                k = j
                while k < n and O[k] != O[k]:
                    k += 1
                if k >= n: break
                ent.append(i); ex.append(k); px_e.append(lvl); px_x.append(O[k])
                i = k + 1
                continue
        i += 1
    return np.array(ent), np.array(ex), np.array(px_e), np.array(px_x)

def wick_trades(depth, hold):
    e, x, pe, pxx = wick(O, L, C, depth / 100, hold)
    if len(e) == 0: return pd.DataFrame({"time": [], "pnl": []})
    return pd.DataFrame({"time": T[e], "pnl": ((pxx / pe - 1) - MAKER - TAKER) * 100})

say("== 1. Wick catcher ==")
tw = wick_trades(1.5, 15)
rep("Wick catcher 1.5% / 15 min (candidate settings)", tw)
say("   fills by year: " + str(tw.groupby(pd.DatetimeIndex(tw.time).year).size().to_dict()))
res = []
for d, h in itertools.product([1.0, 1.5, 2.0, 2.5, 3.0], [5, 15, 30, 60]):
    t = wick_trades(d, h); a, b = both(t)
    res.append(dict(depth=d, hold=h, train_n=a["n"], train_avg=a["avg"], train_t=a["t"], test_n=b["n"], test_avg=b["avg"], test_t=b["t"]))
res = pd.DataFrame(res); res.to_csv("results/btc_wick_grid.csv", index=False)
gg, _ = grid_report(res, ["depth", "hold"], min_n_train=30); say(f"GRID wick: {gg}")

# ---------------- 2. ORB at every hour ----------------
@njit(cache=True)
def orb_hour(O, H, L, C, day0, h, ln, stop_frac, hold_after):
    nd = len(day0); r = np.full(nd, np.nan)
    for d in range(nd):
        a = day0[d] + h * 60; b = a + ln; e = b + hold_after
        if e >= len(O): break
        rh = -1e18; rl = 1e18; ok = 0
        for m in range(a, b):
            if H[m] == H[m]:
                ok += 1; rh = max(rh, H[m]); rl = min(rl, L[m])
        if ok < ln * 0.8 or rh <= rl: continue
        w = rh - rl; side = 0; px = 0.0; m0 = -1
        for m in range(b, e):
            if H[m] != H[m]: continue
            if H[m] >= rh and L[m] <= rl:
                side = 0; m0 = -2; break           # both triggered in one minute: count as a loss below
            if H[m] >= rh: side = 1; px = max(rh, O[m]); m0 = m; break
            if L[m] <= rl: side = -1; px = min(rl, O[m]); m0 = m; break
        if m0 == -2:
            r[d] = -stop_frac * w / rh * 100 - 0.12; continue
        if side == 0: continue
        stop = px - side * stop_frac * w; xp = np.nan
        for m in range(m0, e):
            if H[m] != H[m]: continue
            if (side == 1 and L[m] <= stop) or (side == -1 and H[m] >= stop):
                xp = stop; break
            xp = C[m]
        r[d] = (side * (xp / px - 1)) * 100 - 0.12
    return r

day_idx = np.where((T.hour == 0) & (T.minute == 0))[0]
res = []
for h, ln, sf, ha in itertools.product(range(24), [30, 60], [1.0, 0.5], [240, 480]):
    r = orb_hour(O, H, L, C, day_idx, h, ln, sf, ha)
    t = pd.DataFrame({"time": T[day_idx], "pnl": r}).dropna(); a, b = both(t)
    res.append(dict(hour=h, len=ln, stop=sf, hold=ha, train_n=a["n"], train_avg=a["avg"], train_t=a["t"], test_n=b["n"], test_avg=b["avg"], test_t=b["t"]))
res = pd.DataFrame(res); res.to_csv("results/btc_orb_hours_grid.csv", index=False)
gg, _ = grid_report(res, ["hour", "len", "stop", "hold"], min_n_train=300); say(f"== 2. BTC ORB every hour (192 settings) == {gg}")

# ---------------- 3. BTC IBS ----------------
dly = bars(1440)
ibs = (dly.close - dly.low) / (dly.high - dly.low)
ch = dly.close.diff(); au = ch.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); ad = (-ch).clip(lower=0).ewm(alpha=.5, adjust=False).mean()
rsi = 100 - 100 / (1 + au / ad)
nxt = dly.close.shift(-1) / dly.close - 1
for nm, sig in (("BTC IBS app rule (daily UTC), next close", ((ibs < .3) & (ibs.shift() < .3)) | (ibs < .1) | (rsi < 10)),
                ("BTC IBS<0.2, next close", ibs < .2)):
    t = pd.DataFrame({"time": dly.index[sig], "pnl": ((nxt[sig]) - 0.0012 - 0.0001) * 100}).dropna(); rep(nm, t)

# ---------------- 4. BB fade 15-min ----------------
b15 = bars(15); b15["atr"] = atr(b15)
def bb_fade(k):
    mid = b15.close.rolling(20).mean(); sd = b15.close.rolling(20).std(ddof=0)
    Lg = b15.close < mid - k * sd; Sh = b15.close > mid + k * sd
    sel = np.where((Lg | Sh).to_numpy())[0]; sel = sel[sel > 50]
    d = np.where(Lg.to_numpy()[sel], 1, -1)
    # target = middle band: emulate with a fixed target at the signal-time middle band via a 1.5 ATR stop and 8-bar exit
    t = run(b15, sel, d, 1.5 * b15.atr.to_numpy()[sel], mode=0, max_bars=8, tf_min=15)
    return t.assign(pnl=t.pct)
for k in (2.0, 2.5, 3.0):
    rep(f"BB fade 15-min, k={k} (1.5 ATR stop, 8 bars)", bb_fade(k))

# ---------------- 5. hour of day ----------------
b60 = bars(60); hr = (b60.close / b60.open - 1) * 100 - 0.12
tr = hr[(hr.index >= TRAIN[0]) & (hr.index < TRAIN[1])]; te = hr[hr.index >= TEST[0]]
best = tr.groupby(tr.index.hour).mean().nlargest(3).index.tolist()
x_tr = tr[tr.index.hour.isin(best)]; x_te = te[te.index.hour.isin(best)]
say(f"== 5. Hour of day: best 3 UTC hours on 2018-22 {best}: train {x_tr.mean():.3f}%/h t {tstat(x_tr):.2f} | test {x_te.mean():.3f}%/h t {tstat(x_te):.2f} (0.12 % cost each)")
gx_tr = tr + 0.12; gx_te = te + 0.12
say(f"   gross (no cost): train {gx_tr[gx_tr.index.hour.isin(best)].mean():.3f} test {gx_te[gx_te.index.hour.isin(best)].mean():.3f}")

# ---------------- 6. The Strat 2-1-2 on 4h ----------------
b4 = bars(240)
Hh, Ll, Oo, Cc = b4.high.to_numpy(), b4.low.to_numpy(), b4.open.to_numpy(), b4.close.to_numpy()
out = []
i = 3
while i < len(b4) - 7:
    two_up = Hh[i-2] > Hh[i-3] and Ll[i-2] >= Ll[i-3]; two_dn = Ll[i-2] < Ll[i-3] and Hh[i-2] <= Hh[i-3]
    inside = Hh[i-1] <= Hh[i-2] and Ll[i-1] >= Ll[i-2]
    if inside and (two_up or two_dn):
        side = 1 if two_up else -1
        lvl = Hh[i-1] if side == 1 else Ll[i-1]; stop = Ll[i-1] if side == 1 else Hh[i-1]
        trig = Hh[i] >= lvl if side == 1 else Ll[i] <= lvl
        if trig and abs(lvl - stop) > 0:
            e = max(lvl, Oo[i]) if side == 1 else min(lvl, Oo[i]); risk = abs(e - stop); tgt = e + side * 2 * risk; xp = None
            for j in range(i, i + 6):
                if (side == 1 and Ll[j] <= stop) or (side == -1 and Hh[j] >= stop): xp = stop; break
                if (side == 1 and Hh[j] >= tgt) or (side == -1 and Ll[j] <= tgt): xp = tgt; break
            if xp is None: xp = Cc[i + 5]; j = i + 5
            out.append((b4.index[i], (side * (xp / e - 1) - 0.0012) * 100)); i = j + 1; continue
    i += 1
rep("The Strat 2-1-2 on BTC 4h (2R target)", pd.DataFrame(out, columns=["time", "pnl"]))

# ---------------- 7. Monday range deviation ----------------
out = []
wk = b4.index.to_period("W-SUN")
for w, grp in b4.groupby(wk):
    mon = grp[grp.index.dayofweek == 0]
    if len(mon) < 6: continue
    mh, ml = mon.high.max(), mon.low.min(); mid = (mh + ml) / 2
    rest = grp[grp.index.dayofweek > 0]; pos = 0
    for k in range(len(rest) - 1):
        r_ = rest.iloc[k]
        if pos == 0:
            if r_.high > mh and r_.close < mh:
                pos = -1; e = rest.iloc[k + 1].open; stop = r_.high; tgt = mid
            elif r_.low < ml and r_.close > ml:
                pos = 1; e = rest.iloc[k + 1].open; stop = r_.low; tgt = mid
            if pos != 0 and ((pos == 1 and e >= tgt) or (pos == -1 and e <= tgt)): pos = 0; continue
            if pos != 0: t0 = rest.index[k + 1]; continue
        else:
            nb = rest.iloc[k]
            if (pos == 1 and nb.low <= stop) or (pos == -1 and nb.high >= stop): xp = stop
            elif (pos == 1 and nb.high >= tgt) or (pos == -1 and nb.low <= tgt): xp = tgt
            else: continue
            out.append((t0, (pos * (xp / e - 1) - 0.0012) * 100)); break
    else:
        pass
    if pos != 0 and (not out or out[-1][0] != t0):
        out.append((t0, (pos * (rest.close.iloc[-1] / e - 1) - 0.0012) * 100))
rep("Monday range deviation -> Monday mid (BTC 4h)", pd.DataFrame(out, columns=["time", "pnl"]))
pd.DataFrame(rows).to_csv("results/btc_other_summary.csv", index=False)
open("results/btc_other_out.txt", "w").write("\n".join(lines) + "\n")
