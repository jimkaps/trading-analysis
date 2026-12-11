"""Parameter grids for VWAP rules and the 80 % rule, split 2018-22 / 2023-26 (definitions as in vwap_mp.py).
  V1 side of VWAP at a check time (every 15 min 10:00-15:00 NY; BTC every hour 01:00-20:00 UTC) -> exit after 30 / 60 / 120 min or the close
  V2 band fade / V3 band breakout: k 1.0-3.5 step 0.25 x start time (10:00 / 10:30 / 11:00 / 12:00; BTC 02/04/06/08 UTC)
  V4 VWAP pullback: share of minutes above VWAP {60,70,80,90 %} x trend window end (10:00/10:30/11:00; BTC 02/04/08 UTC)
     x stop {0.05,0.1,0.15,0.2,0.3} ADR x target {1,1.5,2,3} R
  80 % rule (NQ, ES, gold): value area {60,70,80 %} x trigger {touch, 1x30, 2x30 closes inside} x deadline {1 h, 2.5 h, close-1 h}
     x target {far edge, POC} x stop {extreme, half VA}
Grid luck: VWAP rules -> the whole grid re-scored with a random side each day (20 draws, same draw for every setting) ->
best training t by chance. 80 % rule -> the whole grid re-run on fake value areas (3 draws)."""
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


@njit(cache=True)
def v_pullback2(H, L, C, vw, WS, T1, WE, sd_pts, thr, R):
    n = H.shape[0]; out = np.full(n, np.nan); ent = np.full(n, np.nan)
    for d in range(n):
        above = 0; tot = 0
        for m in range(WS, T1):
            if C[d, m] == C[d, m]:
                tot += 1
                if C[d, m] > vw[d, m]: above += 1
        if tot < 20 or not (sd_pts[d] > 0): continue
        cT = C[d, T1 - 1]
        if above >= thr * tot and cT > vw[d, T1 - 1]: side = 1
        elif above <= (1 - thr) * tot and cT < vw[d, T1 - 1]: side = -1
        else: continue
        for m in range(T1, WE):
            if H[d, m] != H[d, m]: continue
            lv = vw[d, m - 1]
            if L[d, m] <= lv <= H[d, m]:
                e = lv; stop = e - side * sd_pts[d]; tgt = e + side * R * sd_pts[d]; x = np.nan; last = e
                for j in range(m, WE):
                    if H[d, j] != H[d, j]: continue
                    last = C[d, j]
                    if (side == 1 and L[d, j] <= stop) or (side == -1 and H[d, j] >= stop): x = stop; break
                    if j > m and ((side == 1 and H[d, j] >= tgt) or (side == -1 and L[d, j] <= tgt)): x = tgt; break
                if x != x: x = last
                out[d] = side * (x - e); ent[d] = e
                break
    return out, ent

RS = np.random.default_rng(42).choice([-1.0, 1.0], (20, nd))
G = []   # (family, params, ix, gross %, cost %)
def addg(fam, prm, ix, gross, cst): G.append((fam, prm, ix, gross, cst))
vw, sd = vwap_arrays(V if mk == "btc" else V)
close_px = np.array([lastv(C[d, WE - 5:WE]) for d in range(nd)])
CHK = list(range(60, 1201, 60)) if mk == "btc" else list(range(600, 901, 15))
HOLD = [30, 60, 120, None]
for (i, t), (j, hd) in itertools.product(enumerate(CHK), enumerate(HOLD)):
    side = np.sign(C[:, t - 1] - vw[:, t - 1]); e = C[:, t - 1]
    if hd is None: x = close_px
    else:
        te = min(t - 1 + hd, WE - 1); x = np.array([lastv(C[d, max(t, te - 5):te + 1]) for d in range(nd)])
    addg("V1 side of VWAP", dict(check=f"{t//60:02d}:{t%60:02d}", hold=hd or "close"), (i, j), side * (x - e) / e * 100, cost_pct(e))
STARTS = [120, 240, 360, 480] if mk == "btc" else [600, 630, 660, 720]
KS = list(np.arange(1.0, 3.51, 0.25))
for (i, k), (j, t0), mode in itertools.product(enumerate(KS), enumerate(STARTS), (0, 1)):
    pts, e = v_fade_break(H, L, C, vw, sd, t0, WE, k, mode)
    addg("V2 band fade" if mode == 0 else "V3 band breakout", dict(k=k, start=f"{t0//60:02d}:{t0%60:02d}"), (i, j), pts / e * 100, cost_pct(e))
T1S = [120, 240, 480] if mk == "btc" else [600, 630, 660]
for (a, thr), (b_, t1), (c_, s), (d_, R) in itertools.product(enumerate([0.6, 0.7, 0.8, 0.9]), enumerate(T1S), enumerate([0.05, 0.1, 0.15, 0.2, 0.3]), enumerate([1, 1.5, 2, 3])):
    pts, e = v_pullback2(H, L, C, vw, WS, t1, WE, s * ADR, thr, R)
    addg("V4 VWAP pullback", dict(thr=thr, window_end=f"{t1//60:02d}:{t1%60:02d}", stop=s, R=R), (a, b_, c_, d_), pts / e * 100, cost_pct(e))

def tsplit(p):
    tr, te = split(p); return len(tr), tr.mean(), tstat(tr), len(te), te.mean(), tstat(te)
out = []
for fam, prm, ix, g, cst in G:
    n1, a1, t1, n2, a2, t2 = tsplit(g - cst)
    tr_m = (days >= TRAIN[0]) & (days < TRAIN[1]) & ~np.isnan(g)
    nulls = []
    for rs in RS:
        x = (rs * g - cst)[tr_m]; nulls.append(x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan)
    out.append(dict(mkt=mk, family=fam, params=str(prm), ix=ix, train_n=n1, train_avg=a1, train_t=t1, test_n=n2, test_avg=a2, test_t=t2,
                    null_train=",".join(f"{v:.3f}" for v in nulls)))
pd.DataFrame(out).to_csv(f"results/grid_vwap_{mk}.csv", index=False)
print(mk, "vwap grid", len(out), flush=True)

if mk != "btc":
    S, E = (570, 960) if mk in ("nq", "es") else (500, 810)
    def tpo_va(d, pct):
        hs, ls = [], []
        for a in range(S, E, 30):
            h = H[d, a:a + 30]
            if np.all(np.isnan(h)): continue
            hs.append(np.nanmax(h)); ls.append(np.nanmin(L[d, a:a + 30]))
        if len(hs) < 6: return None
        hs, ls = np.array(hs), np.array(ls); ref = lastv(C[d, S:E]); step = ref * 0.0005
        b0 = np.floor(ls.min() / step); b1 = np.ceil(hs.max() / step); nb = int(b1 - b0) + 1
        cnt = np.zeros(nb)
        for h, l in zip(hs, ls): cnt[int(np.floor(l / step) - b0):int(np.ceil(h / step) - b0) + 1] += 1
        poc = int(np.argmax(cnt)); lo_i = hi_i = poc; tot = cnt[poc]
        while tot < pct * cnt.sum():
            up = cnt[hi_i + 1] if hi_i + 1 < nb else -1; dn = cnt[lo_i - 1] if lo_i > 0 else -1
            if up >= dn: hi_i += 1; tot += up
            else: lo_i -= 1; tot += dn
        return (b0 + lo_i) * step, (b0 + hi_i + 1) * step, (b0 + poc + 0.5) * step, ref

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
                    if (side == 1 and H[d, m] >= edge) or (side == -1 and L[d, m] <= edge): entry = (m, edge); break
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

    PCTS = [0.6, 0.7, 0.8]; TRIG = ["touch", "1x30", "2x30"]; DL = [S + 60, S + 150, E - 60]; TGT = ["far", "poc"]; STP = ["extreme", "half"]
    rows80 = []
    for (pi, pct) in enumerate(PCTS):
        VA = [tpo_va(d, pct) for d in range(nd)]
        valid = [i for i in range(nd) if VA[i] is not None]
        prevVA = {b_: VA[a_] for a_, b_ in zip(valid[:-1], valid[1:])}
        maps = [("real", prevVA)]
        for s in range(3):
            rng = np.random.default_rng(s); fmap = {}
            for d, va in prevVA.items():
                j = valid[rng.integers(len(valid))]; v2 = VA[j]; sc = va[3] / v2[3]; sh_ = va[3] - v2[3] * sc
                fmap[d] = (v2[0] * sc + sh_, v2[1] * sc + sh_, v2[2] * sc + sh_, va[3])
            maps.append((f"fake{s}", fmap))
        for run_, vmap in maps:
            for (a, tr_), (b_, dl), (c_, tg), (d_, sp) in itertools.product(enumerate(TRIG), enumerate(DL), enumerate(TGT), enumerate(STP)):
                n1, a1, t1, n2, a2, t2 = tsplit(mp80(tr_, dl, tg, sp, vmap))
                rows80.append(dict(mkt=mk, run=run_, va=pct, trig=tr_, deadline=["1h", "2.5h", "close-1h"][b_], target=tg, stop=sp,
                                   ix=(pi, a, b_, c_, d_), train_n=n1, train_avg=a1, train_t=t1, test_n=n2, test_avg=a2, test_t=t2))
        print(mk, "80% va", pct, flush=True)
    pd.DataFrame(rows80).to_csv(f"results/grid_80_{mk}.csv", index=False)
print(mk, "done")
