"""T2b (PREREG.md): dealer gamma (SqueezeMetrics GEX) x last-half-hour intraday momentum on HistData SPXUSD M1.
Usage: python t2b_gamma.py <raw_spx folder> <root>
HistData SPXUSD labels are New York local time (DST-aware) and mark the bar START (checked: volatility spikes at the
08:30 and 09:30 labels in both January and July). Close at 16:00 = close of the 15:59 bar; 15:30 = close of 15:29."""
import glob
import sys
import zipfile
import numpy as np
import pandas as pd

RAW, ROOT = sys.argv[1], sys.argv[2]
DESIGN, VALID = ('2012-01-01', '2018-12-31'), ('2019-01-01', '2025-12-31')


def load_m1():
    parts = []
    for p in sorted(glob.glob(f'{RAW}/SPXUSD_20*.zip')):
        z = zipfile.ZipFile(p)
        f = [n for n in z.namelist() if n.endswith('.csv')][0]
        d = pd.read_csv(z.open(f), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'])
        d.index = pd.to_datetime(d.t, format='%Y%m%d %H%M%S')
        parts.append(d.c)
    c = pd.concat(parts).sort_index()
    c = c[~c.index.duplicated()]
    med = c.rolling(11, center=True, min_periods=3).median()
    return c.where((c / med - 1).abs() <= 0.01, med)   # bad-tick clipping as in earlier SPXUSD studies


def st(x):
    x = x.dropna()
    return dict(n=len(x), mean_bp=x.mean() * 1e4, t=x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan)


def main():
    c = load_m1()
    tod = c.index.strftime('%H:%M')
    p1529 = c[tod == '15:29']
    p1559 = c[tod == '15:59']
    p1529.index, p1559.index = p1529.index.normalize(), p1559.index.normalize()
    df = pd.DataFrame({'p1529': p1529, 'p1559': p1559}).dropna()
    df = df[df.index.dayofweek < 5]
    df['r_day'] = df.p1529 / df.p1559.shift(1) - 1
    df['r_last'] = df.p1559 / df.p1529 - 1
    gx = pd.read_csv(f'{ROOT}/data/sqz/DIX.csv', parse_dates=['date']).set_index('date').gex
    q = gx.shift(1).rolling(252).quantile(0.2)
    low = (gx < q).where(q.notna())
    df['low_gamma'] = low.shift(1).reindex(df.index)          # GEX of the previous trading day (in the GEX file)
    df['gex_prev'] = gx.shift(1).reindex(df.index)
    df = df.dropna(subset=['r_day', 'r_last', 'low_gamma'])
    # drop days whose previous close is more than 4 calendar days back (data gaps), and half days
    gap = df.index.to_series().diff().dt.days
    df = df[gap <= 4]
    df['gross'] = np.sign(df.r_day) * df.r_last
    rows = []
    for cost_bp in (0.0, 1.0, 2.0):
        df['net'] = df.gross - cost_bp / 1e4
        for win, sp in (('design', DESIGN), ('validation', VALID)):
            w = df.loc[slice(*sp)]
            for grp, sel in (('low_gamma', w.low_gamma == 1), ('other', w.low_gamma == 0), ('all', w.low_gamma.notna())):
                rows.append(dict(cost_bp=cost_bp, window=win, group=grp, **st(w.loc[sel, 'net'])))
    res = pd.DataFrame(rows)
    res.to_csv(f'{ROOT}/out/t2b_results.csv', index=False)
    print(res.round(3).to_string(index=False))
    b = res[res.cost_bp == 1.0].set_index(['window', 'group'])
    d, v, vo = b.loc[('design', 'low_gamma')], b.loc[('validation', 'low_gamma')], b.loc[('validation', 'other')]
    ok = v.mean_bp > 0 and v.t >= 2.0 and v.mean_bp >= 0.5 * d.mean_bp and v.mean_bp > vo.mean_bp
    print(f'\nGATE: validation low-gamma net {v.mean_bp:+.2f} bp (t {v.t:.2f}, n {v.n:.0f}); design {d.mean_bp:+.2f} bp; '
          f'validation other days {vo.mean_bp:+.2f} bp -> {"PASS" if ok else "FAIL"}')
    # mechanical check reported: does low gamma predict a bigger last-half-hour move?
    for win, sp in (('design', DESIGN), ('validation', VALID)):
        w = df.loc[slice(*sp)]
        print(win, 'mean |r_last| bp low/other: %.1f / %.1f' % (w[w.low_gamma == 1].r_last.abs().mean() * 1e4,
                                                              w[w.low_gamma == 0].r_last.abs().mean() * 1e4))


if __name__ == '__main__':
    main()
