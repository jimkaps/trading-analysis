"""Regime-conditional short deep search. Rules fixed in PREREG.md.
python rs.py build     -> compute all variant streams per market (cached in out/streams_*.npz)
python rs.py analyse   -> analyses A-E, writes out/*.csv and out/analysis_log.txt (printed)
"""
import os, sys, json, itertools
import numpy as np, pandas as pd
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data'); OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
LAST = '2026-12-07'
EQ = ['NDX', 'GSPC', 'RUT', 'DJI', 'GDAXI', 'FTSE', 'N225', 'STOXX50E', 'HSI']
CR = ['BTC', 'ETH']
START = {m: '1993-01-01' for m in EQ}
START.update(NDX='2001-01-01', STOXX50E='2007-04-02', BTC='2017-08-17', ETH='2017-08-17')
PARTNER = {'NDX': 'GSPC', 'GSPC': 'NDX', 'RUT': 'GSPC', 'DJI': 'GSPC', 'GDAXI': 'STOXX50E', 'STOXX50E': 'GDAXI',
           'FTSE': 'STOXX50E', 'HSI': 'N225', 'N225': None, 'BTC': 'ETH', 'ETH': 'BTC'}
TICK = {'NDX': 0.0, 'GSPC': 0.25, 'RUT': 0.1, 'DJI': 1.0, 'GDAXI': 1.0, 'FTSE': 0.5, 'N225': 5.0,
        'STOXX50E': 1.0, 'HSI': 1.0}
CRYPTO_RT = 0.0013
CRISES = {'2000-02': ('2000-03-24', '2002-10-09'), '2008': ('2007-10-09', '2009-03-09'),
          '2018Q4': ('2018-09-20', '2018-12-24'), '2020': ('2020-02-19', '2020-03-23'),
          '2022': ('2022-01-03', '2022-10-12'), '2025info': ('2025-02-19', '2025-04-08')}
V_CRISES = ['2018Q4', '2020', '2022']

REGIMES = ['none', 'sma50', 'sma100', 'sma200', 'dd5', 'dd10', 'vol']
REG_FAM = {'none': ['none'], 'sma': ['sma50', 'sma100', 'sma200'], 'dd': ['dd5', 'dd10'], 'vol': ['vol']}
TRIG = [('ibs', 0.7), ('ibs', 0.8), ('ibs', 0.9), ('nhi', 3), ('nhi', 5), ('nhi', 10),
        ('rsi', 80), ('rsi', 90), ('rsi', 95), ('gap', 0.003), ('gap', 0.006), ('gap', 0.010)]
EXITS = ['x1_ibs', 'x2_down', 'x3_h1', 'x4_h3', 'x5_h5', 'x6_tr1', 'x7_tr2']
EXIT_FAM = [['x2_down', 'x1_ibs'], ['x3_h1', 'x4_h3', 'x5_h5'], ['x6_tr1', 'x7_tr2']]
CONF = ['single', 'both']


def variants():
    V = []
    for r, e, c, x in itertools.product(REGIMES, range(len(TRIG)), CONF, EXITS):
        V.append(dict(kind='trig', r=r, e=e, c=c, x=x, name=f"{r}|{TRIG[e][0]}{TRIG[e][1]}|{c}|{x}"))
    for r in REGIMES:
        V.append(dict(kind='ref', r=r, e=None, c=None, x=None, name=f"{r}|REGIME-ONLY"))
    return V


VARS = variants(); NV = len(VARS)
NAME2I = {v['name']: i for i, v in enumerate(VARS)}


def adj_levels(fams, lev):
    for f in fams:
        if lev in f:
            k = f.index(lev)
            return [f[j] for j in (k - 1, k + 1) if 0 <= j < len(f)]
    return []


def neighbours():
    reg_f = list(REG_FAM.values())
    trig_f = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11]]
    NB = []
    for i, v in enumerate(VARS):
        nb = [i]
        if v['kind'] == 'ref':
            nb += [NAME2I[f"{r}|REGIME-ONLY"] for r in adj_levels(reg_f, v['r'])]
        else:
            def nm(r=v['r'], e=v['e'], c=v['c'], x=v['x']):
                return NAME2I[f"{r}|{TRIG[e][0]}{TRIG[e][1]}|{c}|{x}"]
            nb += [nm(r=r) for r in adj_levels(reg_f, v['r'])]
            nb += [nm(e=e) for e in adj_levels(trig_f, v['e'])]
            nb += [nm(x=x) for x in adj_levels(EXIT_FAM, v['x'])]
            nb.append(nm(c='both' if v['c'] == 'single' else 'single'))
        NB.append(nb)
    return NB


NB = neighbours()


# ---------------------------------------------------------------- data
def load(m):
    x = pd.read_csv(os.path.join(DATA, m + '.csv'), index_col=0, parse_dates=True)
    x = x[~x.index.duplicated()].sort_index().dropna(subset=['Close'])
    x = x[x.index <= LAST]
    return x[['Open', 'High', 'Low', 'Close']].astype(float)


def indicators(x):
    d = pd.DataFrame(index=x.index)
    c = x.Close; d['c'] = c
    rng = x.High - x.Low
    d['ibs'] = ((c - x.Low) / rng).where(rng > 0, 0.5)
    d['ret'] = c.pct_change()
    for n in (50, 100, 200):
        d[f'sma{n}'] = c < c.rolling(n).mean()
    hi = c.rolling(252, min_periods=200).max()
    dd = c / hi - 1
    d['dd5'] = dd <= -0.05; d['dd10'] = dd <= -0.10
    lr = np.log(c).diff()
    rv = lr.rolling(20).std()
    d['vol'] = rv > rv.rolling(252, min_periods=200).median()
    d['none'] = c.notna()
    for n in (3, 5, 10):
        d[f'nhi{n}'] = c >= c.rolling(n).max()
    ch = c.diff(); up = ch.clip(lower=0); dn = (-ch).clip(lower=0)
    au = up.ewm(alpha=0.5, adjust=False).mean(); ad = dn.ewm(alpha=0.5, adjust=False).mean()
    d['rsi'] = 100 - 100 / (1 + au / ad.replace(0, np.nan))
    d['rsi'] = d.rsi.fillna(100.0)
    pc = c.shift(1)
    gap = x.Open / pc - 1
    fake = np.isclose(x.Open, pc, rtol=1e-6)
    okyear = pd.Series(fake, index=x.index).groupby(x.index.year).transform('mean') < 0.20
    d['gap'] = gap.where(okyear, np.nan)
    tr = pd.concat([x.High - x.Low, (x.High - pc).abs(), (x.Low - pc).abs()], axis=1).max(axis=1)
    d['atr'] = tr.rolling(20).mean()
    return d


def trig_sig(d, e):
    t, lev = TRIG[e]
    if t == 'ibs':
        return d.ibs > lev
    if t == 'nhi':
        return d[f'nhi{lev}'].astype(bool)
    if t == 'rsi':
        return d.rsi > lev
    return d.gap > lev


def cost_rt(m, d, ndx_c):
    if m in CR:
        return pd.Series(CRYPTO_RT, index=d.index)
    nq = 0.75 / ndx_c.reindex(d.index).ffill()
    tick = 2 * TICK[m] / d.c
    return np.maximum(nq.fillna(tick), tick)


# ---------------------------------------------------------------- engine
def run_events(sig, ex, c, ibs, atr, ret, cost):
    """sig: bool array (signal at close i). returns pos (-1/0) array, stream, entries array."""
    n = len(c); pos = np.zeros(n); st = np.zeros(n); ent = np.zeros(n, bool)
    idx = np.flatnonzero(sig)
    free = 0
    maxh = {'x1_ibs': 5, 'x2_down': 5, 'x3_h1': 1, 'x4_h3': 3, 'x5_h5': 5, 'x6_tr1': 10, 'x7_tr2': 20}[ex]
    for i in idx:
        if i < free or i >= n - 1:
            continue
        ent[i] = True
        lo = c[i]; j = i + 1
        while True:
            pos[j] = -1.0; st[j] = -ret[j]
            lo = min(lo, c[j])
            h = j - i
            if ex == 'x1_ibs':
                done = ibs[j] < 0.2
            elif ex == 'x2_down':
                done = c[j] < c[j - 1]
            elif ex == 'x6_tr1':
                done = c[j] > lo + 1.0 * atr[i]
            elif ex == 'x7_tr2':
                done = c[j] > lo + 2.0 * atr[i]
            else:
                done = False
            if done or h >= maxh or j == n - 1:
                break
            j += 1
        st[j] -= cost[i]
        free = j
    return st, pos, ent


def market_frame(m, cache={}):
    if m in cache:
        return cache[m]
    ndx_c = load('NDX').Close
    x = load(m); d = indicators(x)
    p = PARTNER[m]
    if p:
        dp = indicators(load(p)).reindex(d.index)
    else:
        dp = None
    d['cost'] = cost_rt(m, d, ndx_c)
    cache[m] = (d, dp)
    return d, dp


def variant_stream(m, i, cost_mult=1.0):
    d, dp = market_frame(m)
    v = VARS[i]
    ev = d.index >= START[m]
    c = d.c.values; ret = d.ret.fillna(0).values; cost = d.cost.values * cost_mult
    reg = d[v['r']].fillna(False).values.astype(bool)
    if v['kind'] == 'ref':
        inpos = reg & ev
        p = np.r_[0.0, inpos[:-1].astype(float)]
        chg = np.abs(np.diff(np.r_[0.0, p]))
        st = -p * ret - chg * np.r_[cost[0], cost[:-1]] / 2
        ent = np.r_[False, (np.diff(inpos.astype(int)) == 1)]
        s = pd.Series(st, index=d.index)[ev]
        return s, pd.Series(p != 0, index=d.index)[ev], pd.Series(ent, index=d.index)[ev]
    if v['c'] == 'both' and dp is None:
        return None
    sig = trig_sig(d, v['e']).fillna(False).values & reg & ev
    if v['c'] == 'both':
        sig &= trig_sig(dp, v['e']).fillna(False).values
    st, pos, ent = run_events(sig, v['x'], c, d.ibs.values, d.atr.values, ret, cost)
    return (pd.Series(st, index=d.index)[ev], pd.Series(pos != 0, index=d.index)[ev],
            pd.Series(ent, index=d.index)[ev])


def build():
    for m in EQ + CR:
        d, _ = market_frame(m)
        idx = d.index[d.index >= START[m]]
        S = np.zeros((NV, len(idx)), np.float32); E = np.zeros((NV, len(idx)), bool)
        H = np.zeros((NV, len(idx)), bool); valid = np.ones(NV, bool)
        for i in range(NV):
            r = variant_stream(m, i)
            if r is None:
                valid[i] = False; continue
            S[i] = r[0].values; H[i] = r[1].values; E[i] = r[2].values
        np.savez_compressed(os.path.join(OUT, f'streams_{m}.npz'), S=S, E=E, H=H, valid=valid,
                            dates=idx.values.astype('datetime64[D]').astype(str))
        print(m, len(idx), 'days', valid.sum(), 'valid variants', flush=True)


# ---------------------------------------------------------------- analysis helpers
def loadS(m):
    z = np.load(os.path.join(OUT, f'streams_{m}.npz'))
    return dict(S=z['S'].astype(np.float64), E=z['E'], H=z['H'], valid=z['valid'],
                dates=pd.DatetimeIndex(z['dates']))


def sharpe_all(D, a, b, ann=252, min_ent=10):
    """Sharpe of every variant over dates in (a, b] (a/b strings or None). NaN if < min_ent entries or invalid."""
    msk = np.ones(len(D['dates']), bool)
    if a: msk &= D['dates'] > pd.Timestamp(a)
    if b: msk &= D['dates'] <= pd.Timestamp(b)
    if msk.sum() < (365 if ann == 365 else 252 * 3):   # crypto: >= 1 year (PREREG fixes 2017-08..2018-12 as first crypto training)
        return np.full(NV, np.nan)
    S = D['S'][:, msk]
    mu = S.mean(1); sd = S.std(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        sh = mu / sd * np.sqrt(ann)
    sh[(D['E'][:, msk].sum(1) < min_ent) | ~D['valid'] | (sd == 0)] = np.nan
    return sh


def nbhd(sh):
    out = np.full(NV, np.nan)
    for i in range(NV):
        if np.isnan(sh[i]):
            continue
        vals = sh[NB[i]]; vals = vals[~np.isnan(vals)]
        out[i] = np.median(vals)
    return out


def cross_score(DD, markets, a, b, pool='eq'):
    scores = []
    for m in markets:
        ann = 365 if m in CR else 252
        scores.append(nbhd(sharpe_all(DD[m], a, b, ann)))
    A = np.vstack(scores)
    with np.errstate(all='ignore'):
        if pool == 'eq':
            cnt = (~np.isnan(A)).sum(0)
            sc = np.nanmedian(np.where(np.isnan(A), np.nan, A), axis=0)
            sc[cnt < 5] = np.nan     # need the variant to be scoreable on >= 5 of the pool's markets
        else:
            sc = np.nanmean(A, axis=0)
            sc[(~np.isnan(A)).sum(0) < len(markets)] = np.nan
    return sc, A


def pick(sc):
    if np.all(np.isnan(sc)):
        return None
    return int(np.nanargmax(sc))


def st(s, ann=252):
    s = s.dropna()
    if len(s) < 2 or s.std() == 0:
        return dict(ann=0.0, sh=np.nan, t=np.nan, mdd=0.0, tot=float(s.sum()))
    eq = s.cumsum()
    return dict(ann=s.mean() * ann, sh=s.mean() / s.std() * np.sqrt(ann), t=s.mean() / s.std() * np.sqrt(len(s)),
                mdd=float((eq - eq.cummax()).min()), tot=float(s.sum()))


def win(s, a, b):
    m = np.ones(len(s), bool)
    if a: m &= s.index > pd.Timestamp(a)
    if b: m &= s.index <= pd.Timestamp(b)
    return s[m]


def ser(D, i):
    return pd.Series(D['S'][i], index=D['dates'])


def show(df, index=False):
    df = df.reset_index() if index else df
    cols = [str(c) for c in df.columns]
    vals = [[('' if (isinstance(v, float) and v != v) else str(v)) for v in r] for r in df.values.tolist()]
    w = [max(len(c), *(len(r[i]) for r in vals)) if vals else len(c) for i, c in enumerate(cols)]
    lines = ['| ' + ' | '.join(c for c in cols) + ' |', '|' + '|'.join('---' for _ in w) + '|']
    lines += ['| ' + ' | '.join(r[i] for i in range(len(cols))) + ' |' for r in vals]
    return chr(10).join(lines)


def pct(x):
    return f'{x*100:+.1f}%'


LOG = []


def P(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def pooled(streams):
    """equal-weight average over markets on union calendar, missing = 0."""
    df = pd.concat(streams, axis=1).fillna(0.0)
    return df.mean(axis=1)


def market_row(m, s, s3, D, i):
    ann = 365 if m in CR else 252
    r = st(s, ann); r3 = st(s3, ann)
    ent = pd.Series(D['E'][i], index=D['dates']).reindex(s.index).sum()
    held = pd.Series(D['H'][i], index=D['dates']).reindex(s.index).mean()
    cr = {k: win(s, *CRISES[k]).sum() for k in CRISES}
    return [m, int(ent), f"{held*100:.0f}%", pct(r['ann']), f"{r['sh']:.2f}", f"{r['t']:.2f}", pct(r3['ann']),
            pct(r['mdd'])] + [pct(cr[k]) if len(win(s, *CRISES[k])) else '' for k in CRISES]


CRCOLS = list(CRISES)


def ibs_both():
    ndx, spx = load('NDX'), load('GSPC')
    idx = ndx.index.intersection(spx.index)
    ndx, spx = ndx.loc[idx], spx.loc[idx]
    def ib(x):
        rng = x.High - x.Low
        return ((x.Close - x.Low) / rng).where(rng > 0, 0.5).values
    nibs, sibs, nc = ib(ndx), ib(spx), ndx.Close.values
    ret = ndx.Close.pct_change().fillna(0).values
    n = len(idx); pos = np.zeros(n); cost = np.zeros(n)
    ok = idx >= '2001-01-01'
    i = 0
    while i < n - 1:
        if not (ok[i] and nibs[i] < 0.2 and sibs[i] < 0.2):
            i += 1; continue
        j = i + 1
        while True:
            pos[j] = 1.0
            if nibs[j] > 0.8 or (j - i) >= 5 or j == n - 1:
                break
            j += 1
        cost[j] += 0.75 / nc[i]
        i = j
    s = pd.Series(pos * ret - cost, index=idx)
    return s[s.index >= '2001-01-01']


# ---------------------------------------------------------------- analyses
def analyse():
    DD = {m: loadS(m) for m in EQ + CR}
    P('# Analysis log (generated by rs.py analyse)')
    P(f'Variants per market: {NV} ({NV-len(REGIMES)} trigger + {len(REGIMES)} regime-only); valid per market:',
      {m: int(DD[m]['valid'].sum()) for m in DD})
    never = {m: int(((DD[m]['E'].sum(1) == 0) & DD[m]['valid']).sum()) for m in DD}
    P('Valid variants that never trade over the full sample:', never)
    s1 = NAME2I['sma200|ibs0.8|both|x1_ibs']

    # ---------- A. design -> validation
    P('\n## A. Design (start..2011) -> validation 2012+')
    sc, A = cross_score(DD, EQ, None, '2011-12-31')
    top = np.argsort(-np.nan_to_num(sc, nan=-9))[:15]
    rows = []
    for i in top:
        vs = []
        for m in EQ:
            s = win(ser(DD[m], i), '2011-12-31', LAST)
            vs.append(st(s)['ann'])
        pool = pooled([win(ser(DD[m], i), '2011-12-31', LAST) for m in EQ])
        rp = st(pool)
        rows.append([VARS[i]['name'], f"{sc[i]:.2f}", int(sum(v > 0 for v in vs)), pct(rp['ann']), f"{rp['t']:.2f}"])
    P(show(pd.DataFrame(rows, columns=['variant', 'design cross-mkt nbhd Sharpe', 'val mkts >0 (of 9)',
                                       'val pooled net/yr', 'val pooled t'])))
    v0 = pick(sc)
    P(f'\nFrozen universal design variant: {VARS[v0]["name"]} (score {sc[v0]:.2f}); S1 score {sc[s1]:.2f} '
      f'(rank {int((sc > sc[s1]).sum()) + 1} of {int((~np.isnan(sc)).sum())})')
    for lab, i in [('FROZEN', v0), ('S1', s1)]:
        for per, a, b in [('design', None, '2011-12-31'), ('validation 2012+', '2011-12-31', LAST)]:
            rows = []; streams = []
            for m in EQ + CR:
                D = DD[m]
                if not D['valid'][i]:
                    continue
                s = win(ser(D, i), a, b)
                if len(s) < 50:
                    continue
                s3 = win(variant_stream(m, i, 3.0)[0], a, b)
                rows.append(market_row(m, s, s3, D, i))
                if m in EQ:
                    streams.append(s)
            pool = pooled(streams); rp = st(pool)
            rows.append(['POOLED-EQ', '', '', pct(rp['ann']), f"{rp['sh']:.2f}", f"{rp['t']:.2f}", '', pct(rp['mdd'])] +
                        [pct(win(pool, *CRISES[k]).sum()) if len(win(pool, *CRISES[k])) else '' for k in CRISES])
            P(f'\n{lab} {VARS[i]["name"]} - {per}')
            P(show(pd.DataFrame(rows, columns=['mkt', 'entries', 'in mkt', 'net/yr', 'Sharpe', 't', 'net/yr 3x',
                                               'maxDD'] + CRCOLS)))
    # per-market design best (own neighbourhood score)
    P('\nPer-market design-best variant (own neighbourhood score) and its validation 2012+:')
    rows = []
    for k, m in enumerate(EQ):
        i = pick(A[k]); s = win(ser(DD[m], i), '2011-12-31', LAST); r = st(s)
        rows.append([m, VARS[i]['name'], f"{A[k][i]:.2f}", pct(r['ann']), f"{r['t']:.2f}"])
    P(show(pd.DataFrame(rows, columns=['mkt', 'design-best', 'design nbhd Sh', 'val net/yr', 'val t'])))
    # regime-only references
    P('\nRegime-only references (short whenever regime on), validation 2012+ pooled and design pooled:')
    rows = []
    for r in REGIMES:
        i = NAME2I[f'{r}|REGIME-ONLY']
        pd_ = st(pooled([win(ser(DD[m], i), None, '2011-12-31') for m in EQ]))
        pv = st(pooled([win(ser(DD[m], i), '2011-12-31', LAST) for m in EQ]))
        rows.append([r, pct(pd_['ann']), f"{pd_['t']:.2f}", pct(pv['ann']), f"{pv['t']:.2f}"])
    P(show(pd.DataFrame(rows, columns=['regime', 'design pooled/yr', 't', 'val pooled/yr', 't'])))
    # distribution of design->validation across all variants (selection-free context)
    shd = np.vstack([sharpe_all(DD[m], None, '2011-12-31') for m in EQ])
    shv = np.vstack([sharpe_all(DD[m], '2011-12-31', LAST) for m in EQ])
    md, mv = np.nanmedian(shd, 0), np.nanmedian(shv, 0)
    ok = ~np.isnan(md) & ~np.isnan(mv)
    P(f'\nAll variants: median-across-markets Sharpe design vs validation, rank corr '
      f'{pd.Series(md[ok]).rank().corr(pd.Series(mv[ok]).rank()):.2f}; share of variants with validation median '
      f'Sharpe > 0: {(mv[ok] > 0).mean()*100:.0f}% (n={ok.sum()})')
    # by family in validation
    rows = []
    for fam in ['ibs', 'nhi', 'rsi', 'gap']:
        for r in REGIMES:
            ii = [j for j, v in enumerate(VARS) if v['kind'] == 'trig' and TRIG[v['e']][0] == fam and v['r'] == r
                  and ok[j]]
            if ii:
                rows.append([fam, r, len(ii), f"{np.median(md[ii]):+.2f}", f"{np.median(mv[ii]):+.2f}"])
    P('\nMedian (over variants) of median-across-markets Sharpe, by trigger family x regime:')
    P(show(pd.DataFrame(rows, columns=['trigger', 'regime', 'n', 'design', 'validation 2012+'])))

    # ---------- B/C. walk-forward
    res = {}
    for scheme in ['expanding', 'rolling7']:
        P(f'\n## Walk-forward ({scheme}), universal equity variant')
        chosen = {}; mstreams = {m: [] for m in EQ}; pm_streams = {m: [] for m in EQ}; pm_chosen = {}
        for Y in range(2012, 2027):
            a = None if scheme == 'expanding' else f'{Y-8}-12-31'
            b = f'{Y-1}-12-31'
            sc, A = cross_score(DD, EQ, a, b)
            i = pick(sc); chosen[Y] = (VARS[i]['name'], sc[i])
            for k, m in enumerate(EQ):
                mstreams[m].append(win(ser(DD[m], i), b, f'{Y}-12-31'))
                j = pick(A[k])
                if j is None:
                    j = i
                pm_chosen[(m, Y)] = VARS[j]['name']
                pm_streams[m].append(win(ser(DD[m], j), b, f'{Y}-12-31'))
        P(show(pd.DataFrame([[Y, n, f'{s:.2f}'] for Y, (n, s) in chosen.items()],
                            columns=['year', 'chosen variant', 'train score'])))
        for lab, MS in [('universal', mstreams), ('per-market', pm_streams)]:
            ms = {m: pd.concat(MS[m]) for m in EQ}
            pool = pooled(list(ms.values()))
            res[(scheme, lab)] = (ms, pool)
            for per, a in [('2012+', '2011-12-31'), ('2019+', '2018-12-31')]:
                rows = []
                for m in EQ:
                    s = win(ms[m], a, LAST); r = st(s)
                    rows.append([m, pct(r['ann']), f"{r['sh']:.2f}", f"{r['t']:.2f}", pct(r['mdd'])])
                p = win(pool, a, LAST); r = st(p)
                cr = ' '.join(f"{k} {pct(win(p, *CRISES[k]).sum())}" for k in ['2018Q4', '2020', '2022', '2025info']
                              if len(win(p, *CRISES[k])))
                npos = sum(st(win(ms[m], a, LAST))['ann'] > 0 for m in EQ)
                P(f'\nWF {scheme} {lab} {per}: pooled net/yr {pct(r["ann"])} Sharpe {r["sh"]:.2f} t {r["t"]:.2f} '
                  f'maxDD {pct(r["mdd"])}; markets > 0: {npos}/9; crises: {cr}')
                P(show(pd.DataFrame(rows, columns=['mkt', 'net/yr', 'Sharpe', 't', 'maxDD'])))
            Yy = (pool.groupby(pool.index.year).sum() * 100).round(1)
            P(f'WF {scheme} {lab} pooled calendar-year %: ' + ' '.join(f'{y}:{v:+.1f}' for y, v in Yy.items()
                                                                        if y >= 2012))
        if scheme == 'expanding':
            P('\nPer-market WF picks (expanding), 2019 and 2026:')
            P(show(pd.DataFrame([[m, pm_chosen[(m, 2019)], pm_chosen[(m, 2026)]] for m in EQ],
                                columns=['mkt', '2019 pick', '2026 pick'])))
        json.dump({str(k): v for k, v in chosen.items()}, open(os.path.join(OUT, f'wf_{scheme}_chosen.json'), 'w'),
                  indent=1)

    # NDX split at the locked-window boundary
    ms, _ = res[('expanding', 'universal')]
    for lab, a, b in [('NDX WF-exp to 2024-03', '2011-12-31', '2024-03-31'), ('NDX WF-exp from 2024-04', '2024-03-31', LAST)]:
        r = st(win(ms['NDX'], a, b)); P(f'{lab}: net/yr {pct(r["ann"])} t {r["t"]:.2f}')

    # ---------- D. crypto
    P('\n## D. Crypto pool walk-forward (expanding), 2019+')
    cs = {m: [] for m in CR}; ch = {}
    for Y in range(2019, 2027):
        b = f'{Y-1}-12-31'
        sc, _ = cross_score(DD, CR, None, b, pool='cr')
        i = pick(sc); ch[Y] = (VARS[i]['name'], sc[i])
        for m in CR:
            cs[m].append(win(ser(DD[m], i), b, f'{Y}-12-31'))
    P(show(pd.DataFrame([[Y, n, f'{s:.2f}'] for Y, (n, s) in ch.items()], columns=['year', 'chosen', 'train score'])))
    rows = []
    for m in CR:
        s = pd.concat(cs[m]); r = st(s, 365)
        r3 = None
        rows.append([m, pct(r['ann']), f"{r['sh']:.2f}", f"{r['t']:.2f}", pct(r['mdd'])])
    P(show(pd.DataFrame(rows, columns=['mkt', 'net/yr', 'Sharpe', 't', 'maxDD'])))
    P('Crypto with the equity frozen variant and S1 (2018-04+ / 2019+):')
    for lab, i in [('FROZEN', v0), ('S1', s1)]:
        for m in CR:
            if DD[m]['valid'][i]:
                r = st(win(ser(DD[m], i), '2018-12-31', LAST), 365)
                P(f'  {lab} {m} 2019+: net/yr {pct(r["ann"])} t {r["t"]:.2f}')

    # ---------- E. IBS-both combination
    P('\n## E. IBS-both (NQ) + half-size short overlay on NDX')
    ibs = ibs_both()
    fro = ser(DD['NDX'], v0).reindex(ibs.index).fillna(0)
    wf = res[('expanding', 'universal')][0]['NDX'].reindex(ibs.index).fillna(0)
    s1s = ser(DD['NDX'], s1).reindex(ibs.index).fillna(0)
    rows = []
    for lab, sh in [('frozen', fro), ('WF-expanding', wf), ('S1', s1s)]:
        base = fro if lab == 'WF-expanding' else sh
        kfull = win(ibs, None, '2011-12-31').std() / win(base, None, '2011-12-31').std()
        for kl, k in [('half', 0.5 * kfull), ('full', kfull)]:
            for per, a, b in [('2012+', '2011-12-31', LAST), ('2019+', '2018-12-31', LAST),
                              ('2012-2024Q1', '2011-12-31', '2024-03-31'), ('2024Q2+', '2024-03-31', LAST)]:
                ri = st(win(ibs, a, b)); rc = st(win(ibs + k * sh, a, b))
                corr = np.corrcoef(win(ibs, a, b), win(sh, a, b))[0, 1]
                rows.append([lab, kl, f'{k:.2f}', per, f"{ri['sh']:.2f}", pct(ri['mdd']), f"{rc['sh']:.2f}",
                             pct(rc['mdd']), pct(rc['ann'] - ri['ann']), f'{corr:+.2f}'])
    P(show(pd.DataFrame(rows, columns=['short stream', 'size', 'k', 'period', 'IBS Sharpe', 'IBS maxDD',
                                       'comb Sharpe', 'comb maxDD', 'added net/yr', 'corr'])))

    # ---------- verdict inputs
    P('\n## Verdict inputs')
    v_pos = sum(st(win(ser(DD[m], v0), '2011-12-31', LAST))['ann'] > 0 for m in EQ)
    ms, pool = res[('expanding', 'universal')]
    r12 = st(win(pool, '2011-12-31', LAST)); r19 = st(win(pool, '2018-12-31', LAST))
    crs = [win(pool, *CRISES[k]).sum() for k in V_CRISES]
    P(f'(1) frozen variant validation > 0 on {v_pos}/9 indices')
    P(f'(2) WF-expanding pooled 2012+ t = {r12["t"]:.2f} (net/yr {pct(r12["ann"])})')
    P(f'(3) WF-expanding pooled 2019+ net/yr {pct(r19["ann"])} t {r19["t"]:.2f}')
    P(f'(4) WF-expanding pooled crises 2018Q4/2020/2022: ' + ' '.join(pct(c) for c in crs))
    for sch in ['expanding', 'rolling7']:
        ms2, pool2 = res[(sch, 'universal')]
        r = st(win(pool2, '2018-12-31', LAST))
        npos = sum(st(win(ms2[m], '2018-12-31', LAST))['ann'] > 0 for m in EQ)
        P(f'Recent-only check {sch}: 2019+ pooled t {r["t"]:.2f}, markets > 0 {npos}/9')
    z = NormalDist().inv_cdf(1 - 0.025 / NV)
    P(f'Bonferroni |t| threshold for {NV} tests: {z:.2f}')
    open(os.path.join(OUT, 'analysis_log.txt'), 'w', encoding='utf-8').write('\n'.join(LOG))


if __name__ == '__main__':
    {'build': build, 'analyse': analyse}[sys.argv[1]]()
