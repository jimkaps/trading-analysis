"""LOCKED-WINDOW CHECK (Apr 2024 onward) for NQ, FX and metals. NOT RUN. Run only after the user's explicit yes:
    sh code/run.sh code/locked_check.py --user-approved
It refetches gold/silver 2024-2026 from HistData, rebuilds trades with the FROZEN picks below (chosen on 2019-2022,
see out/picks_*.json) and reports entries from 2024-04-01. One shot: do not change picks or gates after running.
Gate (fixed 2026-12-09, before any locked data was seen): mean net > 0 and one-sided p <= 0.05 at 1x cost,
and mean net > 0 at 2x cost. Results -> out/locked/RESULTS_LOCKED.txt
"""
import os
import subprocess
import sys

import pandas as pd
from scipy import stats

if '--user-approved' not in sys.argv:
    sys.exit('Locked test window (NQ/FX/metals, Apr 2024+): run only with the user\'s explicit approval (--user-approved).')

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib  # noqa: E402

lib.LOCK = lib.END_OPEN
lib.LOCKED = set()
lib.OUT = os.path.join(lib.OUT, 'locked')
os.makedirs(lib.OUT, exist_ok=True)
START = pd.Timestamp('2024-04-01', tz='America/New_York')

FROZEN = {   # (family, market): {label: vid}
    ('F1_event_fade', 'USATECHIDXUSD'): {'family k3 L10 m1.0 W90': 115, 'market k1.5 L10 m1.5 W150': 11},
    ('F3_bb_futures', 'USATECHIDXUSD'): {'family 60m BB20/3.0 1ATR EMA': 13, 'market 60m BB20/2.5 1ATR EMA': 7},
    ('F3_bb_futures', 'XAUUSD'): {'family 60m BB20/3.0 1ATR EMA': 13, 'market 60m BB40/3.0 1.5ATR EMA': 51},
    ('F2_asia_all', 'XAUUSD'): {'family S20 E00 X10 SMA T0.5': 70, 'market S20 E00 X06 SMA T1.0': 59},
    ('F2_asia_all', 'XAGUSD'): {'family': 70, 'market': 23},
    ('F2_asia_all', 'EURUSD'): {'family': 70, 'market': 41},
    ('F2_asia_all', 'GBPUSD'): {'family': 70, 'market': 38},
    ('F2_asia_all', 'AUDUSD'): {'family': 70, 'market': 23},
    ('F2_asia_all', 'USDJPY'): {'family': 70, 'market': 67},
}


def fetch_metals():
    for p in ('XAUUSD', 'XAGUSD'):
        subprocess.run([sys.executable, os.path.join(HERE, 'fetch_hist.py'), p, '2012', '2026', '11'], check=True)


def trades_event():
    import fam_event
    fam_event.MKTS = ['USATECHIDXUSD']
    try:
        fam_event.main()
    except Exception:  # noqa: BLE001  (evaluation part is not needed here)
        pass
    return pd.read_pickle(f'{lib.OUT}/trades_event.pkl')['trs']


def trades_bb():
    sys.argv = [sys.argv[0], 'futures']
    import fam_bb
    fam_bb.FUT = ['USATECHIDXUSD', 'XAUUSD']
    try:
        fam_bb.main()
    except Exception:  # noqa: BLE001
        pass
    return pd.read_pickle(f'{lib.OUT}/trades_bb_futures.pkl')['trs']


def trades_asia(mkts):
    import fam_asia
    out = {}
    for m in mkts:
        fam_asia.build(m)
        out[m] = pd.read_pickle(f'{lib.OUT}/trades_asia_{m}.pkl')['tr']
    return out


def main():
    fetch_metals()
    T = {'F1_event_fade': trades_event(), 'F3_bb_futures': trades_bb(),
         'F2_asia_all': trades_asia(['XAUUSD', 'XAGUSD', 'EURUSD', 'GBPUSD', 'AUDUSD', 'USDJPY'])}
    lines = ['Locked-window check, entries from 2024-04-01 (frozen picks, gate: mean>0 & p<=0.05 at 1x, mean>0 at 2x)']
    for (fam, m), picks in FROZEN.items():
        tr = T[fam][m]
        for lab, vid in picks.items():
            t = tr[(tr.vid == vid) & (tr.entry >= START.tz_convert(tr.entry.dt.tz))]
            n = len(t); mu = t.net.mean() if n else float('nan'); tt = lib.tstat(t.net) if n > 2 else float('nan')
            p = stats.t.sf(tt, n - 1) if n > 2 else float('nan'); mu2 = (t.net - t.cost_bp).mean() if n else float('nan')
            ok = n > 2 and mu > 0 and p <= 0.05 and mu2 > 0
            lines.append(f'{fam:14s} {m:14s} {lab:32s} n {n:4d} net {mu:+7.2f} bp t {tt:5.2f} p {p:.3f} 2x {mu2:+7.2f} '
                         f'-> {"PASS" if ok else "FAIL"}')
    open(f'{lib.OUT}/RESULTS_LOCKED.txt', 'w').write('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
