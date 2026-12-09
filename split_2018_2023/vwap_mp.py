"""VWAP strategies and the 80 % rule (Market Profile), split 2018-22 / 2023-26.
VWAP: NQ / ES session VWAP from 09:30 (index data has no volume: each minute is weighted by QQQ's average
5-min volume profile, Yahoo, last 60 days -> 'profile VWAP'; plain TWAP also shown), BTC from 00:00 UTC with real
Binance volume. Typical price (H+L+C)/3. Bands = VWAP +/- k x volume-weighted sd of price around VWAP.
  V1 side of VWAP at a check time -> hold to the close (no stop)
  V2 band fade: first |z| > k after the first 30 min (BTC 2 h) -> fade, exit when price crosses VWAP, stop at z = k+1
     (or 1 sd beyond the entry when price is already past z = k+1; fixed 9 Dec 2026, see grid-search findings)
  V3 band breakout: same trigger, trade with it, stop at VWAP
  V4 VWAP pullback: price above (below) VWAP >= 80 % of minutes in the first hour (BTC 4 h) and at its end ->
     first touch of VWAP after it -> long (short), stop s x ADR, target 2R or the close
  V5 5-min close VWAP cross, flip, flat at the close
80 % rule: prior regular session TPO profile (30-min periods, bins 0.05 % of price, 70 % value area); today opens
outside the VA and comes back in -> trade to the far side. Trigger touch / 1 / 2 thirty-minute closes inside;
deadline 12:00 or 1 h before the close; target far edge or POC; stop at today's extreme outside the VA or 0.5 VA width.
Luck: the same grid on fake value areas (another random day's VA shape, re-centred on yesterday's close).
Costs a round trip: NQ 1.62 pt, ES 0.5 pt, gold 0.5 $, BTC 0.12 %. Result: % a trade."""
import warnings; warnings.filterwarnings("ignore")
import itertools, sys
import numpy as np, pandas as pd
from numba import njit
from nq_lib import matrices
from levels import matrices_utc
from common import TRAIN, TEST, tstat

mk = sys.argv[1]
COST = {"nq": 1.62, "es": 0.5, "xau": 0.5}
if mk == "btc":
    df = pd.read_parquet("data/btc_1m.parquet")
    days, O, H, L, C = matrices_utc(df)
    V = np.full(O.shape, np.nan); dd = df.index.normalize().tz_localize(None)
    di = np.searchsorted(days.values, dd.values); V[di, (df.index.hour * 60 + df.index.minute).to_numpy()] = df.volume.to_numpy()
    WS, WE, T0, T1 = 0, 1435, 120, 240
    checks = [120, 240, 480, 720, 960]
else:
    days, O, H, L, C, _ = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    prof = pd.read_csv("data/qqq_5m_volume_profile.csv", index_col=0).iloc[:, 0]
    w = np.zeros(1440)
    for m5, v in prof.items(): w[int(m5):int(m5) + 5] = v / 5
    V = np.where(np.isnan(C), np.nan, w[None, :])
    WS, WE, T0, T1 = 570, 955, 600, 630
    checks = [600, 630, 660, 720, 840]
keep = days >= "2017-06-01"; days, O, H, L, C, V = days[keep], O[keep], H[keep], L[keep], C[keep], V[keep]
nd = len(days)

def cost_pct(e): return 0.12 if mk == "btc" else COST[mk] / e * 100

def daily_range():
    hi = np.nanmax(H[:, WS:WE], axis=1); lo = np.nanmin(L[:, WS:WE], axis=1)
    return pd.Series(hi - lo).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
ADR = daily_range()

def vwap_arrays(weights):
    tp = (H + L + C) / 3
    wv = np.where(np.isnan(tp), 0, weights); wv = np.nan_to_num(wv)
    wv[:, :WS] = 0; wv[:, WE:] = 0
    cw = np.cumsum(wv, axis=1); cwp = np.cumsum(wv * np.nan_to_num(tp), axis=1)
    vw = np.where(cw > 0, cwp / np.where(cw > 0, cw, 1), np.nan)
    cwp2 = np.cumsum(wv * np.nan_to_num(tp) ** 2, axis=1)
    var = np.where(cw > 0, cwp2 / np.where(cw > 0, cw, 1) - vw ** 2, np.nan)
    return vw, np.sqrt(np.clip(var, 0, None))

def split(p):
    s = pd.Series(p, index=days); return s[(s.index >= TRAIN[0]) & (s.index < TRAIN[1])].dropna(), s[s.index >= TEST[0]].dropna()

rows = []
def add(name, p, family):
    tr, te = split(p)
    rows.append(dict(mkt=mk, family=family, rule=name, train_n=len(tr), train_avg=tr.mean(), train_t=tstat(tr),
                     test_n=len(te), test_avg=te.mean(), test_t=tstat(te)))

def lastv(a):
    a = a[~np.isnan(a)]; return a[-1] if len(a) else np.nan

@njit(cache=True)
def v_fade_break(H, L, C, vw, sd, T0, WE, k, mode):
    n = H.shape[0]; out = np.full(n, np.nan); ent = np.full(n, np.nan)
    for d in range(n):
        for m in range(T0, WE):
            c = C[d, m]
            if c != c or not (sd[d, m] > 0): continue
            z = (c - vw[d, m]) / sd[d, m]
            if abs(z) > k:
                side = (-1 if z > 0 else 1) if mode == 0 else (1 if z > 0 else -1)
                e = c; stop = vw[d, m] + np.sign(z) * (k + 1) * sd[d, m] if mode == 0 else vw[d, m]
                if mode == 0 and np.abs(z) >= k + 1:      # already past z = k+1: stop 1 sd beyond the entry (was a wrong-side stop = phantom win)
                    stop = e + np.sign(z) * sd[d, m]
                x = np.nan; last = e
                for j in range(m + 1, WE):
                    if H[d, j] != H[d, j]: continue
                    last = C[d, j]
                    if (side == 1 and L[d, j] <= stop) or (side == -1 and H[d, j] >= stop):
                        x = stop; break
                    if mode == 0 and ((side == 1 and H[d, j] >= vw[d, j - 1]) or (side == -1 and L[d, j] <= vw[d, j - 1])):
                        x = vw[d, j - 1]; break
                if x != x: x = last
                out[d] = side * (x - e); ent[d] = e
                break
    return out, ent

@njit(cache=True)
def v_pullback(H, L, C, vw, WS, T1, WE, sd_pts, fake_off):
    n = H.shape[0]; out = np.full(n, np.nan); ent = np.full(n, np.nan)
    for d in range(n):
        above = 0; tot = 0
        for m in range(WS, T1):
            if C[d, m] == C[d, m]:
                tot += 1
                if C[d, m] > vw[d, m] + fake_off[d]: above += 1
        if tot < 20 or not (sd_pts[d] > 0): continue
        cT = C[d, T1 - 1]
        if above >= 0.8 * tot and cT > vw[d, T1 - 1] + fake_off[d]: side = 1
        elif above <= 0.2 * tot and cT < vw[d, T1 - 1] + fake_off[d]: side = -1
        else: continue
        for m in range(T1, WE):
            if H[d, m] != H[d, m]: continue
            lv = vw[d, m - 1] + fake_off[d]
            if L[d, m] <= lv <= H[d, m]:
                e = lv; stop = e - side * sd_pts[d]; tgt = e + side * 2 * sd_pts[d]; x = np.nan; last = e
                for j in range(m, WE):
                    if H[d, j] != H[d, j]: continue
                    last = C[d, j]
                    if (side == 1 and L[d, j] <= stop) or (side == -1 and H[d, j] >= stop): x = stop; break
                    if j > m and ((side == 1 and H[d, j] >= tgt) or (side == -1 and L[d, j] <= tgt)): x = tgt; break
                if x != x: x = last
                out[d] = side * (x - e); ent[d] = e
                break
    return out, ent

for wname, weights in (("VWAP", V), ("TWAP", np.where(np.isnan(C), np.nan, 1.0))):
    if mk != "btc" and wname == "VWAP": wname = "profile VWAP"
    vw, sd = vwap_arrays(weights)
    close_px = np.array([lastv(C[d, WE - 5:WE]) for d in range(nd)])
    for t in checks:
        side = np.sign(C[:, t - 1] - vw[:, t - 1]); e = C[:, t - 1]
        add(f"V1 {wname}: side at minute {t//60:02d}:{t%60:02d} -> close", (side * (close_px - e)) / e * 100 - cost_pct(e), "V1 side of VWAP")
    for k in (1.5, 2.0, 2.5, 3.0):
        for mode, nm in ((0, "V2 band fade"), (1, "V3 band breakout")):
            pts, e = v_fade_break(H, L, C, vw, sd, T0, WE, k, mode)
            add(f"{nm} {wname} k={k}", pts / e * 100 - cost_pct(e), nm)
    for s in (0.1, 0.2):
        pts, e = v_pullback(H, L, C, vw, WS, T1, WE, s * ADR, np.zeros(nd))
        add(f"V4 pullback {wname} stop {s} ADR", pts / e * 100 - cost_pct(e), "V4 VWAP pullback")
        if wname != "TWAP":
            fk = []
            for sd_ in range(10):
                r = np.random.default_rng(sd_); off = r.uniform(0.1, 0.3, nd) * r.choice([-1, 1], nd) * ADR
                pts2, e2 = v_pullback(H, L, C, vw, WS, T1, WE, s * ADR, off)
                tr, te = split(pts2 / e2 * 100 - cost_pct(e2)); fk.append((tr.mean(), te.mean()))
            fk = np.array(fk)
            rows.append(dict(mkt=mk, family="V4 fake-VWAP control", rule=f"V4 shifted VWAP stop {s}", train_avg=fk[:, 0].mean(),
                             test_avg=fk[:, 1].mean(), test_t=np.percentile(fk[:, 1], 95)))
    # V5 cross flip
    p5 = np.full(nd, np.nan)
    for d in range(nd):
        pos = 0; e = 0.0; acc = 0.0; ntr = 0
        for m in range(T0 + 4, WE - 5, 5):
            c = C[d, m]
            if c != c or vw[d, m] != vw[d, m]: continue
            want = 1 if c > vw[d, m] else -1
            if want != pos:
                if pos != 0: acc += pos * (c - e) / e * 100 - cost_pct(e); ntr += 1
                pos = want; e = c
        if pos != 0:
            x = lastv(C[d, WE - 5:WE]); acc += pos * (x - e) / e * 100 - cost_pct(e); ntr += 1
        if ntr: p5[d] = acc
    add(f"V5 {wname} 5-min cross flip (per day)", p5, "V5 VWAP cross")

# ---------------- 80 % rule ----------------
if mk != "btc":
    S, E = (570, 960) if mk in ("nq", "es") else (500, 810)
    def tpo_va(d, rng_shift=None):
        hs, ls = [], []
        for a in range(S, E, 30):
            h = H[d, a:a + 30]
            if np.all(np.isnan(h)): continue
            hs.append(np.nanmax(h)); ls.append(np.nanmin(L[d, a:a + 30]))
        if len(hs) < 6: return None
        hs, ls = np.array(hs), np.array(ls); ref = lastv(C[d, S:E]); step = ref * 0.0005
        b0 = np.floor(ls.min() / step); b1 = np.ceil(hs.max() / step); nb = int(b1 - b0) + 1
        cnt = np.zeros(nb)
        for h, l in zip(hs, ls):
            cnt[int(np.floor(l / step) - b0):int(np.ceil(h / step) - b0) + 1] += 1
        poc = int(np.argmax(cnt)); lo_i = hi_i = poc; tot = cnt[poc]
        while tot < 0.7 * cnt.sum():
            up = cnt[hi_i + 1] if hi_i + 1 < nb else -1; dn = cnt[lo_i - 1] if lo_i > 0 else -1
            if up >= dn: hi_i += 1; tot += up
            else: lo_i -= 1; tot += dn
        return (b0 + lo_i) * step, (b0 + hi_i + 1) * step, (b0 + poc + 0.5) * step, ref
    VA = [tpo_va(d) for d in range(nd)]
    valid = [i for i in range(nd) if VA[i] is not None]
    prevVA = {}
    for a_, b_ in zip(valid[:-1], valid[1:]): prevVA[b_] = VA[a_]

    def mp80(trig, deadline, target, stop, vamap):
        out = np.full(nd, np.nan)
        for d, va in vamap.items():
            val, vah, poc, ref = va
            o = O[d, S] if O[d, S] == O[d, S] else np.nan
            if o != o or val <= o <= vah: continue
            side = 1 if o < val else -1; edge = val if side == 1 else vah; far = vah if side == 1 else val
            ext = o; dl = deadline; entry = None
            if trig == "touch":
                for m in range(S, dl):
                    if H[d, m] != H[d, m]: continue
                    ext = min(ext, L[d, m]) if side == 1 else max(ext, H[d, m])
                    if (side == 1 and H[d, m] >= edge) or (side == -1 and L[d, m] <= edge):
                        entry = (m, edge); break
            else:
                need = 1 if trig == "1x30" else 2; ins = 0
                for a in range(S, dl, 30):
                    seg = C[d, a:a + 30]
                    if np.all(np.isnan(seg)): continue
                    ext = min(ext, np.nanmin(L[d, a:a + 30])) if side == 1 else max(ext, np.nanmax(H[d, a:a + 30]))
                    c = lastv(seg); ins = ins + 1 if val < c < vah else 0
                    if ins >= need: entry = (a + 30, c); break
            if entry is None: continue
            m0, e = entry
            tgt = far if target == "far" else poc
            if (side == 1 and tgt <= e) or (side == -1 and tgt >= e): continue
            stp = ext if stop == "extreme" else edge - side * 0.5 * (vah - val)
            if (side == 1 and stp >= e) or (side == -1 and stp <= e): stp = e - side * 0.5 * (vah - val)
            x = np.nan; last = e
            for m in range(m0, E - 5):
                if H[d, m] != H[d, m]: continue
                last = C[d, m]
                if (side == 1 and L[d, m] <= stp) or (side == -1 and H[d, m] >= stp): x = stp; break
                if m > m0 and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)): x = tgt; break
            if x != x: x = last
            out[d] = (side * (x - e) - COST[mk]) / e * 100
        return out
    grid = list(itertools.product(["touch", "1x30", "2x30"], [S + 150, E - 60], ["far", "poc"], ["extreme", "half"]))
    real = []
    for g in grid:
        add(f"80% rule trig={g[0]} deadline={'2.5h' if g[1]==S+150 else 'close-1h'} tgt={g[2]} stop={g[3]}", mp80(*g, prevVA), "80% rule")
    # fake value areas: another random valid day's VA shape, re-centred on yesterday's close
    sub = [r for r in rows if r["family"] == "80% rule"]
    pick_i = int(np.nanargmax([r["train_t"] if r["train_n"] >= 40 else -9 for r in sub]))
    fk = []
    for s in range(5):
        rng = np.random.default_rng(s); fmap = {}
        for d, va in prevVA.items():
            j = valid[rng.integers(len(valid))]; v2 = VA[j]; sc = va[3] / v2[3]
            sh = va[3] - v2[3] * sc
            fmap[d] = (v2[0] * sc + sh, v2[1] * sc + sh, v2[2] * sc + sh, va[3])
        tr, te = split(mp80(*grid[pick_i], fmap)); fk.append((tr.mean(), te.mean(), tstat(tr), tstat(te)))
    fk = np.array(fk)
    rows.append(dict(mkt=mk, family="80% fake-VA control", rule="training pick on fake VAs", train_avg=fk[:, 0].mean(), train_t=fk[:, 2].mean(),
                     test_avg=fk[:, 1].mean(), test_t=fk[:, 3].mean()))
pd.DataFrame(rows).to_csv(f"results/vwap_mp_{mk}.csv", index=False)
print(mk, "done")
