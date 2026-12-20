"""Series-level results for the selected variants: deflated Sharpe, reference cells, long-only vs benchmark,
walk-forward OOS series, micro subsets (continuous and whole contracts), and the one-shot fresh check on unlocked
markets. Usage: python series.py main | micro | fresh"""
import json
import sys
import warnings
import numpy as np
import pandas as pd
from scipy import stats as st
import carrylib as cl

warnings.filterwarnings('ignore')
OUT = '../out'
SEL = json.load(open(f'{OUT}/selections.json'))
SUM = pd.read_csv(f'{OUT}/summary.csv').set_index(['universe', 'mode'])
T3 = dict(mode='LS', L=63, smooth='SMA', norm='raw', q=1 / 3, reb='M', wt='iv', pvt='static', neutral=False)
TSREF = dict(T3, mode='TS')
BENCH = dict(T3, mode='LO', q=1.0)


def p_of(key):
    m, L, sm, nm, q, reb, wt, pvt, ne = key.split('|')
    q = float(q[1:])
    return dict(mode=m, L=int(L[1:]), smooth=sm, norm=nm, q=1 / 3 if abs(q - 0.33) < 1e-6 else q, reb=reb, wt=wt,
                pvt=pvt, neutral=ne == 'N')


def windows(u):
    end = cl.FX_END if u in ('FX', 'MICRO_FX') else cl.REPO_END
    d0 = SUM.loc[(cl.MICRO_PARENT.get(u, u), 'LS'), 'design'].split('-')[0]
    return {'design': (d0, '2006-12-31'), 'valid': ('2007-01-01', end), '2012+': ('2012-01-01', end),
            '2019+': ('2019-01-01', end)}


def net(P, p, mult=1.0):
    g, c = P.run(p)
    return pd.Series(g - mult * c, index=P.cal)


def wf_series(P, u_parent, mode, wlen=10, mult=1.0, end_year=None):
    """Concatenated walk-forward OOS series: year Y traded with the variant chosen on the trailing window."""
    end_year = end_year or (2021 if u_parent == 'FX' else 2024)
    parts, cache = [], {}
    for Y in range(2012, end_year + 1):
        k = SEL[f'{u_parent}|{mode}|wf{wlen}|{Y}']
        if k not in cache:
            cache[k] = net(P, p_of(k), mult)
        parts.append(cache[k].loc[str(Y)])
    return pd.concat(parts)


def dsr(r, n_trials, sd_sr_daily):
    r = r.dropna()
    sr = r.mean() / r.std()
    T = len(r)
    sk, ku = st.skew(r), st.kurtosis(r, fisher=False)
    emc = 0.5772156649
    sr0 = sd_sr_daily * ((1 - emc) * st.norm.ppf(1 - 1 / n_trials) + emc * st.norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    return st.norm.cdf(z), sr0 * np.sqrt(252)


def fmt(s):
    d = cl.stats(s)
    return f"{d['sharpe']:.2f} (t {d['t']:.2f})" if np.isfinite(d['sharpe']) else 'n/a'


def alpha_t(lo, bench):
    df = pd.concat([lo, bench], axis=1).dropna()
    df = df[(df.iloc[:, 0] != 0) | (df.iloc[:, 1] != 0)]
    if len(df) < 100:
        return np.nan, np.nan
    X = np.column_stack([np.ones(len(df)), df.iloc[:, 1].values])
    b, res, *_ = np.linalg.lstsq(X, df.iloc[:, 0].values, rcond=None)
    e = df.iloc[:, 0].values - X @ b
    se = np.sqrt(e.var(ddof=2) * np.linalg.inv(X.T @ X)[0, 0])
    return b[0] * 252, b[0] / se


def main():
    rows, yearly = [], {}
    total = sum(SUM.n_cells)
    for u in cl.ORDER:
        data = cl.load_universe(u)
        P = cl.make_panel(u, data)
        W = windows(u)
        sel_ls, sel_lo = SEL[f'{u}|LS|design'], SEL[f'{u}|LO|design']
        series = {'LS design pick': net(P, p_of(sel_ls)), 'LS design pick 2x': net(P, p_of(sel_ls), 2.0),
                  'LS walk-forward (10y)': wf_series(P, u, 'LS'), 'LS walk-forward 2x': wf_series(P, u, 'LS', mult=2.0),
                  'LS walk-forward (5y)': wf_series(P, u, 'LS', 5),
                  'T3 cell (63d, thirds, monthly)': net(P, T3), 'TS sign of 63d carry': net(P, TSREF),
                  'LO design pick': net(P, p_of(sel_lo)), 'LO walk-forward (10y)': wf_series(P, u, 'LO'),
                  'long-all benchmark': net(P, BENCH)}
        for name, s in series.items():
            r = dict(universe=u, series=name)
            for w, (a, b) in W.items():
                r[w] = fmt(s.loc[a:b])
            rows.append(r)
        yearly[u] = (series['LS walk-forward (10y)'].groupby(lambda x: x.year).sum() /
                     series['LS walk-forward (10y)'].std() / np.sqrt(252) * 0.10)  # in units of a 10%-vol book
        # deflated Sharpe of the LS design pick on design
        a, b = W['design']
        sd = SUM.loc[(u, 'LS'), 'sd_d_sharpe_daily']
        d1, sr0a = dsr(series['LS design pick'].loc[a:b], SUM.loc[(u, 'LS'), 'n_cells'], sd)
        d2, sr0b = dsr(series['LS design pick'].loc[a:b], total, sd)
        lo_a = {w: alpha_t(series['LO design pick'].loc[x:y], series['long-all benchmark'].loc[x:y])
                for w, (x, y) in W.items() if w != 'design'}
        rows.append(dict(universe=u, series='DSR of LS design pick (design window)',
                         design=f'DSR {d1:.2f} (N={SUM.loc[(u, "LS"), "n_cells"]}, SR0 {sr0a:.2f}); '
                                f'DSR {d2:.2f} (N={total}, SR0 {sr0b:.2f})'))
        rows.append(dict(universe=u, series='LO design pick alpha vs long-all (ann, t)',
                         **{w: f'{v[0] * 100:.1f}% (t {v[1]:.2f})' for w, v in lo_a.items()}))
        print(u, 'done', flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f'{OUT}/series_results.csv', index=False)
    pd.DataFrame(yearly).round(3).to_csv(f'{OUT}/wf10_LS_yearly.csv')
    pd.set_option('display.width', 250, 'display.max_colwidth', 70, 'display.max_rows', 200)
    print(res.fillna('').to_string(index=False))
    print(pd.DataFrame(yearly).round(3).to_string())


# ------------------------------------------------------------------ micro
MICRO_SECT = {'ENERGY': ['CRUDE_W_micro', 'GAS_US_mini', 'GASOILINE_micro'],
              'GRAINS': ['CORN_mini', 'WHEAT_mini', 'SOYBEAN_mini'], 'METALS': ['GOLD_micro', 'COPPER-micro']}


def micro_panel(u, folder=cl.REPO, alias=None, end=cl.REPO_END):
    data = {}
    for n in cl.MICRO[u]:
        f = (alias or {}).get(n, n)
        if folder == cl.UPD and (n in cl.METALS_ALL | cl.FX_ALL):
            continue  # locked
        data[n] = cl.read_market(n, folder, f, end=end, cost_name=n)
    groups = MICRO_SECT if u == 'MICRO_COM' else None
    return data, cl.Panel(data, '1986-01-01', end, groups, 4 if u != 'US_BONDS4' else 4)


def integer_sim(P, data, p, capital, scale):
    """Whole contracts: n = round(scale * weight * capital / (price * pointsize)) set when target weights change."""
    cfg, spread = cl.config()
    g, c, held = P.run(p, return_held=True)
    names = P.names
    price = np.column_stack([data[n].PRICE.reindex(P.cal).ffill().values for n in names])
    adj = np.column_stack([data[n].adj.reindex(P.cal).ffill().values for n in names])
    ps = np.array([cfg.loc[n].Pointsize for n in names])
    per_contract = np.array([spread[n] * cfg.loc[n].Pointsize + max(cfg.loc[n].PerBlock, cfg.loc[n].PerTrade)
                             for n in names])
    T, N = held.shape
    n_c = np.zeros((T, N))
    change = np.r_[True, np.any(np.abs(np.diff(held, axis=0)) > 1e-12, axis=1)]
    cur = np.zeros(N)
    for t in range(T):
        if change[t]:
            with np.errstate(invalid='ignore', divide='ignore'):
                x = scale * held[t] * capital / (price[t] * ps)
            cur = np.round(np.nan_to_num(x))
        n_c[t] = cur
    dadj = np.vstack([np.zeros((1, N)), np.diff(np.nan_to_num(adj), axis=0)])
    prev = np.vstack([np.zeros((1, N)), n_c[:-1]])
    pnl = (prev * dadj * ps).sum(1)
    cost = (np.abs(n_c - prev) * per_contract).sum(1) + (2 * np.abs(prev) * P.roll * per_contract).sum(1)
    flat = np.mean(np.abs(n_c[np.abs(held).sum(1) > 0]).sum(1) == 0)
    return pd.Series((pnl - cost) / capital, index=P.cal), flat


def micro():
    cfg, _ = cl.config()
    rows, ctab = [], []
    for u in ['MICRO_COM', 'MICRO_EQ', 'MICRO_FX', 'US_BONDS4']:
        parent = cl.MICRO_PARENT[u]
        data, P = micro_panel(u)
        W = windows(u)
        for n in P.names:
            f = data[n]
            r = (f.adj.diff() / f.PRICE.shift()).loc['2023-04-01':cl.REPO_END]
            px = f.PRICE.loc[:cl.REPO_END].iloc[-1]
            ctab.append(dict(set=u, market=n, pointsize=cfg.loc[n].Pointsize, notional_usd=px * cfg.loc[n].Pointsize,
                             ann_vol=r.std() * np.sqrt(252), usd_vol_per_contract=px * cfg.loc[n].Pointsize * r.std() * np.sqrt(252),
                             cost_bp_side=f.attrs['cost'] * 1e4, data_until=str(f.index[-1].date())))
        variants = {'T3 cell': T3, 'parent LS design pick': p_of(SEL[f'{parent}|LS|design'])}
        series = {k: net(P, v) for k, v in variants.items()}
        series['parent LS walk-forward (10y)'] = wf_series(P, parent, 'LS')
        series['T3 cell 2x'] = net(P, T3, 2.0)
        series['parent LS walk-forward 2x'] = wf_series(P, parent, 'LS', mult=2.0)
        series['long-all benchmark'] = net(P, BENCH)
        for name, s in series.items():
            rows.append(dict(set=u, series=name, **{w: fmt(s.loc[a:b]) for w, (a, b) in W.items()}))
        # whole contracts for the T3 cell: scale so the continuous version has 10% vol over 2007+
        g, c = P.run(T3)
        cont = pd.Series(g - c, index=P.cal)
        scale = 0.10 / (pd.Series(g, index=P.cal).loc['2007':].std() * np.sqrt(252))
        for cap in (25_000, 50_000, 100_000, 250_000):
            s, flat = integer_sim(P, data, T3, cap, scale)
            corr = s.loc['2012':].corr(cont.loc['2012':])
            rows.append(dict(set=u, series=f'T3 cell, whole contracts ${cap // 1000}k (flat {flat:.0%}, corr {corr:.2f})',
                             **{w: fmt(s.loc[a:b]) for w, (a, b) in W.items() if w != 'design'}))
        print(u, 'done', flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f'{OUT}/micro_results.csv', index=False)
    ct = pd.DataFrame(ctab)
    ct.round(3).to_csv(f'{OUT}/micro_contracts.csv', index=False)
    pd.set_option('display.width', 250, 'display.max_colwidth', 70, 'display.max_rows', 200)
    print(res.fillna('').to_string(index=False))
    print(ct.round(2).to_string(index=False))


# ------------------------------------------------------------------ fresh (one shot, unlocked markets only)
ALIAS = {'CRUDE_W': 'CRUDE_W_micro', 'GAS_US': 'GAS_US_mini', 'SOYBEAN': 'SOYBEAN_mini', 'KOSPI': 'KOSPI_mini',
         'NASDAQ': 'NASDAQ_micro', 'SP500': 'SP500_micro'}


def fresh():
    import os
    rows = []
    F0, F1 = '2024-04-01', '2025-09-30'
    for u in ['ALLCOM', 'ENERGY', 'GRAINS', 'LIVESTOCK', 'BONDS', 'EQUITY']:
        data = {}
        for n in cl.UNIVERSES[u]:
            if n in cl.METALS_ALL | cl.FX_ALL:
                continue  # locked window: never loaded
            f = ALIAS.get(n, n)
            if os.path.exists(f'{cl.UPD}/multiple_prices_csv/{f}.csv'):
                data[n] = cl.read_market(n, cl.UPD, f, end=F1)
        if len(data) < 3:
            rows.append(dict(universe=u, markets=len(data), note='fewer than 3 unlocked markets in the update: not computable'))
            continue
        groups = {k: v for k, v in cl.SECTORS.items() if k != 'METALS'} if u == 'ALLCOM' else None
        P = cl.Panel(data, '1986-01-01', F1, groups, 3)
        Prepo = cl.Panel({n: cl.read_market(n) for n in data}, '1986-01-01', cl.REPO_END, groups, 3)
        for name, k in (('LS design pick', SEL[f'{u}|LS|design']), ('LS last walk-forward pick (2024)', SEL[f'{u}|LS|wf10|2024']),
                        ('T3 cell', None)):
            p = T3 if k is None else p_of(k)
            s, s2 = net(P, p), net(P, p, 2.0)
            chk = s.loc['2015':cl.REPO_END].corr(net(Prepo, p).loc['2015':cl.REPO_END])
            d = cl.stats(s.loc[F0:F1])
            rows.append(dict(universe=u, markets=len(data), series=name, variant=k or 'T3', sharpe=d['sharpe'], t=d['t'],
                             ann_at_10vol=s.loc[F0:F1].mean() * 252 / (s.loc['2007':cl.REPO_END].std() * np.sqrt(252)) * 0.10,
                             sharpe_2x=cl.stats(s2.loc[F0:F1])['sharpe'], corr_update_vs_repo_2015_24=chk,
                             names=' '.join(data)))
        print(u, 'done', flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f'{OUT}/fresh_results.csv', index=False)
    pd.set_option('display.width', 250, 'display.max_colwidth', 80)
    print(res.round(2).to_string(index=False))


if __name__ == '__main__':
    {'main': main, 'micro': micro, 'fresh': fresh}[sys.argv[1]]()
