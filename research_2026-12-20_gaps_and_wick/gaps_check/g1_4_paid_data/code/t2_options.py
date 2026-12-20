"""T2 (PREREG.md): Cboe option-strategy benchmark indices vs equity, net of a cost haircut. Usage: python t2_options.py <root>"""
import sys
import zipfile
import numpy as np
import pandas as pd

ROOT = sys.argv[1]
LEGS_PER_YEAR = dict(PUT=12, BXM=12, BXMD=12, PPUT=12, CLL=24, WPUT=52, BFLY=96, CNDR=96)  # in units of h
DESIGN_END, VAL = '2011-12-31', ('2012-01-01', '2026-09-30')  # Fama-French daily data ends 2026-09-30


def ff_daily():
    z = zipfile.ZipFile(f'{ROOT}/data/ff/ff5.zip')
    txt = z.read(z.namelist()[0]).decode('latin1').splitlines()
    start = next(i for i, l in enumerate(txt) if l.startswith(',Mkt-RF'))
    rows = [l.split(',') for l in txt[start + 1:] if len(l.split(',')) >= 7 and len(l.split(',')[0].strip()) == 8]
    df = pd.DataFrame(rows, columns=['d'] + txt[start].split(',')[1:]).set_index('d').astype(float) / 100
    df.index = pd.to_datetime(df.index, format='%Y%m%d')
    return df


def load_idx(s):
    d = pd.read_csv(f'{ROOT}/data/cboe/{s}_History.csv')
    d['DATE'] = pd.to_datetime(d.DATE, format='%m/%d/%Y')
    p = d.set_index('DATE').iloc[:, -1].sort_index()
    p = p[~p.index.duplicated(keep='last')]
    return p[p > 0]


def stats(ex, mkt):
    ex, mkt = ex.dropna(), mkt.reindex(ex.dropna().index)
    X = np.column_stack([np.ones(len(ex)), mkt.values])
    b, *_ = np.linalg.lstsq(X, ex.values, rcond=None)
    resid = ex.values - X @ b
    s2 = resid @ resid / (len(ex) - 2)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return dict(n=len(ex), ann_ex=ex.mean() * 12, sharpe=ex.mean() / ex.std() * np.sqrt(12),
                alpha_ann=b[0] * 12, alpha_t=b[0] / se[0], beta=b[1],
                maxdd=float(-(np.log1p(ex).cumsum() - np.log1p(ex).cumsum().cummax()).min()))


def main():
    ff = ff_daily()
    rf_m = (1 + ff.RF).resample('ME').prod() - 1
    mkt_m = (1 + ff['Mkt-RF'] + ff.RF).resample('ME').prod() - 1
    mex = mkt_m - rf_m
    rows = []
    for s, legs in LEGS_PER_YEAR.items():
        p = load_idx(s)
        r = p.resample('ME').last().pct_change().dropna()
        r = r.loc[:VAL[1]]
        if s in ('PUT',):   # the free PUT CSV has only 7 points before 2007; start where monthly data is continuous
            r = r.loc['2007-01-01':]
        for mult, h in (('none', 0.0), ('base', 0.0001), ('double', 0.0002)):
            net = r - legs * h / 12
            ex = (net - rf_m.reindex(net.index)).dropna()
            for win, sl in (('design', slice(None, DESIGN_END)), ('validation', slice(*VAL))):
                e = ex.loc[sl]
                if len(e) < 24:
                    continue
                rows.append(dict(index=s, cost=mult, window=win, start=str(e.index[0].date()), **stats(e, mex)))
    for win, sl in (('design', slice('1986-07-01', DESIGN_END)), ('validation', slice(*VAL))):
        rows.append(dict(index='MKT(FF)', cost='none', window=win, **stats(mex.loc[sl], mex)))
    res = pd.DataFrame(rows)
    res.to_csv(f'{ROOT}/out/t2_results.csv', index=False)
    pd.set_option('display.width', 250)
    print(res.round(3).to_string(index=False))
    b = res[res.cost == 'base'].set_index(['index', 'window'])
    print('\nGATE (base cost): validation alpha t >= 2 and >= half design alpha')
    for s in LEGS_PER_YEAR:
        d, v = b.loc[(s, 'design')], b.loc[(s, 'validation')]
        ok = v.alpha_t >= 2.0 and v.alpha_ann >= 0.5 * d.alpha_ann
        print(f'{s:5s} design alpha {d.alpha_ann:+.3f} (t {d.alpha_t:.2f})  validation alpha {v.alpha_ann:+.3f} '
              f'(t {v.alpha_t:.2f}) beta {v.beta:.2f} Sharpe {v.sharpe:.2f}  -> {"PASS" if ok else "FAIL"}')


if __name__ == '__main__':
    main()
