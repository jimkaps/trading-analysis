"""Opening range breakout family on NQ (Nasdaq-100 1-min), ES and gold, split 2018-22 / 2023-26.
import warnings; warnings.filterwarnings("ignore")
1. Fixed presets as written in the repo: E, D, C, A (user's original), user's London ORB, NY preset.
2. Random direction at the same entry time and stop (luck benchmark for E).
3. A 630-setting grid; pick on 2018-22 only, read 2023-26.
Units: $ per trade on 1 MNQ (2018 NQ ~ 6,500 vs 2026 ~ 25,000, so also % of price per trade)."""
import itertools, sys
import numpy as np, pandas as pd
from nq_lib import load, matrices, adr, orb, trades, lon_min
from common import row, fmt_row, grid_report, both, by_year, split, TRAIN, TEST

rows, lines = [], []
def say(s): lines.append(s); print(s, flush=True)

def rep(name, t, unit="$/trade 1 MNQ", col="usd", note=""):
    r = row(name, t.assign(pnl=t[col]), unit, note=note); rows.append(r); say(fmt_row(r, 1 if col == "usd" else 3))
    return r

MK = {}
for mk in ("nq", "es", "xau"):
    try:
        MK[mk] = matrices(load(mk))
    except FileNotFoundError:
        print("missing", mk)

def run_orb(mk, start, end, exit_ny=None, exit_lon=None, sl_adr=None, sl_pct=None, sl_pts=None, tp_pct=None,
            tp_pts=None, tp_adr=None, tp_R=None, close5=0, anchor="lon"):
    days, O, H, L, C, lon0 = MK[mk]
    n = len(days)
    if anchor == "lon":
        rs, re_ = lon_min(lon0, start), lon_min(lon0, end)
    else:
        rs = np.full(n, start // 100 * 60 + start % 100); re_ = np.full(n, end // 100 * 60 + end % 100)
    ex = (np.full(n, exit_ny // 100 * 60 + exit_ny % 100) if exit_ny else lon_min(lon0, exit_lon))
    a = adr(days, H, L)
    ref = np.nanmean(np.where(np.arange(1440)[None, :] < 9 * 60, C, np.nan), axis=1)  # pre-range price proxy
    sl = (sl_adr * a if sl_adr is not None else sl_pct / 100 * ref if sl_pct is not None else np.full(n, float(sl_pts)))
    if tp_R is not None: tp = tp_R * sl
    elif tp_adr is not None: tp = tp_adr * a
    elif tp_pct is not None: tp = tp_pct / 100 * ref
    elif tp_pts is not None: tp = np.full(n, float(tp_pts))
    else: tp = np.full(n, np.nan)
    wk = days.dayofweek.to_numpy() < 5
    sl = np.where(wk, sl, np.nan)
    return trades(days, orb(O, H, L, C, rs.astype(np.int64), re_.astype(np.int64), ex.astype(np.int64),
                            sl.astype(float), tp.astype(float), close5)), a

# ---------------- 1. presets ----------------
tE, a_nq = run_orb("nq", 730, 830, exit_ny=1555, sl_adr=1.0)
rep("ORB E (07:30-08:30 London, 1xADR stop, no TP, 15:55 NY)", tE)
rep("ORB E in % of price", tE, "%/trade", "pct")
say("ORB E $ by year: " + str(by_year(tE.assign(pnl=tE.usd)).round(0).to_dict()))
rep("ORB D (as E, stop 1% of price)", run_orb("nq", 730, 830, exit_ny=1555, sl_pct=1.0)[0])
rep("ORB C (15:00-15:30 London, +/-1%, exit 18:30 London)", run_orb("nq", 1500, 1530, exit_lon=1830, sl_pct=1.0, tp_pct=1.0)[0])
rep("ORB A user original (07:30-08:20, TP 205 / SL 211 pts, exit 16:00 London)",
    run_orb("nq", 730, 820, exit_lon=1600, sl_pts=211, tp_pts=205)[0])
rep("User London ORB (07:30-08:15, 5-min close entry, SL 411 / TP 205, 15:55 NY)",
    run_orb("nq", 730, 815, exit_ny=1555, sl_pts=411, tp_pts=205, close5=1)[0])
rep("NY preset (10:00-10:30 NY, TP 0.5 / SL 0.2 ADR, 15:55)",
    run_orb("nq", 1000, 1030, exit_ny=1555, sl_adr=0.2, tp_adr=0.5, anchor="ny")[0])
if "es" in MK:
    t = run_orb("es", 730, 830, exit_ny=1555, sl_adr=1.0)[0]
    rep("ES ORB E, % of price", t, "%/trade", "pct")
if "xau" in MK:
    t = run_orb("xau", 730, 830, exit_ny=1555, sl_adr=1.0)[0]
    t["pct"] = (t.pts + 1.0 - 0.4) / t.entry * 100     # gold: 0.4 $/oz round-trip slippage instead of 1 NQ point
    rep("Gold ORB E, % of price", t, "%/trade", "pct")

# ---------------- 2. random direction, same entry minute / level / stop (E) ----------------
days, O, H, L, C, lon0 = MK["nq"]
rr = []
for s in range(50):
    rng = np.random.default_rng(s)
    flip = rng.choice([-1, 1], size=len(tE))
    # replay each E trade with a random side: entry at the same level, stop 1xADR away, flat 15:55
    out = []
    a_map = pd.Series(a_nq, index=days)
    for (tm, e, f) in zip(tE.time, tE.entry, flip):
        d = days.get_loc(tm)
        side = f
        stop = e - side * a_map.iloc[d]
        # minutes from the original entry minute
        rs = lon_min(lon0[d:d+1], 830)[0]
        seg_h, seg_l, seg_c = H[d, rs:955], L[d, rs:955], C[d, rs:955]
        # find original entry minute = first touch of e
        idx = np.where((seg_h >= e) & (seg_l <= e))[0]
        i0 = idx[0] if len(idx) else 0
        px = np.nan
        for j in range(i0, len(seg_h)):
            if np.isnan(seg_h[j]): continue
            if (side == 1 and seg_l[j] <= stop) or (side == -1 and seg_h[j] >= stop):
                px = stop; break
        if np.isnan(px):
            cc = seg_c[~np.isnan(seg_c)]; px = cc[-1] if len(cc) else e
        out.append(side * (px - e) - 1.0)
    pts = np.array(out)
    t = pd.DataFrame({"time": tE.time.values, "pnl": pts * 2 - 1.24})
    a_, b_ = both(t)
    rr.append((a_["avg"], b_["avg"]))
rr = np.array(rr)
say(f"RANDOM side at E's entry (50 seeds): train avg ${rr[:,0].mean():.1f} (95th {np.percentile(rr[:,0],95):.1f}), "
    f"test avg ${rr[:,1].mean():.1f} (95th {np.percentile(rr[:,1],95):.1f}) vs E train ${both(tE.assign(pnl=tE.usd))[0]['avg']:.1f} "
    f"test ${both(tE.assign(pnl=tE.usd))[1]['avg']:.1f}")

# ---------------- 3. grid ----------------
res = []
starts = [("lon", 700), ("lon", 730), ("lon", 800), ("lon", 830), ("lon", 900), ("ny", 930), ("ny", 1000)]
for (anc, st), ln, sla, tpr, exn in itertools.product(starts, [15, 30, 60], [0.25, 0.5, 0.75, 1.0, 1.5],
                                                       [None, 1.0, 2.0], [1555, 1130]):
    h, m = divmod(st, 100); m2 = h * 60 + m + ln; en = (m2 // 60) * 100 + m2 % 60
    if anc == "ny" and exn == 1130 and st == 1000 and ln == 60:
        pass
    t, _ = run_orb("nq", st, en, exit_ny=exn, sl_adr=sla, tp_R=tpr, anchor=anc)
    t = t.assign(pnl=t.pct)
    a_, b_ = both(t)
    res.append(dict(anchor=anc, start=st, len=ln, sl_adr=sla, tp_R=tpr if tpr else 0, exit=exn,
                    train_n=a_["n"], train_avg=a_["avg"], train_t=a_["t"], test_n=b_["n"], test_avg=b_["avg"], test_t=b_["t"]))
res = pd.DataFrame(res); res.to_csv("results/nq_orb_grid.csv", index=False)
g, ok = grid_report(res, ["anchor", "start", "len", "sl_adr", "tp_R", "exit"], min_n_train=200)
say(f"GRID NQ ORB (630 settings, % per trade): {g}")
e_row = res[(res.anchor == "lon") & (res.start == 730) & (res.len == 60) & (res.sl_adr == 1.0) & (res.tp_R == 0) & (res.exit == 1555)]
say("E inside the grid: train rank %d of %d, test rank %d" % (
    (ok.train_t > e_row.train_t.iloc[0]).sum() + 1, len(ok), (ok.test_t > e_row.test_t.iloc[0]).sum() + 1))
nb = res[(res.anchor == "lon") & res.start.isin([700, 730, 800]) & res.len.isin([30, 60]) & res.sl_adr.isin([0.75, 1.0, 1.5]) & (res.exit == 1555)]
say(f"E neighbourhood ({len(nb)} settings): train avg>0 {(nb.train_avg>0).mean()*100:.0f}%, test avg>0 {(nb.test_avg>0).mean()*100:.0f}%, "
    f"median t train {nb.train_t.median():.2f} test {nb.test_t.median():.2f}")
pd.DataFrame(rows).to_csv("results/nq_orb_summary.csv", index=False)
tE.to_csv("results/nq_orbE_trades.csv", index=False)
open("results/nq_orb_out.txt", "w").write("\n".join(lines) + "\n")
