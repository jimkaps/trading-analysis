"""Event fade: confluence filters and entry/exit variants.
Selection rule: thresholds and choices are made on 2019-22 only; 2023-Mar24, Apr24+ and 2013-18 are checks.
Features use only information known at the entry bar's close.
"""
import math
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '.')
from event_fade_bt import load, Engine, COST, EXIT  # noqa: E402

PER = [('2013-18', '2013', '2019'), ('2019-22', '2019', '2023'), ('2023-Mar24', '2023', '2024-04'), ('Apr24+', '2024-04', '2027')]
out = []
P = lambda s='': (print(s), out.append(str(s)))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else np.nan


def per_row(tr, col='r'):
    cells = []
    for name, a, z in PER:
        t = tr[(tr.entry >= pd.Timestamp(a, tz='America/New_York')) & (tr.entry < pd.Timestamp(z, tz='America/New_York'))]
        cells.append(f"{name} n{len(t):3d} {t[col].mean() if len(t) else float('nan'):+.2f}R")
    t19 = tr[tr.entry >= pd.Timestamp('2019', tz='America/New_York')]
    cells.append(f"2019+ n{len(t19):3d} {t19.r.mean():+.2f}R t{tstat(t19.r):.1f} ${t19.usd.sum():,.0f}")
    return ' | '.join(cells)


b = load()
eng = Engine(b)
MIN, DAY, H, L, C, O = eng.MIN, eng.DAY, eng.H, eng.L, eng.C, b.o.to_numpy(float)
idx = b.index
pos = pd.Series(np.arange(len(b)), index=idx)

# ---------------------------------------------------------------- daily context (RTH 09:30-16:00)
rth = b[(MIN >= 570) & (MIN < 960)]
dd = rth.groupby(rth.index.normalize()).agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
dd['atr'] = (dd.h - dd.l).rolling(14).mean()
dd['ibs'] = (dd.c - dd.l) / (dd.h - dd.l)
dd['sma20'] = dd.c.rolling(20).mean()
dd['ret5'] = dd.c / dd.c.shift(5) - 1
dd['atr_pct'] = dd.atr.rolling(250, min_periods=60).rank(pct=True)
prev = dd.shift(1)                       # yesterday's values, known before today's events


def features(tr):
    rows = []
    for _, t in tr.iterrows():
        ie = pos[t.event]; ij = pos[t.entry - pd.Timedelta(minutes=5)]
        hi, lo = H[ie], L[ie]; rg = hi - lo; s = t.side
        day = t.event.normalize(); pv = prev.loc[day] if day in prev.index else None
        slot_ii = np.where(MIN[:ie] == MIN[ie])[0][-10:]
        avg = (H[slot_ii] - L[slot_ii]).mean()
        # session VWAP-like: mean of typical price since 18:00 previous evening (no volume in CFD data -> TWAP)
        start = ie
        while start > 0 and not (MIN[start] == 1080 and DAY[start] == DAY[ie] - 1) and DAY[ie] - DAY[start] <= 3:
            start -= 1
        twap = ((H[start:ij + 1] + L[start:ij + 1] + C[start:ij + 1]) / 3).mean()
        e = C[ij]
        rows.append(dict(
            ratio=rg / avg,
            ext=((e - hi) if s == -1 else (lo - e)) / rg,               # how far the entry close is beyond the bar
            delay=(MIN[ij] - MIN[ie]),                                    # minutes from event bar open to entry bar open
            bar_with=float(np.sign(C[ie] - O[ie]) == -s),                # 1 = we fade a break in the event bar's own direction
            close_loc=((C[ie] - lo) / rg) if s == -1 else ((hi - C[ie]) / rg),  # event bar closed near the side we fade
            rg_atr=rg / pv.atr if pv is not None else np.nan,
            trend_with=float(np.sign(pv.c - pv.sma20) == s) if pv is not None else np.nan,  # trade with the daily trend
            ret5_with=s * pv.ret5 if pv is not None else np.nan,
            ibs_with=(1 - pv.ibs) if s == 1 else pv.ibs if pv is not None else np.nan,     # high = yesterday supports our side
            atr_pct=pv.atr_pct if pv is not None else np.nan,
            gap_with=s * (O[ie] - pv.c) / pv.atr if pv is not None else np.nan,
            pre_with=s * (O[ie] - C[start]) / rg,                        # overnight move into the event, our direction +
            twap_toward=float(np.sign(twap - e) == s),                    # 1 = our trade points back toward the session TWAP
            dow=t.event.dayofweek, slot=MIN[ie],
        ))
    return pd.concat([tr.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


base = eng.trades((510, 840), 3.0, 10, 90, 1.0, 1.0)
F = features(base)
F.to_csv('confluence_features.csv', index=False)
P('=== Base: frozen pick (08:30+14:00, k3, L10, W90, stop 1, target 1) ===')
P('  ' + per_row(F))

# ---------------------------------------------------------------- 1. single-feature filters
P('\n=== 1. Confluence filters: tercile cut-offs set on 2019-22, avg R per tercile in each period ===')
IS = (F.entry >= pd.Timestamp('2019', tz='America/New_York')) & (F.entry < pd.Timestamp('2023', tz='America/New_York'))
cont = ['ratio', 'ext', 'delay', 'close_loc', 'rg_atr', 'ret5_with', 'ibs_with', 'atr_pct', 'gap_with', 'pre_with']
binary = ['bar_with', 'trend_with', 'twap_toward', 'slot', 'dow']
cands = []
for f in cont:
    q1, q2 = F.loc[IS, f].quantile([1 / 3, 2 / 3])
    P(f'-- {f}  (cut-offs {q1:.2f} / {q2:.2f})')
    for lab, m in (('low ', F[f] <= q1), ('mid ', (F[f] > q1) & (F[f] <= q2)), ('high', F[f] > q2)):
        P(f'   {lab} ' + per_row(F[m]))
    for lab, m in (('drop low', F[f] > q1), ('drop high', F[f] <= q2)):
        cands.append((f'{f}: {lab} (cut {q1 if lab == "drop low" else q2:.2f})', m))
for f in binary:
    P(f'-- {f}')
    for v in sorted(F[f].dropna().unique()):
        m = F[f] == v
        P(f'   ={v:<5} ' + per_row(F[m]))
        cands.append((f'{f} == {v}', m)); cands.append((f'{f} != {v}', ~m))

# score candidates on 2019-22 only, then show how the top ones did elsewhere
P('\n=== 2. Best single filters picked on 2019-22 (need >= 60% of trades kept), then checked on the other periods ===')
sc = []
for name, m in cands:
    keep = m & IS
    if keep.sum() < 0.6 * IS.sum():
        continue
    sc.append((F.loc[keep, 'r'].mean() - F.loc[IS, 'r'].mean(), name, m))
sc.sort(key=lambda x: -x[0])
for gain, name, m in sc[:12]:
    P(f'  {name:42s} IS gain {gain:+.2f}R | ' + per_row(F[m]))
base_oos = F[F.entry >= pd.Timestamp('2023', tz='America/New_York')].r.mean()
P(f'  (base 2023+ avg R {base_oos:+.3f})')


# ---------------------------------------------------------------- 3. entry / exit variants (python sim)
def sim_var(slots=(510, 840), k=3.0, Lb=10, W=90, sm=1.0, tm=1.0, confirm=1, be=None, trail=None, ex=None, maxratio=None):
    """confirm: closes beyond the bar needed (consecutive); be: move stop to entry after +be x range;
    trail: trail the stop at trail x range behind the best close; ex: dict slot->exit minute override."""
    ev_i, ev_x = eng.events(slots, k, Lb)
    rows = []; last_x = -1
    for i0, xm in zip(ev_i, ev_x):
        slot = MIN[i0]; d = DAY[i0]; hi, lo = H[i0], L[i0]; rg = hi - lo
        if ex:
            xm = ex.get(slot, xm)
        if maxratio:
            ii = np.where(MIN[:i0] == slot)[0][-Lb:]
            if rg > maxratio * (H[ii] - L[ii]).mean():
                continue
        j = max(i0 + 1, last_x + 1); s = 0; cnt = 0; cs = 0
        while j < len(C) and DAY[j] == d and MIN[j] <= slot + W - 5 and MIN[j] < xm - 5:
            sj = -1 if C[j] > hi else 1 if C[j] < lo else 0
            if sj != 0 and sj == cs:
                cnt += 1
            else:
                cnt = 1 if sj != 0 else 0
            cs = sj
            if cnt >= confirm and sj != 0:
                s = sj; break
            j += 1
        if s == 0:
            continue
        e = C[j]; stop = e - s * sm * rg; tgt = e + s * tm * rg; best = e
        q = j + 1; xp = None
        while q < len(C) and DAY[q] == d and MIN[q] < xm:
            if (s == 1 and L[q] <= stop) or (s == -1 and H[q] >= stop):
                xp = stop; break
            if (s == 1 and H[q] >= tgt) or (s == -1 and L[q] <= tgt):
                xp = tgt; break
            best = max(best, C[q]) if s == 1 else min(best, C[q])
            if be is not None and s * (best - e) >= be * rg:
                stop = max(stop, e) if s == 1 else min(stop, e)
            if trail is not None:
                ts = best - s * trail * rg
                stop = max(stop, ts) if s == 1 else min(stop, ts)
            q += 1
        if xp is None:
            q -= 1
            if q <= j:
                continue
            xp = C[q]
        pts = s * (xp - e) - COST
        rows.append(dict(entry=idx[j] + pd.Timedelta(minutes=5), r=pts / (sm * rg), usd=pts * 2))
        last_x = q
    return pd.DataFrame(rows)


P('\n=== 3. Entry / exit variants (not in the earlier grid) ===')
VARS = [('base (frozen pick)', {}),
        ('confirm: 2 closes beyond the bar', dict(confirm=2)),
        ('breakeven after +0.5 range', dict(be=0.5)),
        ('breakeven after +0.75 range', dict(be=0.75)),
        ('trail 1.0 range behind best close', dict(trail=1.0)),
        ('trail 0.75 range', dict(trail=0.75)),
        ('no target, trail 1.0', dict(tm=99, trail=1.0)),
        ('no target, time exit only, stop 1', dict(tm=99)),
        ('08:30 exit 10:00', dict(ex={510: 600})),
        ('08:30 exit 12:00', dict(ex={510: 720})),
        ('08:30 exit 15:55', dict(ex={510: 955})),
        ('14:00 exit 15:00', dict(ex={840: 900})),
        ('skip events > 6x average', dict(maxratio=6)),
        ('skip events > 5x average', dict(maxratio=5)),
        ('entry window 60 min', dict(W=60)),
        ('entry window 120 min', dict(W=120))]
for name, kw in VARS:
    t = sim_var(**kw)
    P(f'  {name:36s} ' + per_row(t))

open('confluence_report.txt', 'w', encoding='utf-8').write('\n'.join(out))
