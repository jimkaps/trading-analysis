"""Follow-up: entry buffer (close must be >= buf x range beyond the bar) and skip-if-marginal, with W 60/90."""
import sys, math
import numpy as np, pandas as pd
sys.path.insert(0, '.')
src = open('confluence.py', encoding='utf-8').read()
head = src.split("base = eng.trades(")[0]
exec(head)
from event_fade_bt import load as _l  # noqa
out2 = []
def Q(s=''): print(s); out2.append(str(s))

def sim_buf(W=90, buf=0.0, mode='wait', slots=(510, 840), k=3.0, Lb=10, sm=1.0, tm=1.0):
    """mode 'wait': trigger on the first close >= buf x range beyond the bar.
       mode 'skip': trigger on the first close beyond; skip the event if it is < buf x range beyond."""
    ev_i, ev_x = eng.events(slots, k, Lb); rows = []; last_x = -1
    for i0, xm in zip(ev_i, ev_x):
        slot = MIN[i0]; d = DAY[i0]; hi, lo = H[i0], L[i0]; rg = hi - lo
        j = max(i0 + 1, last_x + 1); s = 0
        thr = buf * rg if mode == 'wait' else 0.0
        while j < len(C) and DAY[j] == d and MIN[j] <= slot + W - 5 and MIN[j] < xm - 5:
            if C[j] > hi + thr: s = -1; break
            if C[j] < lo - thr: s = 1; break
            j += 1
        if s == 0: continue
        e = C[j]
        if mode == 'skip' and ((e - hi) if s == -1 else (lo - e)) < buf * rg:
            continue
        stop = e - s * sm * rg; tgt = e + s * tm * rg; q = j + 1; xp = None
        while q < len(C) and DAY[q] == d and MIN[q] < xm:
            if (s == 1 and L[q] <= stop) or (s == -1 and H[q] >= stop): xp = stop; break
            if (s == 1 and H[q] >= tgt) or (s == -1 and L[q] <= tgt): xp = tgt; break
            q += 1
        if xp is None:
            q -= 1
            if q <= j: continue
            xp = C[q]
        pts = s * (xp - e) - COST
        rows.append(dict(entry=idx[j] + pd.Timedelta(minutes=5), side=s, r=pts / (sm * rg), usd=pts * 2))
        last_x = q
    return pd.DataFrame(rows)

def extra(t):
    t19 = t[t.entry >= pd.Timestamp('2019', tz='America/New_York')]
    c = t19.usd.cumsum(); dd = (c.cummax().clip(lower=0) - c).max()
    pf = t19.usd[t19.usd > 0].sum() / -t19.usd[t19.usd < 0].sum()
    return f"PF {pf:.2f} maxDD ${dd:,.0f} win {(t19.usd > 0).mean():.0%}"

Q('=== Entry buffer sweep (2 slots, k3, L10, stop/target 1) ===')
res = {}
for W in (60, 90):
    for mode in ('wait', 'skip'):
        for buf in (0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3):
            if buf == 0 and mode == 'skip': continue
            t = sim_buf(W, buf, mode); res[(W, mode, buf)] = t
            Q(f"  W{W} {mode:4s} buf {buf:.2f}  " + per_row(t) + '  ' + extra(t))
import pickle; pickle.dump(res, open('confluence2_trades.pkl', 'wb'))
open('confluence2_report.txt', 'w', encoding='utf-8').write('\n'.join(out2))
