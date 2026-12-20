"""F5 daily families: a TOM, b VIX-spike reversion, c gamma regime late-day momentum, d futures TS momentum."""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

E = lib.EDGE
G14 = 'C:/Users/jimka/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/scratch-workspaces/a1003522-d68d-4762-ae07-f93fb5524a56/59237bc3-b039-42e5-a58d-7c45827789a2/scratch-2026-12-08-f40c70/gaps_check/g1_4_paid_data/data/sqz/DIX.csv'
PST = 'C:/Users/jimka/work/nq-es-edge-search/pst_data'
IDX = {'ES': (f'{E}/adaptive/ES_1d.csv', 0.75), 'NQ': (f'{E}/adaptive/NQ_1d.csv', 1.12), 'RTY': (f'{E}/RUT_1d.csv', 0.45),
       'DAX': (f'{E}/intl/DAX_1d.csv', None), 'FTSE': (f'{E}/intl/FTSE_1d.csv', None), 'N225': (f'{E}/intl/N225_1d.csv', None)}


def load_close(m):
    f, _ = IDX[m]
    d = pd.read_csv(f, parse_dates=['Date']).set_index('Date').c.dropna()
    d = d[d.index >= '2011-01-01']
    return d[d.diff() != 0]          # drop stale duplicate closes


def cost_bp(m, px):
    c = IDX[m][1]
    return (c / px * 1e4) if c is not None else np.full(len(px), 2.0)


def mk_trades(vid, c, ent_i, ex_i, m, side=None):
    ent_i = np.asarray(ent_i); ex_i = np.asarray(ex_i)
    pin = c.to_numpy()[ent_i]; pout = c.to_numpy()[ex_i]
    s = np.ones(len(ent_i), int) if side is None else side
    g = s * (pout / pin - 1) * 1e4; cb = cost_bp(m, pin)
    et = c.index[ent_i]
    return pd.DataFrame({'vid': vid, 'entry': et, 'side': s, 'hold': c.index[ex_i] - et, 'gross': g, 'cost_bp': cb, 'net': g - cb})


def run_eval(name, trs, params, num, px, min_n, mode='any'):
    for m in trs:
        trs[m] = trs[m][trs[m].entry >= '2012-01-01'].copy(); trs[m]['year'] = trs[m].entry.dt.year
    ends = {m: px[m].index[-1] for m in trs}; start = {m: 2012 for m in trs}
    rows, picks = lib.evaluate(name, trs, lib.Grid(params, num), px, mode, min_n, start, ends)
    return rows, picks


def tom():
    params = pd.DataFrame(list(itertools.product(range(1, 6), range(1, 6))), columns=['n', 'm']); params.index.name = 'vid'
    trs, px = {}, {}
    for mk in IDX:
        c = load_close(mk); px[mk] = c
        ym = c.index.to_period('M')
        last = np.where(ym[1:] != ym[:-1])[0]           # index of last trading day of each month
        rows = []
        for vid, n, m in params.itertuples():
            ent = last - n; ex = last + m
            ok = (ent >= 0) & (ex < len(c))
            rows.append(mk_trades(vid, c, ent[ok], ex[ok], mk))
        trs[mk] = pd.concat(rows, ignore_index=True)
    return run_eval('F5a_TOM', trs, params, ['n', 'm'], px, 30)


def vix():
    v = pd.read_csv(f'{E}/adaptive/VIX_1d.csv', parse_dates=['Date']).set_index('Date').c
    params = pd.DataFrame(list(itertools.product([10, 20], [0.1, 0.2, 0.3, 0.4], [1, 3, 5, 10])), columns=['p', 'z', 'H'])
    params.index.name = 'vid'
    trs, px = {}, {}
    for mk in ('ES', 'NQ', 'RTY'):
        c = load_close(mk); px[mk] = c
        vv = v.reindex(c.index).ffill()
        rows = []
        for vid, p, z, H in params.itertuples():
            sig = (vv / vv.rolling(int(p)).mean() - 1 > z).to_numpy()
            ent, ex = [], []; i = 0
            while i < len(c) - int(H):
                if sig[i]:
                    ent.append(i); ex.append(i + int(H)); i += int(H)
                else:
                    i += 1
            if ent:
                rows.append(mk_trades(vid, c, ent, ex, mk))
        trs[mk] = pd.concat(rows, ignore_index=True)
    return run_eval('F5b_VIXspike', trs, params, ['p', 'z', 'H'], px, 15)


def gamma():
    gx = pd.read_csv(G14, parse_dates=['date']).set_index('date').gex
    pct = gx.rolling(252, min_periods=200).apply(lambda a: (a[-1] >= a).mean(), raw=True)   # percentile of today in trailing yr
    d = lib.load_m1('USA500IDXUSD')
    d = d[d.index.dayofweek < 5]
    mins = d.index.hour * 60 + d.index.minute
    c = d.c
    day = d.index.tz_localize(None).normalize()
    close16 = c[mins == 959].groupby(day[mins == 959]).last()      # 15:59 bar close = 16:00
    params = pd.DataFrame(list(itertools.product([10, 20, 30], [900, 930])), columns=['g', 't']); params.index.name = 'vid'
    rows = []
    for vid, g, t in params.itertuples():
        pt = c[mins == t - 1].groupby(day[mins == t - 1]).last()     # price at time t (close of the bar before)
        df = pd.DataFrame({'pt': pt, 'c16': close16}).dropna()
        df['prev16'] = df.c16.shift(1)
        prevpct = pct.shift(1).reindex(df.index)
        df = df[(prevpct <= g / 100).to_numpy()].dropna()
        s = np.sign(df.pt - df.prev16).astype(int).to_numpy()
        gross = s * (df.c16 / df.pt - 1).to_numpy() * 1e4
        cb = lib.COST['USA500IDXUSD'] / df.pt.to_numpy() * 1e4
        et = (df.index + pd.to_timedelta(int(t), unit='m')).tz_localize('America/New_York')
        rows.append(pd.DataFrame({'vid': vid, 'entry': et, 'side': s, 'hold': pd.Timedelta(minutes=960 - int(t)),
                                  'gross': gross, 'cost_bp': cb, 'net': gross - cb}))
    trs = {'ES': pd.concat(rows, ignore_index=True)}
    trs['ES'] = trs['ES'][trs['ES'].side != 0]
    return run_eval('F5c_gamma', trs, params, ['g', 't'], {'ES': c}, 30, mode='tod')


def momentum():
    folder = f'{PST}/updated/data'
    sc = pd.read_csv(f'{PST}/repo/data/futures/csvconfig/spreadcosts.csv').set_index('Instrument').SpreadCost
    names = sorted(f[:-4] for f in os.listdir(f'{folder}/adjusted_prices_csv'))
    R = {}; C = {}
    for nm in names:
        adj = pd.read_csv(f'{folder}/adjusted_prices_csv/{nm}.csv', parse_dates=['DATETIME']).set_index('DATETIME').price
        mp = pd.read_csv(f'{folder}/multiple_prices_csv/{nm}.csv', parse_dates=['DATETIME']).set_index('DATETIME').PRICE
        adj = adj.groupby(adj.index.normalize()).last(); mp = mp.groupby(mp.index.normalize()).last().reindex(adj.index).ffill()
        r = (adj.diff() / mp.shift(1)).clip(-0.25, 0.25)
        R[nm] = r; C[nm] = (sc.get(nm, 0) / mp)
    R = pd.DataFrame(R); C = pd.DataFrame(C)
    R = R[R.index >= '2010-01-01']; C = C.reindex(R.index)
    px = (1 + R.fillna(0)).cumprod()
    vol = R.rolling(60, min_periods=40).std() * np.sqrt(256)
    me = R.resample('ME').sum().index
    params = pd.DataFrame({'L': [21, 63, 126, 252]}); params.index.name = 'vid'
    rows = []; sigs = {}
    for vid, L in params.itertuples():
        sig = np.sign(px / px.shift(L) - 1)
        pos = (sig * 0.10 / vol).where(vol > 0)
        posm = pos.reindex(me, method='ffill').reindex(R.index, method='ffill').shift(1)   # monthly rebalance, next day
        n_live = posm.notna().sum(axis=1).replace(0, np.nan)
        pnl = (posm * R).sum(axis=1) / n_live
        turn = (posm.diff().abs() * C).sum(axis=1) / n_live
        net = (pnl - turn).resample('ME').sum(); grossm = pnl.resample('ME').sum(); cm = turn.resample('ME').sum()
        df = pd.DataFrame({'vid': vid, 'entry': net.index, 'side': 1, 'hold': pd.Timedelta(days=30),
                           'gross': grossm.to_numpy() * 1e4, 'cost_bp': cm.to_numpy() * 1e4, 'net': net.to_numpy() * 1e4})
        rows.append(df); sigs[vid] = (posm, R, n_live, C)
    tr = pd.concat(rows, ignore_index=True)
    tr = tr[tr.entry >= '2012-01-01'].copy(); tr['year'] = tr.entry.dt.year
    trs = {'FUT55': tr}
    g = lib.Grid(params, ['L'])
    end = {'FUT55': tr.entry.max()}
    # evaluate without the generic random control (not meaningful for a portfolio); sign-randomised control below
    rows_, picks = lib.evaluate('F5d_TSmom', trs, g, {'FUT55': px.mean(axis=1)}, 'any', 15, {'FUT55': 2012}, end)
    rng = np.random.default_rng(3)
    for row in rows_:
        if row.get('pick') in ('family', 'market') and row.get('vid') is not None:
            posm, Rr, n_live, Cc = sigs[row['vid']]
            mask = posm.index >= '2023-01-01'
            draws = []
            for _ in range(300):
                flip = pd.DataFrame(rng.choice([-1, 1], size=(len(me), posm.shape[1])), index=me, columns=posm.columns)
                f = flip.reindex(Rr.index, method='ffill').shift(1)
                p2 = posm.abs() * f
                pn = ((p2 * Rr).sum(axis=1) / n_live - (p2.diff().abs() * Cc).sum(axis=1) / n_live)[mask]
                draws.append(pn.resample('ME').sum().mean() * 1e4)
            row['rand_p'] = float((np.array(draws) >= row['test_bp']).mean()); row['rand_bp'] = float(np.mean(draws))
    return rows_, picks


if __name__ == '__main__':
    which = sys.argv[1:] or ['tom', 'vix', 'gamma', 'momentum']
    for w in which:
        rows, picks = globals()[w]()
        R = pd.DataFrame(rows)
        R.to_csv(f'{lib.OUT}/res_daily_{w}.csv', index=False)
        json.dump(picks, open(f'{lib.OUT}/picks_daily_{w}.json', 'w'), default=str, indent=1)
        cols = [c for c in ['market', 'pick', 'vid', 'n', 'm', 'p', 'z', 'H', 'g', 't', 'L', 'des_n', 'des_bp', 'des_t', 'test_n',
                            'test_bp', 'test_t', 'test_bp_2x', 'rand_p', 'DSR', 'r12_2019on_bp', 'by_year'] if c in R]
        print(w); print(R[cols].to_string(), flush=True)
