"""Part B (PREREG.md): long-only factor ETFs vs benchmarks, and ETF factor timing.
Usage: python -I b_etfs.py <deep_folder> [--nofetch]"""
import sys, os
import numpy as np, pandas as pd

sys.stdout.reconfigure(encoding='utf8')
ROOT = sys.argv[1]
OUT, DATA = f'{ROOT}/out', f'{ROOT}/data'
MAP = {**{t: 'SPY' for t in ['QUAL', 'MTUM', 'USMV', 'VLUE', 'SIZE', 'SPHQ', 'SPLV', 'RSP', 'MOAT', 'COWZ', 'AVUV']},
       **{t: 'EFA' for t in ['IQLT', 'IMTM', 'EFAV', 'IVLU', 'AVDV']}, 'ACWV': 'ACWI', 'EEMV': 'EEM'}
TIMING = ['QUAL', 'MTUM', 'USMV', 'VLUE', 'SIZE', 'SPHQ']
LAST = '2026-11-30'
ERAS = {'E2012': '2012-01-01', 'E2019': '2019-01-01'}


def fetch():
    import yfinance as yf
    tick = sorted(set(MAP) | set(MAP.values()))
    df = yf.download(tick, start='2004-12-01', end='2026-12-09', auto_adjust=True, progress=False, threads=True)['Close']
    df.to_csv(f'{DATA}/etf_daily_close.csv')
    return df


def stats(x, b=None):
    x = x.dropna()
    n = len(x)
    r = dict(n=n, start=str(x.index[0].date()) if n else '', mean=x.mean(), t=x.mean() / x.std() * np.sqrt(n) if n > 2 else np.nan)
    return r


def perf(r):
    r = r.dropna()
    eq = (1 + r).cumprod()
    return dict(cagr=eq.iloc[-1] ** (12 / len(r)) - 1, vol=r.std() * np.sqrt(12), maxdd=(eq / eq.cummax() - 1).min())


def capm(y, x):
    d = pd.concat([y, x], axis=1).dropna()
    X = np.c_[np.ones(len(d)), d.iloc[:, 1]]
    beta, res, *_ = np.linalg.lstsq(X, d.iloc[:, 0], rcond=None)
    e = d.iloc[:, 0] - X @ beta
    s2 = (e ** 2).sum() / (len(d) - 2)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return beta[0], beta[0] / se[0], beta[1]


def main():
    if '--nofetch' in sys.argv and os.path.exists(f'{DATA}/etf_daily_close.csv'):
        px = pd.read_csv(f'{DATA}/etf_daily_close.csv', index_col=0, parse_dates=True)
    else:
        px = fetch()
    m = px.resample('ME').last()
    ret = m.pct_change(fill_method=None).loc[:LAST]
    # first month requires a full prior month-end price: drop the inception month
    for c in ret.columns:
        fv = px[c].first_valid_index()
        if fv is not None:
            ret.loc[:fv + pd.offsets.MonthEnd(0), c] = np.nan
    ret.to_csv(f'{OUT}/b_monthly_returns.csv')
    rows = []
    for t, b in MAP.items():
        for e, a in ERAS.items():
            y, x = ret[t].loc[a:], ret[b].loc[a:]
            d = pd.concat([y, x], axis=1).dropna()
            ex = d.iloc[:, 0] - d.iloc[:, 1]
            s = stats(ex)
            al, alt, be = capm(d.iloc[:, 0] * 100, d.iloc[:, 1] * 100)
            p, pb = perf(d.iloc[:, 0]), perf(d.iloc[:, 1])
            rows.append(dict(etf=t, bench=b, era=e, start=s['start'], n=s['n'], excess_pct_mo=s['mean'] * 100, excess_t=s['t'],
                             alpha_pct_mo=al, alpha_t=alt, beta=be, cagr=p['cagr'] * 100, bench_cagr=pb['cagr'] * 100,
                             vol=p['vol'] * 100, maxdd=p['maxdd'] * 100, bench_maxdd=pb['maxdd'] * 100))
    R = pd.DataFrame(rows)
    lab = {}
    for t in MAP:
        a, b = R[(R.etf == t) & (R.era == 'E2012')].iloc[0], R[(R.etf == t) & (R.era == 'E2019')].iloc[0]
        lab[t] = 'ROBUST' if (a.excess_t >= 2 and b.excess_pct_mo > 0) else ('RECENT-ONLY' if b.excess_t >= 2 else 'FAIL')
    R['label'] = R.etf.map(lab)
    R.to_csv(f'{OUT}/b_etf_results.csv', index=False)

    # factor timing
    T = ret[TIMING + ['SPY']]
    start = max(T[c].first_valid_index() for c in TIMING) + pd.offsets.MonthEnd(12)
    mom = (1 + T).rolling(12).apply(np.prod, raw=True) - 1
    strat = {}
    for k in (1, 2):
        out, prev = [], None
        dates = T.loc[start:].index
        for i in range(len(dates) - 1):
            d0, d1 = dates[i], dates[i + 1]
            mm = mom.loc[d0, TIMING].sort_values(ascending=False)
            picks = [c for c in mm.index[:k] if mm[c] > mom.loc[d0, 'SPY']]
            hold = picks + ['SPY'] * (k - len(picks))
            w = pd.Series(hold).value_counts() / k
            r = sum(w[c] * T.loc[d1, c] for c in w.index)
            if prev is not None:
                turn = 0.5 * (w.reindex(prev.index.union(w.index)).fillna(0) - prev.reindex(prev.index.union(w.index)).fillna(0)).abs().sum()
                r -= turn * 0.001  # 0.10% per full switch (turn = 1 for a complete swap)
            prev = w
            out.append((d1, r))
        strat[f'timing_top{k}'] = pd.Series(dict(out))
    strat['EW_basket6'] = T.loc[start:, TIMING].mean(axis=1).iloc[1:]
    trows = []
    for k, s in strat.items():
        for e, a in {'ALL(' + str(start.date()) + '+)': str(start.date()), 'E2019': '2019-01-01'}.items():
            ss = s.loc[a:]
            d = pd.concat([ss, T['SPY']], axis=1).dropna()
            ex = d.iloc[:, 0] - d.iloc[:, 1]
            st = stats(ex)
            al, alt, be = capm(d.iloc[:, 0] * 100, d.iloc[:, 1] * 100)
            p, pb = perf(d.iloc[:, 0]), perf(d.iloc[:, 1])
            trows.append(dict(strategy=k, era=e, n=st['n'], excess_pct_mo=st['mean'] * 100, excess_t=st['t'], alpha_t=alt, beta=be,
                              cagr=p['cagr'] * 100, spy_cagr=pb['cagr'] * 100, maxdd=p['maxdd'] * 100, spy_maxdd=pb['maxdd'] * 100))
    TR = pd.DataFrame(trows)
    TR.to_csv(f'{OUT}/b_timing_results.csv', index=False)
    pd.set_option('display.width', 250)
    print(R.round(2).to_string(index=False))
    print('\nlabels:', lab)
    print('\nFactor timing (US six, vs SPY):')
    print(TR.round(2).to_string(index=False))
    print('\nlast month in data:', ret.dropna(how='all').index[-1].date())


if __name__ == '__main__':
    main()
