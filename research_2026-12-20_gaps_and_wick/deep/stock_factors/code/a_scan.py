"""Part A (PREREG.md): scan all OSAP signals, label by era, walk-forward selection vs hindsight.
Usage: python -I a_scan.py <deep_folder> <g1_4_folder>"""
import sys, io, zipfile
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis

sys.stdout.reconfigure(encoding='utf8')
ROOT, G1 = sys.argv[1], sys.argv[2]
# POST-HOC option (data-quality, not performance): argv[3] = comma list of signals to exclude, argv[4] = output suffix
EXCL = sys.argv[3].split(',') if len(sys.argv) > 3 else []
SUF = sys.argv[4] if len(sys.argv) > 4 else ''
OUT = f'{ROOT}/out'
ERAS = {'FULL': ('1963-07-01', '2025-12-31'), 'E2012': ('2012-01-01', '2025-12-31'), 'E2019': ('2019-01-01', '2025-12-31')}
HLZ, BONF = 3.0, norm.ppf(1 - 0.025 / 212)


def ff_monthly():
    z = zipfile.ZipFile(f'{G1}/data/ff/ff5m.zip')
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


def turnover(doc):
    T = {}
    for s, r in doc.iterrows():
        pp, cat = r['Portfolio Period'], r['Cat.Data']
        if pp == 1:
            T[s] = 0.20 if cat == 'Accounting' else (0.25 if cat == '13F' else 0.50)
        else:
            T[s] = {3: 0.25, 6: 0.12, 12: 0.06, 36: 0.02}.get(pp, 0.50)
    return pd.Series(T)


def cvec(idx, ew):
    y = idx.year
    a, b, c = (0.30, 0.20, 0.15) if ew else (0.20, 0.10, 0.05)
    return pd.Series(np.where(y < 2000, a, np.where(y < 2012, b, c)), index=idx)


def build():
    doc = pd.read_csv(f'{G1}/data/oap/signal_doc.csv').set_index('Acronym')
    T = turnover(doc)
    ff = ff_monthly()
    mkt = ff['Mkt-RF'] + ff['RF']
    panels = {}
    for f, ew in (('ex_nyse_p20_me', True), ('deciles_vw', False)):
        d = pd.read_parquet(f'{G1}/data/oap/{f}.parquet')
        d['date'] = pd.to_datetime(d.date) + pd.offsets.MonthEnd(0)
        d = d[d.date >= '1963-07-01']
        p = d.pivot_table(index='date', columns=['signalname', 'port'], values='ret')
        sigs = sorted(set(p.columns.get_level_values(0)) - set(EXCL))
        c = cvec(p.index, ew)
        if f == 'ex_nyse_p20_me':
            gross = pd.DataFrame({s: p[(s, 'LS')] for s in sigs})
            cost = pd.DataFrame({s: 2 * 2 * T[s] * c + 0.04 for s in sigs})
            panels['V1_LS_ex'] = (gross, cost, 2)
        else:
            m = mkt.reindex(p.index)
            gls = pd.DataFrame({s: p[(s, 'LS')] for s in sigs})
            panels['V2_LS_vw'] = (gls, pd.DataFrame({s: 2 * 2 * T[s] * c + 0.04 for s in sigs}), 2)
            top = {s: max(x for x in p[s].columns if x != 'LS') for s in sigs}
            glo = pd.DataFrame({s: p[(s, top[s])] - m for s in sigs})
            lc = pd.DataFrame({s: 2 * T[s] * c for s in sigs})
            panels['V3_LO_vw'] = (glo, lc, 1)
            sec = {s: sorted(x for x in p[s].columns if x != 'LS')[-2] for s in sigs}
            gq = pd.DataFrame({s: (p[(s, top[s])] + p[(s, sec[s])]) / 2 - m for s in sigs})
            panels['V4_LO_vwq'] = (gq, lc, 1)
    for k in panels:  # align cost NaN with returns
        g, cst, legs = panels[k]
        panels[k] = (g, cst.where(g.notna()), legs)
    return panels, doc, T


def stats(x):
    x = x.dropna()
    n = len(x)
    if n < 24:
        return dict(n=n, mean=np.nan, t=np.nan, sr=np.nan)
    sd = x.std()
    return dict(n=n, mean=x.mean(), t=x.mean() / sd * np.sqrt(n), sr=x.mean() / sd * np.sqrt(12))


def dsr(x, sr_trials_m, N):
    """Deflated Sharpe ratio of series x (monthly), given monthly Sharpe of all trials."""
    x = x.dropna()
    T_ = len(x)
    sr = x.mean() / x.std()
    V = np.nanvar(sr_trials_m)
    g = 0.5772156649
    sr0 = np.sqrt(V) * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * np.e)))
    sk, ku = skew(x), kurtosis(x, fisher=False)
    z = (sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    return norm.cdf(z), sr0 * np.sqrt(12)


def walk_forward(net, cost_unit, legs, W, K, mult):
    """net: wide net returns; cost_unit: one-way cost per unit (for switching cost)."""
    rets = []
    prev = set()
    for Y in range(2012, 2026):
        win = net.loc[f'{Y - W}-01-01':f'{Y - 1}-12-31']
        minn = 10 if W == 1 else 48
        cnt = win.notna().sum()
        hold = net.loc[f'{Y}-01-01':f'{Y}-12-31']
        ok = cnt[cnt >= minn].index.intersection(hold.columns[hold.notna().any()])
        sc = (win[ok].mean() / win[ok].std()).dropna().sort_values(ascending=False)
        pick = list(sc.index[:K])
        r = hold[pick].mean(axis=1)
        changes = len(set(pick) ^ prev) if prev else len(pick)
        sw = changes / K * legs * cost_unit.loc[hold.index[0]] * mult
        r.iloc[0] -= sw
        prev = set(pick)
        rets.append(r)
    return pd.concat(rets)


def main():
    panels, doc, T = build()
    rows, wf_rows, top_rows = [], [], []
    wf_series = {}
    for v, (g, cst, legs) in panels.items():
        ew = v.startswith('V1')
        cu = cvec(g.index, ew)
        for mult in (1, 2):
            net = g - cst * mult
            for s in net.columns:
                rec = dict(version=v, cost_mult=mult, signal=s, T=T.get(s, np.nan), cat=doc.loc[s, 'Cat.Data'],
                           year=doc.loc[s, 'Year'], start=str(net[s].first_valid_index().date()))
                for e, (a, b) in ERAS.items():
                    st = stats(net[s].loc[a:b])
                    gs = stats(g[s].loc[a:b])
                    rec.update({f'{e}_n': st['n'], f'{e}_gross': gs['mean'], f'{e}_net': st['mean'],
                                f'{e}_t': st['t'], f'{e}_sr': st['sr']})
                rows.append(rec)
            # walk-forward configs
            cfgs = [(10, 10, 'PRIMARY'), (5, 5, ''), (5, 10, ''), (5, 20, ''), (10, 5, ''), (10, 20, ''), (1, 10, 'factor_mom')]
            for W, K, tag in cfgs:
                r = walk_forward(net, cu, legs, W, K, mult)
                wf_series[(v, mult, W, K)] = r
                for e in ('E2012', 'E2019'):
                    st = stats(r.loc[ERAS[e][0]:ERAS[e][1]])
                    wf_rows.append(dict(version=v, cost_mult=mult, W=W, K=K, tag=tag, era=e, **st))
            # benchmark: equal weight of all signals
            ewall = net.loc['2012':].mean(axis=1)
            for e in ('E2012', 'E2019'):
                wf_rows.append(dict(version=v, cost_mult=mult, W=0, K=0, tag='EW_all', era=e, **stats(ewall.loc[ERAS[e][0]:ERAS[e][1]])))
            # hindsight top-10 by E2019 Sharpe, and split check (pick 2012-18, hold 2019-25)
            for K in (5, 10, 20):
                e19 = net.loc['2019':'2025']
                sc = (e19.mean() / e19.std())[e19.notna().sum() >= 60].sort_values(ascending=False)
                hs = e19[sc.index[:K]].mean(axis=1)
                wf_rows.append(dict(version=v, cost_mult=mult, W=-1, K=K, tag='HINDSIGHT_2019', era='E2019', **stats(hs)))
                e1218 = net.loc['2012':'2018']
                sc2 = (e1218.mean() / e1218.std())[e1218.notna().sum() >= 60].sort_values(ascending=False)
                sp = e19[[c for c in sc2.index[:K] if c in e19.columns]].mean(axis=1)
                wf_rows.append(dict(version=v, cost_mult=mult, W=-2, K=K, tag='SPLIT_pick1218_hold1925', era='E2019', **stats(sp)))
                if K == 10 and mult == 1:
                    top_rows.append(dict(version=v, kind='hindsight_2019_top10', signals=','.join(sc.index[:10])))
                    top_rows.append(dict(version=v, kind='pick_2012_18_top10', signals=','.join(sc2.index[:10])))
    S = pd.DataFrame(rows)
    S.to_csv(f'{OUT}/a_signal_stats{SUF}.csv', index=False)
    WF = pd.DataFrame(wf_rows)
    WF.to_csv(f'{OUT}/a_walkforward{SUF}.csv', index=False)
    pd.DataFrame(top_rows).to_csv(f'{OUT}/a_picks{SUF}.csv', index=False)
    pd.to_pickle(wf_series, f'{OUT}/a_wf_series{SUF}.pkl')

    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 300)
    base = S[S.cost_mult == 1].copy()
    two = S[S.cost_mult == 2].set_index(['version', 'signal'])
    labels = []
    for v in panels:
        b = base[base.version == v].set_index('signal')
        rob = (b.E2012_t >= HLZ) & (b.E2019_net > 0) & (b.FULL_net > 0)
        rec = (b.E2019_t >= HLZ) & ~rob
        b['label'] = np.where(rob, 'ROBUST', np.where(rec, 'RECENT-ONLY', 'FAIL'))
        b['E2012_t_2x'] = two.loc[v].E2012_t.reindex(b.index)
        b['E2019_net_2x'] = two.loc[v].E2019_net.reindex(b.index)
        b['version'] = v
        labels.append(b.reset_index())
        print(f'\n===== {v}: {len(b)} signals. Counts with net t>=2 / >=3 / >=Bonf {BONF:.2f}:')
        for e in ERAS:
            print(f'  {e}: {(b[e + "_t"] >= 2).sum()} / {(b[e + "_t"] >= 3).sum()} / {(b[e + "_t"] >= BONF).sum()}   '
                  f'median net {b[e + "_net"].median():.3f}  share>0 {(b[e + "_net"] > 0).mean():.2f}')
        print('  labels:', b.label.value_counts().to_dict())
        cols = ['cat', 'year', 'T', 'FULL_net', 'FULL_t', 'E2012_gross', 'E2012_net', 'E2012_t', 'E2012_t_2x', 'E2019_net', 'E2019_t', 'E2019_net_2x', 'label']
        for e in ERAS:
            print(f'  -- top 12 by {e} net t')
            print(b.sort_values(e + '_t', ascending=False)[cols].head(12).round(2).to_string())
        # deflated Sharpe for best per era
        net1 = panels[v][0] - panels[v][1]
        for e, (a, z) in ERAS.items():
            x = net1.loc[a:z]
            srm = (x.mean() / x.std())[x.notna().sum() >= 24]
            best = srm.idxmax()
            p, sr0 = dsr(x[best], srm.values, 212)
            print(f'  DSR {e}: best {best} SR {srm.max() * np.sqrt(12):.2f} vs expected-max-under-null {sr0:.2f} -> DSR {p:.3f}')
    L = pd.concat(labels)
    L.to_csv(f'{OUT}/a_labels{SUF}.csv', index=False)
    print('\n===== ROBUST / RECENT-ONLY signals')
    print(L[L.label != 'FAIL'][['version', 'signal', 'cat', 'FULL_net', 'E2012_net', 'E2012_t', 'E2012_t_2x', 'E2019_net', 'E2019_t', 'label']].round(2).to_string(index=False))
    print('\n===== Walk-forward / hindsight (net %/mo)')
    print(WF.round(3).to_string(index=False))
    print('\n===== picks'); print(pd.DataFrame(top_rows).to_string(index=False))


if __name__ == '__main__':
    main()
