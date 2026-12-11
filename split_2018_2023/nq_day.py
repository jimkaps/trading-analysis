"""NQ day-trade ideas the repo rejected, re-run on 2018-22 / 2023-26 (Nasdaq-100 1-min, New York time).
Rules written before running; cost 1.62 points a round trip (1 pt slippage + $1.24 commission on MNQ). % per trade.
 1 Gap fade: |open gap| > 0.3 % -> fade at 09:30, target prior close, stop = gap size beyond the open, exit 15:55.
 2 Intraday momentum: sign of prior 16:00 -> 10:00 move, trade 15:30 -> 15:50 that way.
 3 Noise-band momentum: band = open x (1 +/- 14-day mean |move from open| at that minute); checked every 30 min
   10:00-15:30, long above / short below, flat when back inside, exit 15:55.
 4 Afternoon washout: down > 1 % from the open at 15:00 -> buy 15:00, sell 15:55.
 5 PDH/PDL raid: 09:30-12:00, trade above prior RTH high then a 5-min close back below -> short (mirror long),
   stop raid extreme, target prior-day midpoint, exit 15:55.
 6 Opening-range fake-breakout fade (QQQ candidate, NQ proxy): range 09:30-10:00; 10:00-12:00 a 5-min close back
   inside after trading outside -> fade, stop at the excursion extreme, target range midpoint, exit 15:55.
 7 Silver Bullet (simplified ICT): first 3-bar 5-min fair-value gap that completes 10:00-11:00, limit at the gap's
   middle for 30 min, stop beyond bar 1, target 2R, exit 15:55.
 8 80 % rule (simplified Market Profile): prior RTH value area (70 % of 1-min closes); open outside it, two
   consecutive 30-min closes inside -> trade to the far edge, stop at the extreme since the open, exit 15:55.
Luck check for each: the same entries with a random side (20 seeds)."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from nq_lib import load, matrices
from common import row, fmt_row, both

days, O, H, L, C, _ = matrices(load("nq"))
COST = 1.62
lines, rows = [], []
def say(s): lines.append(s); print(s, flush=True)

def mn(hhmm): return hhmm // 100 * 60 + hhmm % 100
def last(a): a = a[~np.isnan(a)]; return a[-1] if len(a) else np.nan
def first(a): a = a[~np.isnan(a)]; return a[0] if len(a) else np.nan

def exit_path(d, m0, side, e, stop, tgt, end=mn(1555)):
    """walk 1-min bars from m0; stop first; returns exit price"""
    for m in range(m0, end):
        if np.isnan(H[d, m]): continue
        if side == 1:
            if L[d, m] <= stop: return stop
            if tgt is not None and H[d, m] >= tgt: return tgt
        else:
            if H[d, m] >= stop: return stop
            if tgt is not None and L[d, m] <= tgt: return tgt
    return last(C[d, m0:end])

RTH = (mn(930), mn(1600))
ok = np.array([np.sum(~np.isnan(C[d, RTH[0]:RTH[1]])) > 330 for d in range(len(days))]) & (days.dayofweek < 5)
idx = np.where(ok)[0]
rth_hi = np.array([np.nanmax(H[d, RTH[0]:RTH[1]]) if ok[d] else np.nan for d in range(len(days))])
rth_lo = np.array([np.nanmin(L[d, RTH[0]:RTH[1]]) if ok[d] else np.nan for d in range(len(days))])
rth_c = np.array([last(C[d, RTH[1]-5:RTH[1]]) if ok[d] else np.nan for d in range(len(days))])
rth_o = np.array([first(O[d, RTH[0]:RTH[0]+3]) if ok[d] else np.nan for d in range(len(days))])

def report(name, tr):
    t = pd.DataFrame(tr, columns=["time", "side", "e", "x"]).dropna()
    t["pnl"] = (t.side * (t.x - t.e) - COST) / t.e * 100
    r = row(name, t, "%/trade"); rows.append(r); say(fmt_row(r))
    # random side, same entries, same distances (mirror levels) -> approximate with side flip of the move
    rr = []
    for s in range(20):
        f = np.random.default_rng(s).choice([-1, 1], len(t))
        tt = t.assign(pnl=(f * (t.x - t.e) * t.side - COST) / t.e * 100)
        a, b = both(tt); rr.append((a["avg"], b["avg"]))
    rr = np.array(rr); say(f"    random side (same moves): train {rr[:,0].mean():.3f} test {rr[:,1].mean():.3f}")

prev = {idx[i]: idx[i-1] for i in range(1, len(idx))}
# 1 gap fade
tr = []
for d in idx:
    if d not in prev: continue
    pc = rth_c[prev[d]]; o = rth_o[d]; g = o / pc - 1
    if abs(g) > 0.003:
        side = -1 if g > 0 else 1; stop = o - side * abs(o - pc)
        tr.append((days[d], side, o, exit_path(d, RTH[0], side, o, stop, pc)))
report("1 Gap fade > 0.3 % to prior close", tr)
# 2 intraday momentum
tr = []
for d in idx:
    if d not in prev: continue
    p10 = last(C[d, mn(955):mn(1000)]); s_ = np.sign(p10 / rth_c[prev[d]] - 1)
    e = last(C[d, mn(1525):mn(1530)]); x = last(C[d, mn(1545):mn(1550)])
    if s_ == s_ and s_ != 0 and e == e and x == x: tr.append((days[d], int(s_), e, x))
report("2 Intraday momentum 15:30->15:50", tr)
# 3 noise band
mv = np.full((len(days), 1440), np.nan)
for d in idx: mv[d, RTH[0]:RTH[1]] = np.abs(C[d, RTH[0]:RTH[1]] / rth_o[d] - 1)
sig = pd.DataFrame(mv[idx]).rolling(14).mean().shift(1).to_numpy()
tr = []
for ii, d in enumerate(idx):
    if np.isnan(sig[ii, mn(1000)]): continue
    pos = 0; e = 0
    for chk in range(mn(1000), mn(1531), 30):
        p = C[d, chk - 1]
        if np.isnan(p): continue
        up, dn = rth_o[d] * (1 + sig[ii, chk - 1]), rth_o[d] * (1 - sig[ii, chk - 1])
        want = 1 if p > up else -1 if p < dn else 0
        if want != pos:
            if pos != 0: tr.append((days[d], pos, e, p))
            pos = want; e = p
    if pos != 0: tr.append((days[d], pos, e, last(C[d, mn(1550):mn(1555)])))
report("3 Noise-band momentum (30-min checks)", tr)
# 4 afternoon washout
tr = []
for d in idx:
    p = last(C[d, mn(1455):mn(1500)])
    if p / rth_o[d] - 1 < -0.01: tr.append((days[d], 1, p, last(C[d, mn(1550):mn(1555)])))
report("4 Afternoon washout (-1 % by 15:00, buy to 15:55)", tr)
# helpers for 5-min bars
def five(d, a, b):
    out = []
    for m in range(a, b, 5):
        h = H[d, m:m+5]; 
        if np.all(np.isnan(h)): continue
        out.append((m, first(O[d, m:m+5]), np.nanmax(h), np.nanmin(L[d, m:m+5]), last(C[d, m:m+5])))
    return out
# 5 PDH/PDL raid
tr = []
for d in idx:
    if d not in prev: continue
    ph, pl = rth_hi[prev[d]], rth_lo[prev[d]]; mid = (ph + pl) / 2; ext_h = -1e18; ext_l = 1e18
    for (m, o, h, l, c) in five(d, mn(930), mn(1200)):
        ext_h = max(ext_h, h); ext_l = min(ext_l, l)
        if ext_h > ph and c < ph and c > mid:
            tr.append((days[d], -1, c, exit_path(d, m + 5, -1, c, ext_h, mid))); break
        if ext_l < pl and c > pl and c < mid:
            tr.append((days[d], 1, c, exit_path(d, m + 5, 1, c, ext_l, mid))); break
report("5 PDH/PDL raid back inside -> prior mid", tr)
# 6 OR fake-breakout fade
tr = []
for d in idx:
    orh = np.nanmax(H[d, mn(930):mn(1000)]); orl = np.nanmin(L[d, mn(930):mn(1000)]); mid = (orh + orl) / 2
    ext_h, ext_l = orh, orl
    for (m, o, h, l, c) in five(d, mn(1000), mn(1200)):
        ext_h = max(ext_h, h); ext_l = min(ext_l, l)
        if ext_h > orh and orl < c < orh:
            tr.append((days[d], -1, c, exit_path(d, m + 5, -1, c, ext_h, mid))); break
        if ext_l < orl and orl < c < orh:
            tr.append((days[d], 1, c, exit_path(d, m + 5, 1, c, ext_l, mid))); break
report("6 Opening-range fake-breakout fade", tr)
# 7 Silver Bullet simplified
tr = []
for d in idx:
    b5 = five(d, mn(950), mn(1100))
    done = False
    for k in range(2, len(b5)):
        m1_, m3 = b5[k-2], b5[k]
        if m3[0] < mn(1000): continue
        if m3[3] > m1_[2]:          # bullish gap: bar3 low > bar1 high
            side, top, bot, stop = 1, m3[3], m1_[2], m1_[3]
        elif m3[2] < m1_[3]:
            side, top, bot, stop = -1, m1_[3], m3[2], m1_[2]
        else: continue
        lvl = (top + bot) / 2; t0 = m3[0] + 5
        for m in range(t0, t0 + 30):
            if np.isnan(H[d, m]): continue
            if L[d, m] <= lvl <= H[d, m]:
                risk = abs(lvl - stop); tgt = lvl + side * 2 * risk
                tr.append((days[d], side, lvl, exit_path(d, m, side, lvl, stop, tgt))); break
        done = True; break
report("7 Silver Bullet (simplified FVG 10-11)", tr)
# 8 80 % rule simplified
tr = []
for d in idx:
    if d not in prev: continue
    p = prev[d]; cl = C[p, RTH[0]:RTH[1]]; cl = cl[~np.isnan(cl)]
    bins = np.linspace(cl.min(), cl.max(), 41); hist, _ = np.histogram(cl, bins)
    poc = hist.argmax(); lo_i, hi_i = poc, poc; tot = hist[poc]
    while tot < 0.7 * hist.sum():
        up = hist[hi_i + 1] if hi_i + 1 < len(hist) else -1; dn = hist[lo_i - 1] if lo_i > 0 else -1
        if up >= dn: hi_i += 1; tot += up
        else: lo_i -= 1; tot += dn
    vah, val = bins[hi_i + 1], bins[lo_i]; o = rth_o[d]
    if val <= o <= vah: continue
    side = 1 if o < val else -1; inside = 0; ext = o
    for m in range(mn(930), mn(1530), 30):
        seg = C[d, m:m+30]; 
        if np.all(np.isnan(seg)): continue
        ext = min(ext, np.nanmin(L[d, m:m+30])) if side == 1 else max(ext, np.nanmax(H[d, m:m+30]))
        c = last(seg); inside = inside + 1 if val < c < vah else 0
        if inside == 2:
            tgt = vah if side == 1 else val
            tr.append((days[d], side, c, exit_path(d, m + 30, side, c, ext, tgt))); break
report("8 80 % rule (simplified)", tr)
pd.DataFrame(rows).to_csv("results/nq_day_summary.csv", index=False)
open("results/nq_day_out.txt", "w").write("\n".join(lines) + "\n")
