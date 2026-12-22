"""Which trailing rule does the live Phemex bot use? Rebuild its two known trades (skill strategies.md, section 3) under each rule.
Known: VOL short in 10 Nov 16:00 @ 73,288, out 20 Nov 20:00 @ 58,525 (time exit). SFP short in 27 Nov 08:00 @ 61,647,
out 29 Nov 18:28 @ 60,830 (trailing stop).   Usage: python bot_trail_check.py PHEMEX_4H.csv (from fetch_phemex_4h.py)"""
import os, sys, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../research_2026-12-09_gaps'))
import sfp_vol_live as s
b = s.load(os.path.abspath(sys.argv[1])); print('data to', b.index[-1])
import numpy as np
f = lambda t: t.assign(entry=t.entry.round(0), exit=t.exit.round(0), R=t.R.round(2))[['leg', 'side', 'entry_t', 'entry', 'exit_t', 'exit', 'why', 'R']].to_string(index=False)
for trail in ('close', 'high'):
    sig = s.signals(b)
    print(f'\n=== trail from {trail} ===\nThe two known trades, entries forced to the bot\'s own entry bars:')
    o = []
    for leg, t in (('VOL', '2026-11-10 12:00'), ('SFP', '2026-11-27 04:00')):
        x = np.where(b.index == pd.Timestamp(t), -1, 0); print(f'  {leg} signal on that bar in the rebuild: {sig[leg][0][b.index == pd.Timestamp(t)][0]}')
        o.append(s.trades(b, x, sig[leg][1], trail).assign(leg=leg))
    print(f(pd.concat(o)))
    t = pd.concat([s.trades(b, sg, k, trail).assign(leg=n) for n, (sg, k) in sig.items()])
    print('All rebuilt trades entered since 21 Nov (compare with the Phemex history; a trade ending on the last bar is still open):')
    print(f(t[t.entry_t >= '2026-11-21'].sort_values('entry_t')))
