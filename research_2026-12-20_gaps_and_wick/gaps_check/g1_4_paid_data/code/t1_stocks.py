"""T1 (PREREG.md): single-stock anomalies on Open Source Asset Pricing portfolios. Usage: python t1_stocks.py <root>"""
import io
import sys
import zipfile
import numpy as np
import pandas as pd

ROOT = sys.argv[1]
FAST = ['EarningsSurprise', 'EarnSupBig', 'AnnouncementReturn', 'AnalystRevision', 'REV6', 'ShortInterest', 'Mom12m']
SLOW = ['BM', 'EP', 'GP', 'OperProf']
COST = {**{s: 0.30 for s in FAST}, **{s: 0.10 for s in SLOW}}
DESIGN_END, VAL = '2011-12-31', ('2012-01-01', '2025-12-31')


def ff_monthly():
    z = zipfile.ZipFile(f'{ROOT}/data/ff/ff5m.zip')
    txt = z.read(z.namelist()[0]).decode('latin1').splitlines()
    start = next(i for i, l in enumerate(txt) if l.startswith(',Mkt-RF'))
    rows = []
    for l in txt[start + 1:]:
        p = l.split(',')
        if len(p) < 7 or len(p[0].strip()) != 6:
            break
        rows.append(p)
    df = pd.DataFrame(rows, columns=['ym'] + txt[start].split(',')[1:]).set_index('ym').astype(float)
    df.index = pd.to_datetime(df.index, format='%Y%m') + pd.offsets.MonthEnd(0)
    return df


def st(x):
    x = x.dropna()
    return dict(n=len(x), mean=x.mean(), t=x.mean() / x.std() * np.sqrt(len(x)), sharpe=x.mean() / x.std() * np.sqrt(12))


def run(portset, ff, mult=1.0):
    df = pd.read_parquet(f'{ROOT}/data/oap/{portset}.parquet')
    df = df[df.signalname.isin(COST)]
    df['date'] = pd.to_datetime(df.date) + pd.offsets.MonthEnd(0)
    doc = pd.read_csv(f'{ROOT}/data/oap/signal_doc.csv').set_index('Acronym')
    rows = []
    for s in COST:
        d = df[df.signalname == s].pivot(index='date', columns='port', values='ret')
        ls = d['LS'] - COST[s] * mult
        nums = sorted(c for c in d.columns if c != 'LS')
        sign = doc.loc[s, 'Sign']
        long_leg = d[nums[-1]] if sign > 0 else d[nums[0]]
        mkt = (ff['Mkt-RF'] + ff['RF']).reindex(d.index)
        lo = long_leg - mkt - COST[s] * mult / 2
        for lab, ser in (('LS', ls), ('long_minus_mkt', lo)):
            des, val, rec = st(ser.loc[:DESIGN_END]), st(ser.loc[VAL[0]:VAL[1]]), st(ser.loc['2018-01-01':VAL[1]])
            rows.append(dict(portset=portset, signal=s, version=lab, cost_mult=mult, start=str(ser.dropna().index[0].date()),
                             des_mean=des['mean'], des_t=des['t'], val_mean=val['mean'], val_t=val['t'],
                             val_sharpe=val['sharpe'], rec_mean=rec['mean'], rec_t=rec['t'], val_n=val['n']))
    return pd.DataFrame(rows)


def main():
    ff = ff_monthly()
    res = pd.concat([run(p, ff, m) for p in ('ex_nyse_p20_me', 'deciles_vw') for m in (1.0, 2.0)])
    res.to_csv(f'{ROOT}/out/t1_results.csv', index=False)
    pd.set_option('display.width', 250)
    print(res.round(3).to_string(index=False))
    prim = res[(res.portset == 'ex_nyse_p20_me') & (res.cost_mult == 1.0)]
    ls = prim[prim.version == 'LS'].set_index('signal')
    lo = prim[prim.version == 'long_minus_mkt'].set_index('signal')
    ls['pass'] = (ls.val_mean > 0) & (ls.val_t >= 2.0) & (ls.val_mean >= 0.5 * ls.des_mean)
    ls['bonf_t2.8'] = ls.val_t >= 2.8
    ls['long_only_t'] = lo.val_t
    print('\nGATE (primary, base cost, LS):')
    print(ls[['des_mean', 'des_t', 'val_mean', 'val_t', 'pass', 'bonf_t2.8', 'long_only_t']].round(3).to_string())
    key = [s for s in FAST if s != 'Mom12m']
    ok = [s for s in key if ls.loc[s, 'pass'] and ls.loc[s, 'long_only_t'] >= 2.0]
    print('Gap-1 verdict:', 'PROMISING ' + str(ok) if ok else 'NOT PROMISING (no PEAD/analyst/SI signal passes LS and long-only)')
    ls.to_csv(f'{ROOT}/out/t1_gate.csv')


if __name__ == '__main__':
    main()
