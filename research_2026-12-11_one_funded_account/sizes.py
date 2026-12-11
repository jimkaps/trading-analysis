import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'research_2026-12-09_event_fade_vol_breakout'
OUT = HERE / 'results'
os.chdir(SRC); sys.path.insert(0, str(SRC))
exec(open(HERE / 'one_account2.py', encoding='utf-8').read().split("print('Net")[0])
print(f"{'method':24s}{'size':>6s}{'2013-17':>20s}{'2018-22':>20s}{'2023-26':>20s}   12-mo 2019-26 median, % losing")
for m in ['London 211/205 (yours)', 'ORB E']:
    v, w = M[m]
    for q in [(1, 1), (2, 1), (2, 2), (3, 2), (3, 3)]:
        out = []
        for p, (a, b) in per.items():
            med, lo = score(v[a:b].to_numpy(), w[a:b].to_numpy(), v[a:b].index, *q); out.append(f"{med:8,.0f} [{lo:7,.0f}]")
        vv, ww, idx = v['2019':].to_numpy(), w['2019':].to_numpy(), v['2019':].index
        r12 = np.array([flex(vv[s:s+252], ww[s:s+252], *q)[0].sum() for s in starts(idx) if s + 252 <= len(vv)])
        print(f"{m:24s}{'%d/%d' % q:>6s}" + ''.join(f"{o:>20s}" for o in out) + f"   {np.median(r12):7,.0f}, {np.mean(r12 < 0):4.0%}")
v, w = M['London 211/205 (yours)']
for y in range(2019, 2027):
    print(y, 'London 1 MNQ own money', round(v[str(y)].sum()), '| ORB E', round(M['ORB E'][0][str(y)].sum()))
