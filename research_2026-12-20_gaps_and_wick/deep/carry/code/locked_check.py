"""PREPARED, NOT RUN. Locked-window check (PREREG section 4): metals and FX carry from Apr 2024 (pst_data/updated,
to Sep 2025), and FX from Jan 2022 (HANDOFF.md item 6). Opening these windows is the owner's decision only.

Usage (only after the owner's explicit yes):  python locked_check.py --owner-approved-YYYY-MM-DD
What it does: re-runs, without any change, the pre-registered METALS and FX picks (LS design pick, last walk-forward
pick, T3 cell) and the MICRO_COM / MICRO_FX T3 cell on the updated files, and reports Sharpe / t for
2022-01..2024-03 (FX only, repo data) and 2024-04..2025-09 (metals and FX, updated data).
Updated files present for these markets: COPPER-micro GOLD_micro PALLAD PLAT (metals), AUD_micro EUR_micro GBP JPY MXP
NZD (FX). No parameter may be changed after this is run."""
import os
import sys
import warnings
import numpy as np
import pandas as pd
import carrylib as cl
from series import SEL, T3, p_of, net

warnings.filterwarnings('ignore')
ALIAS = {'COPPER': 'COPPER-micro', 'GOLD': 'GOLD_micro', 'AUD': 'AUD_micro', 'EUR': 'EUR_micro'}


def main():
    if len(sys.argv) < 2 or not sys.argv[1].startswith('--owner-approved-'):
        sys.exit('Locked window: not run. Needs the owner\'s explicit approval (see docstring).')
    cl.FX_END = '2025-09-30'  # lift the FX truncation only inside this approved run
    rows = []
    for u in ('METALS', 'FX'):
        data = {}
        for n in cl.UNIVERSES[u]:
            f = ALIAS.get(n, n)
            if os.path.exists(f'{cl.UPD}/multiple_prices_csv/{f}.csv'):
                data[n] = cl.read_market(n, cl.UPD, f, end='2025-09-30', allow_locked=True)
        P = cl.Panel(data, '1986-01-01', '2025-09-30', None, 3)
        for name, p in (('LS design pick', p_of(SEL[f'{u}|LS|design'])),
                        ('LS last walk-forward pick', p_of(SEL[f'{u}|LS|wf10|{2021 if u == "FX" else 2024}'])),
                        ('T3 cell', T3)):
            s = net(P, p)
            for w, a, b in (('2022-01..2024-03', '2022-01-01', '2024-03-31'), ('2024-04..2025-09', '2024-04-01', '2025-09-30')):
                if u == 'METALS' and w.startswith('2022'):
                    continue
                d = cl.stats(s.loc[a:b])
                rows.append(dict(universe=u, series=name, window=w, markets=len(data), sharpe=d['sharpe'], t=d['t'],
                                 sharpe_2x=cl.stats(net(P, p, 2.0).loc[a:b])['sharpe']))
    res = pd.DataFrame(rows)
    res.to_csv('../out/locked_check_results.csv', index=False)
    print(res.round(2).to_string(index=False))


if __name__ == '__main__':
    main()
