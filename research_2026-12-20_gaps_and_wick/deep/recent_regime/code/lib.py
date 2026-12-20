"""Shared helpers: loaders (locked-window aware), walk-forward selection, plateau score, random control, DSR."""
import glob
import itertools
import math
import os

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, 'data')
OUT = os.path.join(HERE, 'out')
EDGE = 'C:/Users/jimka/work/nq-es-edge-search/data'
LOCK = pd.Timestamp('2024-03-31 23:59', tz='America/New_York')
LOCKED = {'USATECHIDXUSD', 'EURUSD', 'GBPUSD', 'AUDUSD', 'USDJPY', 'XAUUSD', 'XAGUSD', 'COPPERCMDUSD'}
END_OPEN = pd.Timestamp('2026-11-30 23:59', tz='America/New_York')

# round-trip cost in price units (futures: 2 ticks slippage + $1.24 commission per micro contract)
COST = {'USATECHIDXUSD': 1.12, 'USA500IDXUSD': 0.75, 'USSC2000IDXUSD': 0.45, 'XAUUSD': 0.32, 'XAGUSD': 0.0112,
        'COPPERCMDUSD': 0.0015, 'LIGHTCMDUSD': 0.032, 'EURUSD': 0.0003, 'GBPUSD': 0.0004, 'AUDUSD': 0.0003,
        'USDJPY': 0.03, 'WTIUSD': 0.032, 'BCOUSD': 0.032}
CRYPTO_RT_BP = 12.0
NAME = {'USATECHIDXUSD': 'NQ', 'USA500IDXUSD': 'ES', 'USSC2000IDXUSD': 'RTY', 'XAUUSD': 'Gold', 'XAGUSD': 'Silver',
        'COPPERCMDUSD': 'Copper', 'LIGHTCMDUSD': 'WTI', 'EURUSD': 'EURUSD', 'GBPUSD': 'GBPUSD', 'AUDUSD': 'AUDUSD',
        'USDJPY': 'USDJPY', 'WTIUSD': 'WTI', 'BCOUSD': 'Brent'}


def end_for(ins):
    return LOCK if ins in LOCKED else END_OPEN


def load_m1(ins):
    """1-minute bars in New York time, cut at the locked-window boundary for locked markets."""
    if ins in ('USATECHIDXUSD', 'USA500IDXUSD'):
        fs = sorted(glob.glob(f'{EDGE}/idx/{ins}_20??_m1.pkl'))
    elif ins in ('EURUSD', 'GBPUSD', 'AUDUSD', 'USDJPY'):
        fs = sorted(glob.glob(f'{EDGE}/fx/{ins}_20??_m1.pkl'))
        fs = [f for f in fs if int(f[-11:-7]) >= 2011]
    elif os.path.exists(f'{DATA}/{ins}_hd_m1.pkl'):
        fs = [f'{DATA}/{ins}_hd_m1.pkl']          # HistData M1, already New York time
    else:
        fs = [f'{DATA}/{ins}_m1.pkl']
    end = end_for(ins)
    if ins in LOCKED:   # do not even read files that only hold locked data
        fs = [f for f in fs if not (f[-11:-7].isdigit() and int(f[-11:-7]) > 2024)]
    d = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c']] for f in fs]).sort_index()
    d = d[~d.index.duplicated()][['o', 'h', 'l', 'c']]
    d.index = d.index.tz_convert('America/New_York')
    d = d[(d.index <= end) & (d.index >= pd.Timestamp('2012-01-01', tz='America/New_York'))]
    assert ins not in LOCKED or d.index.max() <= LOCK, 'locked window leaked'
    med = d.c.rolling(11, center=True, min_periods=3).median()
    for col, other in (('h', 'max'), ('l', 'min')):
        bad = (d[col] / med - 1).abs() > 0.01
        d.loc[bad, col] = d.loc[bad, ['o', 'c']].max(axis=1) if other == 'max' else d.loc[bad, ['o', 'c']].min(axis=1)
    return d


def resample(d, rule, offset=None):
    b = d.resample(rule, label='left', closed='left', offset=offset).agg(
        {'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    return b


def daily_ny(d):
    """Daily bars on a 17:00 NY roll (trading day labelled by its end date)."""
    x = d.copy()
    x.index = x.index + pd.Timedelta(hours=7)
    b = x.resample('1D').agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
    b.index = b.index.tz_localize(None)
    return b[b.index.dayofweek < 5]


# ---------------------------------------------------------------- statistics
def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x))


def summarize(x, years=None):
    x = np.asarray(x, float)
    out = {'n': len(x), 'mean': x.mean() if len(x) else np.nan, 't': tstat(x),
           'p1': stats.t.sf(tstat(x), len(x) - 1) if len(x) > 2 else np.nan}
    if years:
        out['n_yr'] = len(x) / years
    return out


def dsr(sr, n, skew, kurt, n_trials, var_trials):
    """Deflated Sharpe ratio probability (per-trade SR)."""
    if n < 5 or n_trials < 2 or not np.isfinite(sr):
        return np.nan
    g = 0.5772156649
    sr0 = math.sqrt(max(var_trials, 1e-12)) * ((1 - g) * stats.norm.ppf(1 - 1 / n_trials)
                                              + g * stats.norm.ppf(1 - 1 / (n_trials * math.e)))
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-9))
    return float(stats.norm.cdf((sr - sr0) * math.sqrt(n - 1) / den))


# ---------------------------------------------------------------- walk-forward
class Grid:
    """params: DataFrame indexed by variant id; numeric columns listed in `num` (sorted grids), others categorical."""

    def __init__(self, params, num):
        self.p = params
        self.num = num
        self.levels = {c: sorted(params[c].unique()) for c in num}
        key = {tuple(r): v for v, r in zip(params.index, params.itertuples(index=False))}
        cols = list(params.columns)
        self.nb = {}
        for v, r in zip(params.index, params.itertuples(index=False)):
            r = list(r); ns = [v]
            for c in num:
                i = cols.index(c); lv = self.levels[c]; k = lv.index(r[i])
                for j in (k - 1, k + 1):
                    if 0 <= j < len(lv):
                        rr = r.copy(); rr[i] = lv[j]
                        if tuple(rr) in key:
                            ns.append(key[tuple(rr)])
            self.nb[v] = ns

    def plateau(self, score):
        s = pd.Series(score)
        return pd.Series({v: np.nanmedian(s.reindex(ns).to_numpy()) if s.get(v) is not None and np.isfinite(s.get(v, np.nan)) else np.nan
                          for v, ns in self.nb.items()})


def scores(tr, mask, min_n, col='net'):
    """t-stat per variant on the rows selected by mask; NaN if fewer than min_n trades."""
    g = tr[mask].groupby('vid')[col]
    sc = g.apply(lambda x: tstat(x.to_numpy()) if len(x) >= min_n else np.nan)
    return sc


def pick(tr_by_mkt, grid, mask_fn, min_n):
    """per-market and family-wide plateau picks. tr_by_mkt: {mkt: trades df}; mask_fn(df)-> bool mask."""
    plat = {}
    for m, tr in tr_by_mkt.items():
        sc = scores(tr, mask_fn(tr, m), min_n).reindex(grid.p.index)
        plat[m] = grid.plateau(sc.to_dict())
    P = pd.DataFrame(plat)
    per = {m: (P[m].idxmax() if P[m].notna().any() else None) for m in P}
    fam_score = P.median(axis=1, skipna=True)
    fam = fam_score.idxmax() if fam_score.notna().any() else None
    return per, fam, P


def rolling(tr_by_mkt, grid, start_year, first_trade_year, last_year, min_n, family_wide=True):
    """yearly re-selection on an expanding window [start_year, Y-1]; returns stitched out-of-sample trades."""
    out = {m: [] for m in tr_by_mkt}
    chosen = []
    for Y in range(first_trade_year, last_year + 1):
        per, fam, _ = pick(tr_by_mkt, grid, lambda t, m: (t.year >= start_year) & (t.year < Y), min_n)
        for m, tr in tr_by_mkt.items():
            v = fam if family_wide else per[m]
            if v is None:
                continue
            out[m].append(tr[(tr.vid == v) & (tr.year == Y)])
        chosen.append((Y, fam, per))
    return {m: (pd.concat(x) if x else pd.DataFrame()) for m, x in out.items()}, chosen


# ---------------------------------------------------------------- random control
def random_control(trades, px, mode, n_draws=1000, seed=7):
    """Replace each trade by n_draws trades with the same side, hold and cost: entry at the same time of day on a
    random day of the same year ('tod'), or at a random bar of the same year ('any'); exit on time.
    Returns (p = share of draws with mean >= actual mean, mean of draws)."""
    if len(trades) == 0:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = px.index; val = px.to_numpy(float)
    norm = idx.normalize()
    days = pd.DatetimeIndex(pd.unique(norm))
    res = np.full((n_draws, len(trades)), np.nan)
    for j, r in enumerate(trades.itertuples(index=False)):
        e = r.entry; y = e.year
        if mode == 'tod':
            dy = days[days.year == y]
            t0 = dy[rng.integers(len(dy), size=n_draws)] + (e - e.normalize())
            i0 = idx.searchsorted(t0)
        else:
            lo, hi = np.searchsorted(idx.year, [y, y + 1]) if False else (idx.searchsorted(pd.Timestamp(year=y, month=1, day=1, tz=idx.tz)),
                                                                           idx.searchsorted(pd.Timestamp(year=y + 1, month=1, day=1, tz=idx.tz)))
            i0 = rng.integers(lo, max(hi - 1, lo + 1), size=n_draws)
            t0 = idx[np.minimum(i0, len(idx) - 1)]
        i1 = idx.searchsorted(t0 + r.hold)
        ok = (i0 < len(val)) & (i1 < len(val))
        res[ok, j] = r.side * (val[i1[ok]] / val[i0[ok]] - 1) * 1e4 - r.cost_bp
    means = np.nanmean(res, axis=1)
    actual = trades.net.mean()
    return float((means >= actual).mean()), float(np.nanmean(means))


# ---------------------------------------------------------------- evaluation of one family
def evaluate(family, trs, grid, px, mode, min_n, start12, ends, n_trials_note=''):
    """trs: {mkt: trades df with vid, entry, year, side, hold, gross, cost_bp, net[, r]} (all variants).
    px: {mkt: close Series for random control}. ends: {mkt: last data Timestamp}. Returns (rows, picks)."""
    rows = []
    d19 = lambda t, m: (t.year >= 2019) & (t.year <= 2022)
    per, fam, P19 = pick(trs, grid, d19, min_n)
    last_year = max(e.year for e in ends.values())
    r19, ch19 = rolling(trs, grid, 2019, 2021, last_year, min_n, family_wide=True)
    s12 = min(start12.values())
    r12, ch12 = rolling(trs, grid, s12, s12 + 3, last_year, min_n, family_wide=True)
    r12m, _ = rolling(trs, grid, s12, s12 + 3, last_year, min_n, family_wide=False)
    nvar = len(grid.p)
    for m, tr in trs.items():
        for kind, v in (('family', fam), ('market', per[m])):
            if v is None:
                rows.append({'family': family, 'market': m, 'pick': kind, 'vid': None}); continue
            t = tr[tr.vid == v]
            des = t[(t.year >= 2019) & (t.year <= 2022)]
            tst = t[t.year >= 2023]
            yrs_test = max((ends[m] - pd.Timestamp('2023-01-01', tz=ends[m].tz)).days / 365.25, 0.1)
            # deflated Sharpe on design across this market's variants
            dsg = tr[(tr.year >= 2019) & (tr.year <= 2022)].groupby('vid').net
            srs = dsg.apply(lambda x: x.mean() / x.std(ddof=1) if len(x) >= min_n and x.std(ddof=1) > 0 else np.nan).dropna()
            x = des.net.to_numpy()
            d = dsr(x.mean() / x.std(ddof=1) if len(x) > 2 else np.nan, len(x), stats.skew(x) if len(x) > 2 else 0,
                    stats.kurtosis(x, fisher=False) if len(x) > 3 else 3, max(len(srs), 2), srs.var() if len(srs) > 1 else 0)
            rp, rmean = random_control(tst, px[m], mode) if len(tst) else (np.nan, np.nan)
            rdp, _ = random_control(des, px[m], mode, n_draws=300) if len(des) else (np.nan, np.nan)
            sT = summarize(tst.net, yrs_test)
            row = {'family': family, 'market': m, 'pick': kind, 'vid': v, **{k: grid.p.loc[v, k] for k in grid.p.columns},
                   'plateau19': P19.loc[v, m], 'des_n': len(des), 'des_bp': des.net.mean(), 'des_t': tstat(des.net),
                   'des_rand_p': rdp, 'DSR': d,
                   'test_n': sT['n'], 'test_n_yr': sT.get('n_yr'), 'test_bp': sT['mean'], 'test_t': sT['t'], 'test_p': sT['p1'],
                   'test_bp_2x': (tst.net - tst.cost_bp).mean() if len(tst) else np.nan,
                   'test_t_2x': tstat(tst.net - tst.cost_bp),
                   'rand_p': rp, 'rand_bp': rmean, 'nvar': nvar}
            if 'r' in t:
                row['des_R'] = des.r.mean(); row['test_R'] = tst.r.mean()
            # per-year of test pick (all years) for the report
            row['by_year'] = ' '.join(f"{y}:{g.net.mean():+.0f}({len(g)})" for y, g in t.groupby('year'))
            rows.append(row)
        a = r19[m]; b = r12[m]; c = r12m[m]
        rows.append({'family': family, 'market': m, 'pick': 'R19_roll', 'test_n': len(a),
                     'test_bp': a.net.mean() if len(a) else np.nan, 'test_t': tstat(a.net) if len(a) else np.nan,
                     'test_bp_2x': (a.net - a.cost_bp).mean() if len(a) else np.nan,
                     'by_year': ' '.join(f"{y}:{g.net.mean():+.0f}({len(g)})" for y, g in a.groupby('year')) if len(a) else ''})
        for lab, z in (('R12_roll_fam', b), ('R12_roll_mkt', c)):
            z19 = z[z.year >= 2019] if len(z) else z
            rows.append({'family': family, 'market': m, 'pick': lab, 'test_n': len(z),
                         'test_bp': z.net.mean() if len(z) else np.nan, 'test_t': tstat(z.net) if len(z) else np.nan,
                         'test_bp_2x': (z.net - z.cost_bp).mean() if len(z) else np.nan,
                         'r12_2019on_bp': z19.net.mean() if len(z19) else np.nan, 'r12_2019on_t': tstat(z19.net) if len(z19) else np.nan,
                         'by_year': ' '.join(f"{y}:{g.net.mean():+.0f}({len(g)})" for y, g in z.groupby('year')) if len(z) else ''})
    picks = {'family_pick': fam, 'per_market': per, 'R19_choices': [(y, f) for y, f, _ in ch19],
             'R12_choices': [(y, f) for y, f, _ in ch12]}
    return rows, picks
