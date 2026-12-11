"""User's London ORB: range = 10 x 5m bars 02:30-03:20 ET; first 5m close outside it (signal bars 03:20..11:55 ET)
-> enter next bar open; stop 211 / target 205 pts from fill (stop first if both in one bar); flat at the 15:55 bar close.
1 MNQ, cost $1.24 + 1 pt ($2) per round trip (same as the other streams). Also records worst open loss per trade."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'research_2026-12-09_event_fade_vol_breakout'
OUT = HERE / 'results'
os.chdir(SRC); sys.path.insert(0, str(SRC))
import sys, numpy as np, pandas as pd
from event_fade_bt import load
b = load()
b['m'] = b.index.hour * 60 + b.index.minute; b['d'] = b.index.normalize().tz_localize(None)
rows = []
for d, g in b.groupby('d'):
    rng = g[(g.m >= 150) & (g.m < 200)]
    if len(rng) < 8: continue
    hi, lo = rng.h.max(), rng.l.min()
    sig = g[(g.m >= 200) & (g.m < 720)]
    brk = sig[(sig.c > hi) | (sig.c < lo)]
    if brk.empty: continue
    f = brk.iloc[0]; s = 1 if f.c > hi else -1
    after = g[(g.index > f.name) & (g.m <= 955)]
    if after.empty: continue
    px = after.o.iloc[0]; stp = px - s * 211; tgt = px + s * 205; out = None; worst = 0.0
    for t, r in after.iterrows():
        adv = (r.l - px) if s == 1 else (px - r.h); worst = min(worst, adv)
        hit_s = r.l <= stp if s == 1 else r.h >= stp
        hit_t = r.h >= tgt if s == 1 else r.l <= tgt
        if hit_s: out = stp; worst = -211; break
        if hit_t: out = tgt; break
    if out is None: out = after.c.iloc[-1]
    pts = s * (out - px)
    rows.append((d, s, px, pts, pts * 2 - 3.24, max(worst, -211) * 2 - 3.24))
T = pd.DataFrame(rows, columns=['date', 'side', 'entry', 'pts', 'usd', 'worst_usd'])
T.to_csv(str(OUT) + '/london_trades.csv', index=False)
y = T.groupby(T.date.dt.year).usd.sum().round(0)
print(len(T), 'trades; total', round(T.usd.sum()), '\n', y.to_string())
x = T[T.date >= '2019-05-01']; print('May 2019 - :', len(x), 'trades', round(x.usd.sum()))
