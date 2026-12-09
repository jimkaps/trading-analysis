"""Non-ORB intraday strategies under funded-account rules (Lucid Flex 50K, MFFU Builder 50K), re-buying every failed
evaluation and blown account. Split: train 2018-22, unseen 2023-26. Rules fixed in earlier work (not re-tuned here):
  A. NQ noise-band momentum (nq_day.py rule 3; published intraday momentum): band = RTH open x (1 +/- 14-day mean
     |move from open| at that minute); every 30 min 10:00-15:30 go long above / short below / flat inside; exit 15:55.
  B. ES pivot R1 breakout (levels.py ES pick, beat fake levels): R1 = 2P - prior RTH low; open below R1 -> buy the
     first touch; stop 0.25 x ADR, target 0.5 x ADR, exit 15:55.
  C. NQ prior-week-high breakout (levels.py NQ pick): open below last week's RTH high -> buy the first touch; stop
     0.25 x ADR, no target, exit 15:55.
Each day records the running P&L's worst and best point (1-min highs/lows), so intraday breaches count.
Units: NQ in MNQ ($2/pt, 1 pt + $1.24 a trade), ES in MES ($5/pt, 0.5 pt + $1.24). Engine: ../prop_firms.py
(per-minute drawdown checks, Builder's $1,000 daily loss limit, buffers, payout gaps, splits), fed one path point a
day. Luck: the same days with the whole day's direction flipped at random (path mirrored; stops not re-applied), 10 draws."""
import warnings; warnings.filterwarnings("ignore")
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "..")
import prop_firms as pf
from nq_lib import matrices
from levels import session_hlc, prev_valid
from common import TRAIN, TEST, tstat

def mn(h): return h // 100 * 60 + h % 100
def lastv(a): a = a[~np.isnan(a)]; return a[-1] if len(a) else np.nan
SPEC = {"nq": (2.0, 1.0), "es": (5.0, 0.5)}

def load(mk):
    days, O, H, L, C, _ = matrices(pd.read_parquet(f"data/{mk}_1m.parquet"))
    keep = (days >= "2017-06-01") & (days.dayofweek < 5)
    return days[keep], O[keep], H[keep], L[keep], C[keep]

def walk(H, L, C, d, m0, side, e, stop, tgt, end):
    """from entry minute m0: exit px, worst and best open points (stop first in a bar)."""
    lo = 0.0; hi = 0.0; lastc = e
    for m in range(m0, end):
        if H[d, m] != H[d, m]: continue
        adv = (L[d, m] - e) if side == 1 else (e - H[d, m]); fav = (H[d, m] - e) if side == 1 else (e - L[d, m])
        if stop == stop and ((side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop)):
            return stop, min(lo, side * (stop - e)), hi
        lo = min(lo, adv); hi = max(hi, fav); lastc = C[d, m]
        if tgt == tgt and m > m0 and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)):
            return tgt, lo, max(hi, side * (tgt - e))
    return lastc, lo, hi

def level_break(mk, which):
    days, O, H, L, C = load(mk); ws, we = 570, 955
    hi, lo, cl, op = session_hlc(days, O, H, L, C, ws, we); valid = ~np.isnan(cl)
    adr = pd.Series(np.where(valid, hi - lo, np.nan)).rolling(14, min_periods=8).mean().shift(1).ffill().to_numpy()
    pH, pL, pC = (prev_valid(np.where(valid, x, np.nan)) for x in (hi, lo, cl))
    if which == "R1":
        lvl = 2 * (pH + pL + pC) / 3 - pL; tg_k = 0.5
    else:
        s = pd.DataFrame({"h": np.where(valid, hi, np.nan)}, index=days)
        lvl = s.groupby(days.to_period("W-SUN")).h.max().shift(1).reindex(days.to_period("W-SUN")).to_numpy(); tg_k = np.nan
    rows = []
    for d in range(len(days)):
        lv = lvl[d]
        if not (lv == lv) or not (adr[d] > 0) or not valid[d]: continue
        o = np.nan; m0 = ws
        for m in range(ws, we):
            if O[d, m] == O[d, m]: o = O[d, m]; m0 = m; break
        if not (o == o) or o >= lv: continue           # break mode, from below only (long)
        ent = -1
        for m in range(m0, we):
            if H[d, m] == H[d, m] and H[d, m] >= lv: ent = m; break
        if ent < 0: continue
        stop = lv - 0.25 * adr[d]; tgt = lv + tg_k * adr[d] if tg_k == tg_k else np.nan
        x, lo_, hi_ = walk(H, L, C, d, ent, 1, lv, stop, tgt, we)
        rows.append((days[d], x - lv, lo_, hi_, 1))
    return pd.DataFrame(rows, columns=["date", "gross", "low", "high", "ntr"]).set_index("date")

def noise_band():
    days, O, H, L, C = load("nq"); a, b = mn(930), mn(1600)
    ok = np.array([np.sum(~np.isnan(C[d, a:b])) > 330 for d in range(len(days))]); idx = np.where(ok)[0]
    rth_o = np.array([O[d, a:a + 5][~np.isnan(O[d, a:a + 5])][0] if ok[d] and (~np.isnan(O[d, a:a + 5])).any() else np.nan for d in range(len(days))])
    mv = np.full((len(days), 1440), np.nan)
    for d in idx: mv[d, a:b] = np.abs(C[d, a:b] / rth_o[d] - 1)
    sig = pd.DataFrame(mv[idx]).rolling(14).mean().shift(1).to_numpy()
    rows = []
    for ii, d in enumerate(idx):
        if np.isnan(sig[ii, mn(1000)]) or np.isnan(rth_o[d]): continue
        pos = 0; e = 0.0; real = 0.0; lo = 0.0; hi = 0.0; ntr = 0; nxt = mn(1000)
        for m in range(mn(1000), mn(1555)):
            if m == nxt and m <= mn(1530):
                nxt += 30; p = C[d, m - 1]
                if p == p:
                    up, dn = rth_o[d] * (1 + sig[ii, m - 1]), rth_o[d] * (1 - sig[ii, m - 1])
                    want = 1 if p > up else -1 if p < dn else 0
                    if want != pos:
                        if pos != 0: real += pos * (p - e)
                        if want != 0: ntr += 1
                        pos = want; e = p
            if pos != 0 and H[d, m] == H[d, m]:
                worst = real + ((L[d, m] - e) if pos == 1 else (e - H[d, m])); best = real + ((H[d, m] - e) if pos == 1 else (e - L[d, m]))
                lo = min(lo, worst); hi = max(hi, best)
        if pos != 0: real += pos * (lastv(C[d, mn(1550):mn(1555)]) - e)
        if ntr: rows.append((days[d], real, lo, hi, ntr))
    return pd.DataFrame(rows, columns=["date", "gross", "low", "high", "ntr"]).set_index("date")

def to_usd(T, mk, contracts, flip=None):
    mult, slip = SPEC[mk]; cpt = slip * mult + 1.24
    g, lo, hi = T.gross.to_numpy(), T.low.to_numpy(), T.high.to_numpy()
    if flip is not None: g, lo, hi = np.where(flip, -g, g), np.where(flip, -hi, lo), np.where(flip, -lo, hi)
    cost = T.ntr.to_numpy() * cpt * contracts
    return g * mult * contracts - cost, lo * mult * contracts - cost, np.maximum(hi * mult * contracts - cost, 0)

def sim(dates, pnl, low, high, plan, s, e, every):
    """engine units: 1 contract with $2/pt and $3.24 cost -> encode dollars as points."""
    p = pf.PLANS[plan]; P = np.array([float(p[f]) for f in pf.FIELDS])
    m = (dates >= s) & (dates < e); d = dates[m]
    fin = ((pnl[m] + 3.24) / 2).astype(float); adv = np.zeros((m.sum(), pf.MAXLEN), np.float32); fav = adv.copy()
    adv[:, 0] = (low[m] + 3.24) / 2; fav[:, 0] = high[m] / 2; nlen = np.ones(m.sum(), np.int64)
    cal = ((d - d[0]).days).to_numpy().astype(np.int64); n = len(d); out = []; info = []
    starts = [i for i in range(0, n) if cal[-1] - cal[i] >= 365]
    step = max(1, every * n // max(1, int((cal[-1] - cal[0]) / 365.25 * 252)))   # 'every' trading days -> trade-day index step
    for st in starts[::step]:
        curve, bought, passed, npay, paid, fbust, retired = pf.simulate(fin, adv, fav, nlen, cal, st, 1, 1, P)
        yrs = (cal[-1] - cal[st]) / 365.25; out.append(curve[-1] / yrs); info.append((bought / yrs, npay / yrs))
    f = np.array(out); inf = np.median(np.array(info), 0)
    return dict(net_med=np.median(f), net_worst=f.min(), pos_share=(f > 0).mean(), evals_yr=inf[0], payouts_yr=inf[1])

STRATS = {"A NQ noise-band momentum": ("nq", noise_band, [1, 2, 3]),
          "B ES pivot R1 breakout": ("es", lambda: level_break("es", "R1"), [2, 4, 6]),
          "C NQ prior-week-high breakout": ("nq", lambda: level_break("nq", "week"), [1, 2, 3])}
rows = []
for name, (mk, fn, sizes) in STRATS.items():
    T = fn(); dates = pd.DatetimeIndex(T.index)
    pnl1, _, _ = to_usd(T, mk, 1)
    for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
        x = pd.Series(pnl1, index=dates); x = x[(x.index >= s) & (x.index < e)]
        yrs = (pd.Timestamp(min(e, str(dates[-1].date()))) - pd.Timestamp(s)).days / 365.25
        print(f"{name} {lab}: {len(x)} days traded, ${x.mean():.1f}/day per {'MNQ' if mk=='nq' else 'MES'} (t {tstat(x):.2f}), ${x.sum()/yrs:,.0f}/yr, worst day ${x.min():,.0f}")
    flips = [np.random.default_rng(300 + i).random(len(T)) < 0.5 for i in range(10)]
    for q in sizes:
        pnl, low, high = to_usd(T, mk, q)
        for plan in ("Lucid Flex 50K", "MFFU Builder 50K"):
            for lab, (s, e) in (("train", TRAIN), ("test", TEST)):
                r = sim(dates, pnl, low, high, plan, s, e, 21)
                rr = [sim(dates, *to_usd(T, mk, q, f), plan, s, e, 63)["net_med"] for f in flips]
                rows.append(dict(strategy=name, size=f"{q} {'MNQ' if mk == 'nq' else 'MES'}", plan=plan, period=lab, **r,
                                 rand_med=np.median(rr), beats_rand=np.mean(np.array(rr) < r["net_med"])))
                z = rows[-1]
                print(f"   {z['size']:6s} {plan:16s} {lab:5s} net/yr {z['net_med']:7.0f} worst {z['net_worst']:7.0f} pos {z['pos_share']:.2f} evals {z['evals_yr']:5.1f} payouts {z['payouts_yr']:4.1f} | random {z['rand_med']:6.0f} beaten {z['beats_rand']:.1f}", flush=True)
pd.DataFrame(rows).to_csv("results/prop_other.csv", index=False)
