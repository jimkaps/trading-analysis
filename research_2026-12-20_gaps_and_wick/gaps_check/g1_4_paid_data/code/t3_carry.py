"""T3 (PREREG.md): commodity curve carry on pysystemtrade free futures data.
Usage: python t3_carry.py selftest | run <nq-es-edge-search folder> <root>
Reuses the cost model, roll-cost and timing conventions of trend_futures/trend_futures.py (imported, not modified)."""
import os
import sys
import numpy as np
import pandas as pd

GROUPS = {
    'Ags': 'CANOLA COCOA COCOA_LDN CORN COTTON2 FEEDCOW LEANHOG LIVECOW MILK OATIES OJ REDWHEAT RICE SOYBEAN SOYMEAL SOYOIL SUGAR11 SUGAR_WHITE WHEAT WHEAT_ICE',
    'Metals': 'COPPER GOLD PALLAD PLAT SILVER',
    'Energy': 'BRENT_W CRUDE_W GASOIL GASOILINE GAS_US HEATOIL',
}
GROUPS = {k: v.split() for k, v in GROUPS.items()}
NAMES = sum(GROUPS.values(), [])
ALIAS = dict(COPPER='COPPER-micro', CRUDE_W='CRUDE_W_micro', GAS_US='GAS_US_mini', GOLD='GOLD_micro', SOYBEAN='SOYBEAN_mini')
DESIGN, VALID, POST12, FRESH = ('1988-01-01', '2006-12-31'), ('2007-01-01', '2024-03-31'), ('2013-01-01', '2024-03-31'), \
    ('2024-04-01', '2025-09-30')


def yearfrac(c):
    c = c.astype('int64') // 100
    return c // 100 + (c % 100) / 12.0


def read_market(folder, file, name, cost):
    adj = pd.read_csv(f'{folder}/adjusted_prices_csv/{file}.csv', parse_dates=['DATETIME']).set_index('DATETIME').price
    mp = pd.read_csv(f'{folder}/multiple_prices_csv/{file}.csv', parse_dates=['DATETIME']).set_index('DATETIME').sort_index()
    f = pd.DataFrame({'adj': adj.sort_index().resample('1D').last()})
    m = mp[['PRICE', 'PRICE_CONTRACT']].resample('1D').last().ffill()
    both = mp.dropna(subset=['PRICE', 'CARRY', 'CARRY_CONTRACT', 'PRICE_CONTRACT'])
    c = both[['CARRY', 'CARRY_CONTRACT', 'PRICE', 'PRICE_CONTRACT']].rename(columns=lambda x: 'c_' + x).resample('1D').last()
    f = f.join(m).join(c).dropna(subset=['adj'])
    f[['PRICE', 'PRICE_CONTRACT']] = f[['PRICE', 'PRICE_CONTRACT']].ffill()
    f = f[f.index.dayofweek < 5].dropna(subset=['PRICE'])
    dt = yearfrac(f.c_PRICE_CONTRACT.fillna(0)) - yearfrac(f.c_CARRY_CONTRACT.fillna(0))
    raw = (f.c_CARRY - f.c_PRICE) / f.c_PRICE / dt.where(dt != 0)
    f['carry'] = raw.where(f.c_PRICE > 0).replace([np.inf, -np.inf], np.nan)
    f.attrs['cost'] = cost
    return f


def prep_panel(data, calendar):
    P = {}
    for name, f in data.items():
        ret = f.adj.diff() / f.PRICE.shift()
        vol = (ret.rolling(60).std() * np.sqrt(252)).clip(lower=0.01)
        sig = f.carry.rolling(63, min_periods=40).mean()
        sig252 = f.carry.rolling(252, min_periods=160).mean()
        mom = np.sign(f.adj - f.adj.shift(252))
        live = pd.Series(np.arange(len(f)) >= 250, index=f.index)
        roll = f.PRICE_CONTRACT.ne(f.PRICE_CONTRACT.shift())
        P[name] = pd.DataFrame(dict(ret=ret, vol=vol, sig=sig, sig252=sig252, mom=mom, live=live, roll=roll))
    panel = {}
    for col, fill in (('ret', 0.0), ('roll', False)):
        panel[col] = pd.DataFrame({n: p[col].reindex(calendar).fillna(fill) for n, p in P.items()})
    for col in ('vol', 'sig', 'sig252', 'mom', 'live'):
        panel[col] = pd.DataFrame({n: p[col].reindex(calendar).ffill(limit=10) for n, p in P.items()})
    panel['live'] = panel['live'].eq(True)
    panel['cost'] = pd.Series({n: f.attrs['cost'] for n, f in data.items()})
    return panel


def month_ends(calendar):
    per = calendar.to_period('M')
    return pd.Series(np.append(per[1:] != per[:-1], False), index=calendar)


def xs_targets(panel, sigcol='sig'):
    sig = panel[sigcol].where(panel['live'])
    inv = 1 / panel['vol']
    w = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    for d in sig.index[month_ends(sig.index)]:
        s = sig.loc[d].dropna()
        s = s[inv.loc[d, s.index].notna()]
        if len(s) < 6:
            continue
        k = len(s) // 3
        r = s.rank(method='first')
        lo, hi = r.index[r <= k], r.index[r > len(s) - k]
        w.loc[d, hi] = 0.5 * inv.loc[d, hi] / len(hi)
        w.loc[d, lo] = -0.5 * inv.loc[d, lo] / len(lo)
    return w


def group_share(panel):
    live = panel['live'] & panel['vol'].notna()
    count = {g: live[[n for n in v if n in live]].sum(axis=1) for g, v in GROUPS.items()}
    ngroups = sum((c > 0).astype(int) for c in count.values())
    share = pd.DataFrame(0.0, index=live.index, columns=live.columns)
    for g, names in GROUPS.items():
        for n in names:
            if n in share:
                share[n] = (1 / (ngroups * count[g])).replace(np.inf, 0).fillna(0)
    return share


def ts_targets(panel, sign_df):
    share = group_share(panel)
    t = (sign_df * share / panel['vol']).where(panel['live'], 0.0).fillna(0.0)
    return t  # run() only reads the month-end rows


def run(panel, targets, mult=1.0):
    """targets: weights set on month-end rows (other rows anything); held from next day, earning the day after."""
    me = month_ends(targets.index)
    decided = targets.where(pd.DataFrame({c: me for c in targets.columns})).ffill().fillna(0.0)
    held = decided.shift(1).fillna(0.0)
    earning = held.shift(1).fillna(0.0)
    turnover = (held - held.shift(1).fillna(0.0)).abs() + 2 * earning.abs() * panel['roll']
    net = earning * panel['ret'] - turnover * panel['cost'] * mult
    return net.sum(axis=1), net


def stats(r):
    r = r.dropna()
    eq = r.cumsum()
    dd = eq - eq.cummax().clip(lower=0)
    return dict(sharpe=r.mean() / r.std() * np.sqrt(252), t=r.mean() / r.std() * np.sqrt(len(r)), ann=r.mean() * 252,
                maxdd=-dd.min(), n_days=len(r))


def selftest():
    """No look-ahead: results to a date unchanged when later data is removed."""
    rng = np.random.default_rng(2)
    idx = pd.bdate_range('2000-01-03', periods=1500)
    data = {}
    for i, n in enumerate(NAMES[:9]):
        p = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx)))), index=idx)
        f = pd.DataFrame({'adj': p, 'PRICE': p, 'PRICE_CONTRACT': idx.year * 10000 + idx.month * 100})
        f['carry'] = rng.normal(0, 0.1, len(idx))
        f.attrs['cost'] = 0.0002
        data[n] = f
    cut = idx[1100]
    full = run(prep_panel(data, idx), xs_targets(prep_panel(data, idx)))[0].loc[:cut]
    short = {}
    for k, f in data.items():
        short[k] = f.loc[:cut].copy()
        short[k].attrs = f.attrs
    p2 = prep_panel(short, idx[idx <= cut])
    trunc = run(p2, xs_targets(p2))[0]
    assert np.allclose(full.values, trunc.values)
    # a market with persistently positive carry and drift should be held long
    print('selftest passed: XS carry has no look-ahead; random-data Sharpe', round(stats(full)['sharpe'], 2))


def main(base, root):
    sys.path.insert(0, os.path.join(base, 'trend_futures'))
    import trend_futures as tf  # noqa: E402  (cost model; data cleaning for SUGAR_WHITE)
    repo = os.path.join(base, 'pst_data', 'repo')
    costs = {n: f.attrs['cost'] for n, f in tf.load(repo).items()}
    data = {}
    for n in NAMES:
        f = read_market(repo + '/data/futures', n, n, costs[n])
        if n == 'SUGAR_WHITE':  # same cleaning as the trend study (PREREG_PARAMS amendment 1), price errors 1989-93
            f = tf.fix_errors(n, f)
            f.attrs['cost'] = costs[n]
        data[n] = f
    cal = pd.bdate_range('1975-01-01', VALID[1])
    panel = prep_panel(data, cal)
    out = {}
    out['XS_base'], bym = run(panel, xs_targets(panel))
    out['XS_double'], _ = run(panel, xs_targets(panel), 2.0)
    out['XS_nocost'], _ = run(panel, xs_targets(panel), 0.0)
    out['XS_sig252'], _ = run(panel, xs_targets(panel, 'sig252'))
    out['TS_base'], _ = run(panel, ts_targets(panel, np.sign(panel['sig'])))
    out['TS_double'], _ = run(panel, ts_targets(panel, np.sign(panel['sig'])), 2.0)
    out['long_only'], _ = run(panel, ts_targets(panel, pd.DataFrame(1.0, index=cal, columns=panel['sig'].columns)))
    out['mom12'], _ = run(panel, ts_targets(panel, panel['mom']))
    scale = {}
    for k, r in out.items():
        fam = k.split('_')[0]
        ref = out['XS_base'] if fam == 'XS' else out['TS_base'] if fam == 'TS' else r
        scale[k] = 0.10 / (ref.loc[slice(*DESIGN)].std() * np.sqrt(252))
    rows = []
    for k, r in out.items():
        for w, sp in (('design', DESIGN), ('validation', VALID), ('2013-2024', POST12)):
            rows.append(dict(series=k, window=w, **stats(r.loc[slice(*sp)] * scale[k])))
    res = pd.DataFrame(rows).set_index(['series', 'window'])
    pd.set_option('display.width', 200)
    print(res.round(3).to_string())
    res.to_csv(root + '/out/t3_results.csv')
    g = lambda s, w: res.loc[(s, w)]  # noqa: E731
    gates = {'1 val sharpe>=0.40': g('XS_base', 'validation').sharpe >= 0.40, '2 val t>=2': g('XS_base', 'validation').t >= 2.0,
             '3 >=half design': g('XS_base', 'validation').sharpe >= 0.5 * g('XS_base', 'design').sharpe,
             '4 double cost>=0.30': g('XS_double', 'validation').sharpe >= 0.30,
             '5 2013-24>=0.30': g('XS_base', '2013-2024').sharpe >= 0.30}
    print(gates, '\nPRIMARY VERDICT:', 'PASS' if all(gates.values()) else 'FAIL')
    tsg = [g('TS_base', 'validation').sharpe >= 0.40, g('TS_base', 'validation').t >= 2.0,
           g('TS_base', 'validation').sharpe >= 0.5 * g('TS_base', 'design').sharpe, g('TS_double', 'validation').sharpe >= 0.30,
           g('TS_base', '2013-2024').sharpe >= 0.30]
    print('secondary TS gates', tsg)
    v = slice(*VALID)
    print('validation corr XS vs long-only %.2f, vs mom12 %.2f; TS vs long-only %.2f, vs mom12 %.2f' % (
        out['XS_base'].loc[v].corr(out['long_only'].loc[v]), out['XS_base'].loc[v].corr(out['mom12'].loc[v]),
        out['TS_base'].loc[v].corr(out['long_only'].loc[v]), out['TS_base'].loc[v].corr(out['mom12'].loc[v])))
    for grp, names in GROUPS.items():
        s = bym[names].sum(axis=1)
        print('XS contribution', grp, {w: round(stats(s.loc[slice(*sp)])['sharpe'], 2) for w, sp in
                                       (('design', DESIGN), ('valid', VALID), ('2013-24', POST12))})
    yearly = (out['XS_base'] * scale['XS_base']).loc['1988':].groupby(lambda x: x.year).sum()
    print('XS yearly %', (yearly * 100).round(1).to_dict())
    yearly.to_csv(root + '/out/t3_yearly.csv')
    held = xs_targets(panel)
    print('markets with a signal at 2024-03 month end:', int(panel['sig'].loc['2024-03-28'].notna().sum()),
          '| median cost bp/side', round(panel['cost'].median() * 1e4, 1))

    # fresh window on updated files (12 commodities), costs carried over
    upd = os.path.join(base, 'pst_data', 'updated', 'data')
    fresh = {}
    for n in NAMES:
        file = ALIAS.get(n, n)
        if os.path.exists(f'{upd}/multiple_prices_csv/{file}.csv'):
            fresh[n] = read_market(upd, file, n, costs[n])
    cal2 = pd.bdate_range('1975-01-01', FRESH[1])
    p2 = prep_panel(fresh, cal2)
    rx, _ = run(p2, xs_targets(p2))
    rt, _ = run(p2, ts_targets(p2, np.sign(p2['sig'])))
    sx = 0.10 / (rx.loc[slice(*DESIGN)].std() * np.sqrt(252))
    st_ = 0.10 / (rt.loc[slice(*DESIGN)].std() * np.sqrt(252))
    print('FRESH (12 markets:', sorted(fresh), ')')
    for lab, r, s in (('XS', rx, sx), ('TS', rt, st_)):
        print(lab, {w: {k: round(v, 3) for k, v in stats(r.loc[slice(*sp)] * s).items()} for w, sp in
                    (('design', DESIGN), ('validation', VALID), ('fresh', FRESH))})


if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        selftest()
    else:
        main(sys.argv[2], sys.argv[3])
