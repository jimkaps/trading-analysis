"""Selection by plateau on design, one-shot validation, walk-forward 2012+/2019+ (PREREG.md), from grid aggregates."""
import json
import numpy as np
import pandas as pd
import carrylib as cl

OUT = '../out'


def parse(keys):
    rows = []
    for k in keys:
        m, L, sm, nm, q, reb, wt, pvt, ne = k.split('|')
        rows.append(dict(key=k, mode=m, L=int(L[1:]), smooth=sm, norm=nm, q=float(q[1:]), reb=reb, wt=wt, pvt=pvt,
                         neutral=ne == 'N'))
    df = pd.DataFrame(rows)
    df['Li'] = df.L.map({v: i for i, v in enumerate(cl.L_GRID)})
    df['qi'] = df.q.map({v: i for i, v in enumerate([0.2, 0.33, 0.5])})
    return df


def neighbours(df):
    cat = ['mode', 'smooth', 'norm', 'reb', 'wt', 'pvt', 'neutral']
    nb = [None] * len(df)
    for _, g in df.groupby(cat):
        pos = {(r.Li, r.qi): i for i, r in zip(g.index, g.itertuples())}
        for (li, qi), i in pos.items():
            nb[i] = [pos[(a, b)] for a in (li - 1, li, li + 1) for b in (qi - 1, qi, qi + 1) if (a, b) in pos]
    return nb


def plateau(sh, nb):
    return np.array([np.nanmedian(sh[n]) if np.isfinite(sh[n]).any() else np.nan for n in nb])


def pick(sh, nb, mask):
    pl = plateau(sh, nb)
    pl = np.where(mask, pl, np.nan)
    return int(np.nanargmax(pl)), pl


def window_start(first_active):
    t = pd.Timestamp(first_active)
    return max(1988, t.year + (0 if t.month == 1 and t.day <= 7 else 1))


def main():
    rows, sel, wf_rows = [], {}, []
    for u in cl.ORDER:
        z = np.load(f'{OUT}/grid_{u}.npz')
        A, keys = z['A'], z['keys']
        df = parse(keys)
        nb = neighbours(df)
        d0, d1 = window_start(str(z['first_active'])), 2006
        vend = 2021 if u == 'FX' else 2024
        sh_d, t_d, _ = cl.agg_sharpe(A, d0, d1)
        sh_v, t_v, _ = cl.agg_sharpe(A, 2007, vend)
        sh_v2, _, _ = cl.agg_sharpe(A, 2007, vend, 2.0)
        for mode in ('LS', 'LO'):
            mask = (df['mode'] == mode).values
            i, pl = pick(sh_d, nb, mask)
            best = int(np.nanargmax(np.where(mask, sh_d, np.nan)))
            s12, t12, _ = cl.agg_sharpe(A[i], 2012, vend)
            s19, t19, _ = cl.agg_sharpe(A[i], 2019, vend)
            s12x, _, _ = cl.agg_sharpe(A[i], 2012, vend, 2.0)
            s19x, _, _ = cl.agg_sharpe(A[i], 2019, vend, 2.0)
            nbv = sh_v[nb[i]]
            r = dict(universe=u, mode=mode, design=f'{d0}-{d1}', valid=f'2007-{vend}', n_cells=int(mask.sum()),
                     pick=keys[i], d_sh=sh_d[i], d_plateau=pl[i], v_sh=sh_v[i], v_t=t_v[i], v_sh_2x=sh_v2[i],
                     nb_pos=f'{int((nbv > 0).sum())}/{len(nbv)}', nb_v_median=np.nanmedian(nbv),
                     fix12_sh=s12, fix12_t=t12, fix12_2x=s12x, fix19_sh=s19, fix19_t=t19, fix19_2x=s19x,
                     best_cell=keys[best], best_d_sh=sh_d[best], best_v_sh=sh_v[best],
                     all_v_median=np.nanmedian(sh_v[mask]), all_v_pos=np.mean(sh_v[mask] > 0),
                     all_d_median=np.nanmedian(sh_d[mask]), sd_d_sharpe_daily=np.nanstd(sh_d[mask] / np.sqrt(252)))
            sel[f'{u}|{mode}|design'] = keys[i]
            # walk-forward
            for wlen in (10, 5):
                acc = {2012: np.zeros(6), 2019: np.zeros(6)}
                acc2 = {2012: np.zeros(6), 2019: np.zeros(6)}
                picks = []
                for Y in range(2012, vend + 1):
                    w0 = max(Y - wlen, window_start(str(z['first_active'])))
                    shw, _, _ = cl.agg_sharpe(A, w0, Y - 1)
                    j, plw = pick(shw, nb, mask)
                    picks.append(keys[j])
                    ya = A[j, :, Y - 1986]
                    sy, _, _ = cl.agg_sharpe(A[j], Y, Y)
                    wf_rows.append(dict(universe=u, mode=mode, wlen=wlen, year=Y, pick=keys[j], train_plateau=plw[j],
                                        oos_sh=sy))
                    for s in (2012, 2019):
                        if Y >= s:
                            acc[s] += ya
                    sel[f'{u}|{mode}|wf{wlen}|{Y}'] = keys[j]
                for s in (2012, 2019):
                    B = acc[s][:, None]
                    a1, b1, _ = cl.agg_sharpe(B, 1986, 1986)
                    a2, _, _ = cl.agg_sharpe(B, 1986, 1986, 2.0)
                    r[f'wf{wlen}_{s}_sh'], r[f'wf{wlen}_{s}_t'], r[f'wf{wlen}_{s}_2x'] = float(a1), float(b1), float(a2)
                r[f'wf{wlen}_n_distinct'] = len(set(picks))
                r[f'wf{wlen}_last'] = picks[-1]
            # all-cell medians on the recent windows (does the choice matter?)
            for s in (2012, 2019):
                shs, _, _ = cl.agg_sharpe(A, s, vend)
                r[f'all_{s}_median'] = np.nanmedian(shs[mask])
                r[f'all_{s}_pos'] = np.mean(shs[mask] > 0)
            rows.append(r)
    res = pd.DataFrame(rows)
    res.to_csv(f'{OUT}/summary.csv', index=False)
    pd.DataFrame(wf_rows).to_csv(f'{OUT}/walkforward_picks.csv', index=False)
    json.dump(sel, open(f'{OUT}/selections.json', 'w'), indent=0)
    pd.set_option('display.width', 250, 'display.max_columns', 80, 'display.max_colwidth', 60)
    cols = ['universe', 'mode', 'design', 'pick', 'd_sh', 'd_plateau', 'v_sh', 'v_t', 'v_sh_2x', 'nb_pos',
            'fix12_sh', 'fix19_sh', 'wf10_2012_sh', 'wf10_2012_t', 'wf10_2012_2x', 'wf10_2019_sh', 'wf10_2019_t',
            'wf10_2019_2x', 'wf5_2012_sh', 'wf5_2019_sh']
    print(res[cols].round(2).to_string(index=False))
    print()
    print(res[['universe', 'mode', 'best_cell', 'best_d_sh', 'best_v_sh', 'all_d_median', 'all_v_median', 'all_v_pos',
               'all_2012_median', 'all_2012_pos', 'all_2019_median', 'all_2019_pos', 'wf10_n_distinct',
               'wf10_last']].round(2).to_string(index=False))


if __name__ == '__main__':
    main()
