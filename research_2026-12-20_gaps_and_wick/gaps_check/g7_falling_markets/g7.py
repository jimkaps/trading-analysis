"""G7: short / hedge rules vs IBS-both long. Rules fixed in PREREG.md.
python g7.py design      -> design gates + frozen k (writes out/k.json)
python g7.py validation  -> validation gates (reads out/k.json), crisis table, combined curve
"""
import os, sys, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data'); OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)
LAST = '2026-12-07'          # 2026-12-08 bar is intraday/partial at download time
NQ_COST_PT = 0.75            # round trip, index points
ETF_COST = 0.0003            # per side

DESIGN = ('1990-01-01', '2011-12-31'); VAL = ('2012-01-01', LAST)
CRISES = {'2000-02': ('2000-03-24', '2002-10-09'), '2008': ('2007-10-09', '2009-03-09'),
          '2018Q4': ('2018-09-20', '2018-12-24'), '2020': ('2020-02-19', '2020-03-23'),
          '2022': ('2022-01-03', '2022-10-12')}
D_CRISES = ['2000-02', '2008']; V_CRISES = ['2018Q4', '2020', '2022']
DESIGN_START = {'S1': '2001-01-01', 'S2': '1990-01-01', 'S3': '1990-01-01', 'S4': '2000-09-01', 'S5': None}


def load(sym):
    x = pd.read_csv(os.path.join(DATA, sym + '.csv'), index_col=0, parse_dates=True)
    x = x[~x.index.duplicated()].sort_index()
    return x[x.index <= LAST]


def ibs(x):
    rng = (x.High - x.Low)
    return ((x.Close - x.Low) / rng).where(rng > 0, 0.5)


def build():
    ndx, spx = load('NDX'), load('GSPC')
    idx = ndx.index.intersection(spx.index)
    ndx, spx = ndx.loc[idx], spx.loc[idx]
    d = pd.DataFrame(index=idx)
    d['nc'] = ndx.Close; d['sc'] = spx.Close
    d['nibs'] = ibs(ndx); d['sibs'] = ibs(spx)
    d['nret'] = d.nc.pct_change()                      # close(t-1)->close(t)
    d['n200'] = d.nc.rolling(200).mean(); d['n50'] = d.nc.rolling(50).mean()
    d['s200'] = d.sc.rolling(200).mean()
    d['sdd'] = d.sc / d.sc.rolling(252, min_periods=200).max() - 1
    # other assets on the equity calendar (forward-fill price at most 3 days)
    def adj(sym):
        return load(sym)['Adj Close'].reindex(idx).ffill(limit=3)
    d['vustx'] = adj('VUSTX'); d['tlt'] = adj('TLT'); d['vixy'] = adj('VIXY')
    gcf = load('GC_F')['Close'].reindex(idx).ffill(limit=3).pct_change()
    gld = load('GLD')['Adj Close'].reindex(idx).ffill(limit=3)
    gld_r = gld.pct_change()
    first_full = gld.first_valid_index()
    gold_r = gcf.copy(); gold_r[gold_r.index > first_full] = gld_r[gld_r.index > first_full]
    d['gold_r'] = gold_r
    for c in ['vustx', 'tlt', 'vixy']:
        d[c + '_r'] = d[c].pct_change()
    return d


def ibs_trades(d, side, start, cost_pt=NQ_COST_PT):
    """Event trades; returns daily return stream (position on day t applies to ret of day t)."""
    n = len(d); pos = np.zeros(n); cost = np.zeros(n)
    nibs, sibs, nc = d.nibs.values, d.sibs.values, d.nc.values
    bear = (d.nc < d.n200).values
    ok = (d.index >= start)
    i = 0
    while i < n - 1:
        if side == 'long':
            sig = ok[i] and nibs[i] < 0.2 and sibs[i] < 0.2
        else:
            sig = ok[i] and bear[i] and nibs[i] > 0.8 and sibs[i] > 0.8
        if not sig:
            i += 1; continue
        j = i + 1
        while True:
            pos[j] = 1.0 if side == 'long' else -1.0
            done = (nibs[j] > 0.8) if side == 'long' else (nibs[j] < 0.2)
            if done or (j - i) >= 5 or j == n - 1:
                break
            j += 1
        cost[j] += cost_pt / nc[i]
        i = j          # can re-enter on the exit day's close
    s = pd.Series(pos * d.nret.fillna(0).values - cost, index=d.index)
    held = pd.Series(pos != 0, index=d.index)
    return s, held


def state_stream(d, inpos, ret, cost_rt_frac):
    """inpos: bool on close t -> hold over t->t+1. ret: asset daily return. cost charged per change."""
    p = inpos.astype(float).shift(1).fillna(0)
    chg = p.diff().abs().fillna(p.abs())
    return p * ret.fillna(0) - chg * cost_rt_frac / 2, p


def streams(d, cost_mult=1.0):
    S = {}
    S['IBS'], _ = ibs_trades(d, 'long', '2001-01-01')
    S['S1'], _ = ibs_trades(d, 'short', '2001-01-01', NQ_COST_PT * cost_mult)
    bear2 = (d.nc < d.n200) & (d.n50 < d.n200) & d.n200.notna()
    nq_cost = (NQ_COST_PT * cost_mult / d.nc).shift(1)   # round trip as fraction
    S['S2'], _ = state_stream(d, bear2, -d.nret, nq_cost)
    dd10 = (d.sdd < -0.10)
    S['S3'], _ = state_stream(d, dd10 & d.vustx.notna(), d.vustx_r, 2 * ETF_COST * cost_mult)
    S['S4'], _ = state_stream(d, dd10 & d.gold_r.notna(), d.gold_r, 2 * ETF_COST * cost_mult)
    S['S5'], _ = state_stream(d, (d.sc < d.s200) & d.vixy.notna(), d.vixy_r, 2 * ETF_COST * cost_mult)
    # references
    S['ref_bonds'] = d.vustx_r.fillna(0)
    S['ref_gold'] = d.gold_r.fillna(0)
    S['ref_shortNDX'] = -d.nret.fillna(0)
    return pd.DataFrame(S)


def win(s, a, b):
    return s[(s.index > a) & (s.index <= b)] if a else s[s.index <= b]


def stats(s):
    s = s.dropna()
    if len(s) < 2 or s.std() == 0:
        return dict(n=len(s), tot=0.0, ann=0.0, sh=np.nan, t=np.nan, mdd=0.0)
    eq = s.cumsum(); mdd = (eq - eq.cummax()).min()
    return dict(n=len(s), tot=s.sum(), ann=s.mean() * 252, sh=s.mean() / s.std() * np.sqrt(252),
                t=s.mean() / s.std() * np.sqrt(len(s)), mdd=mdd)


def normal_mask(idx):
    m = pd.Series(True, index=idx)
    for a, b in CRISES.values():
        m[(idx > a) & (idx <= b)] = False
    return m


def show(df, index=False):
    """Plain-text table (this pandas install lacks the to_string formatter)."""
    df = df.reset_index() if index else df
    cols = [str(c) for c in df.columns]
    vals = [[('' if (isinstance(v, float) and v != v) else str(v)) for v in r] for r in df.values.tolist()]
    w = [max(len(c), *(len(r[i]) for r in vals)) if vals else len(c) for i, c in enumerate(cols)]
    lines = ['| ' + ' | '.join(c.rjust(w[i]) for i, c in enumerate(cols)) + ' |',
             '|' + '|'.join('-' * (x + 2) for x in w) + '|']
    lines += ['| ' + ' | '.join(r[i].rjust(w[i]) for i in range(len(cols))) + ' |' for r in vals]
    return chr(10).join(lines)


def fmt(x, pct=True):
    return f'{x*100:+.1f}%' if pct else f'{x:+.2f}'


def design():
    d = build(); S = streams(d)
    print('=== DESIGN (to 2011-12-31) ===')
    k = {}
    ibs_d = win(S['IBS'], '2001-01-01', DESIGN[1])
    vi = ibs_d.std()
    print(f"IBS-both design 2001-11: {stats(ibs_d)}")
    rows = []
    for c in ['S1', 'S2', 'S3', 'S4']:
        st = DESIGN_START[c]
        s = win(S[c], st, DESIGN[1])
        r = stats(s)
        cr = {n: win(S[c], *CRISES[n]).sum() for n in D_CRISES}
        d1 = r['tot'] > 0 and all(v > 0 for v in cr.values())
        held = (s != 0).mean()
        k[c] = float(vi / win(S[c], '2001-01-01', DESIGN[1]).std())
        nm = normal_mask(s.index); norm_ann = s[nm].mean() * 252
        rows.append([c, st[:4] + '-11', r['n'], f"{held*100:.0f}%", fmt(r['tot']), fmt(r['ann']), f"{r['sh']:.2f}",
                     f"{r['t']:.2f}", fmt(r['mdd']), fmt(cr['2000-02']), fmt(cr['2008']), fmt(norm_ann),
                     'pass' if d1 else 'FAIL', f"{k[c]:.2f}"])
    v11 = win(S['S5'], '2011-01-01', '2011-12-31').std()
    k['S5'] = float(win(S['IBS'], '2011-01-01', '2011-12-31').std() / v11)
    cols = ['cand', 'window', 'days', 'in mkt', 'net total', 'net/yr', 'Sharpe', 't', 'maxDD', '2000-02', '2008',
            'normal/yr', 'D1', 'k']
    tab = pd.DataFrame(rows, columns=cols)
    print(show(tab))
    print('S5 k (from 2011):', round(k['S5'], 3))
    # references
    for c in ['ref_bonds', 'ref_gold', 'ref_shortNDX']:
        st = {'ref_bonds': '1990-01-01', 'ref_gold': '2000-09-01', 'ref_shortNDX': '1990-01-01'}[c]
        s = win(S[c], st, DESIGN[1]); r = stats(s)
        print(f"{c}: net/yr {fmt(r['ann'])} Sharpe {r['sh']:.2f} 2000-02 {fmt(win(S[c], *CRISES['2000-02']).sum())} "
              f"2008 {fmt(win(S[c], *CRISES['2008']).sum())}")
    json.dump(k, open(os.path.join(OUT, 'k.json'), 'w'), indent=1)
    tab.to_csv(os.path.join(OUT, 'design.csv'), index=False)


def validation():
    d = build(); S = streams(d); S3x = streams(d, cost_mult=3.0)
    k = json.load(open(os.path.join(OUT, 'k.json')))
    dz = pd.read_csv(os.path.join(OUT, 'design.csv')).set_index('cand')
    print('=== VALIDATION 2012-01-01 ..', LAST, '===  k =', k)
    ibs_v = win(S['IBS'], *VAL); ri = stats(ibs_v)
    print(f"IBS-both alone: net/yr {fmt(ri['ann'])} Sharpe {ri['sh']:.2f} maxDD {fmt(ri['mdd'])} "
          f"crises: " + ' '.join(f"{n} {fmt(win(S['IBS'], *CRISES[n]).sum())}" for n in V_CRISES))
    rows = []; yearly = {}
    for c in ['S1', 'S2', 'S3', 'S4', 'S5']:
        s = win(S[c], *VAL); r = stats(s); r3 = stats(win(S3x[c], *VAL))
        cr = {n: win(S[c], *CRISES[n]).sum() for n in V_CRISES}
        nm = normal_mask(s.index); norm_ann = s[nm].mean() * 252
        comb = ibs_v + k[c] * s; rc = stats(comb)
        corr = np.corrcoef(ibs_v, s)[0, 1]
        v1 = r['tot'] > 0
        v2 = sum(v > 0 for v in cr.values()) >= 2 and sum(cr.values()) > 0
        v3 = norm_ann >= -0.02
        v4 = rc['sh'] >= ri['sh'] and rc['mdd'] > ri['mdd']
        d1 = (dz.loc[c, 'D1'] == 'pass') if c in dz.index else None
        if c == 'S5':
            verdict = 'INCONCLUSIVE' if (v1 and v2 and v3 and v4) else 'FAIL'
        else:
            verdict = 'PASS' if (d1 and v1 and v2 and v3 and v4) else 'FAIL'
        rows.append([c, 'n/a' if d1 is None else ('pass' if d1 else 'FAIL'), f"{(s != 0).mean()*100:.0f}%",
                     fmt(r['ann']), f"{r['sh']:.2f}", f"{r['t']:.2f}", fmt(r3['ann']), fmt(r['mdd']),
                     fmt(cr['2018Q4']), fmt(cr['2020']), fmt(cr['2022']), fmt(norm_ann), f"{corr:+.2f}",
                     f"{rc['sh']:.2f}", fmt(rc['mdd']),
                     ''.join('Y' if v else 'n' for v in (v1, v2, v3, v4)), verdict])
        yearly[c] = s.groupby(s.index.year).sum()
    cols = ['cand', 'D1', 'in mkt', 'net/yr', 'Sharpe', 't', 'net/yr 3x cost', 'maxDD', '2018Q4', '2020', '2022',
            'normal/yr', 'corr IBS', 'comb Sharpe', 'comb maxDD', 'V1-V4', 'verdict']
    tab = pd.DataFrame(rows, columns=cols)
    print(show(tab))
    yearly['IBS'] = ibs_v.groupby(ibs_v.index.year).sum()
    Y = (pd.DataFrame(yearly) * 100).round(1)
    print('\nCalendar-year net % (1x notional), validation:'); print(show(Y, index=True))
    # design-period yearly for crisis context
    yd = {c: win(S[c], DESIGN_START[c] or '2011-01-01', DESIGN[1]) for c in ['S1', 'S2', 'S3', 'S4', 'IBS'] if c != 'IBS'}
    yd['IBS'] = win(S['IBS'], '2001-01-01', DESIGN[1])
    YD = (pd.DataFrame({c: s.groupby(s.index.year).sum() for c, s in yd.items()}) * 100).round(1)
    print('\nCalendar-year net %, design:'); print(show(YD, index=True))
    # references in validation
    for c in ['ref_bonds', 'ref_gold', 'ref_shortNDX']:
        s = win(S[c], *VAL); r = stats(s)
        print(f"{c}: net/yr {fmt(r['ann'])} Sharpe {r['sh']:.2f} " +
              ' '.join(f"{n} {fmt(win(S[c], *CRISES[n]).sum())}" for n in V_CRISES))
    # TLT check for S3
    dd10 = (d.sdd < -0.10)
    alt, _ = state_stream(d, dd10 & d.tlt.notna(), d.tlt_r, 2 * ETF_COST)
    print('S3 with TLT instead of VUSTX, validation:', {kk: (round(v, 4) if isinstance(v, float) else v)
                                                       for kk, v in stats(win(alt, *VAL)).items()})
    tab.to_csv(os.path.join(OUT, 'validation.csv'), index=False); Y.to_csv(os.path.join(OUT, 'yearly_val.csv'))
    YD.to_csv(os.path.join(OUT, 'yearly_design.csv'))
    pd.DataFrame({c: win(S[c], *VAL) for c in ['IBS', 'S1', 'S2', 'S3', 'S4', 'S5']}).to_csv(
        os.path.join(OUT, 'val_streams.csv'))


if __name__ == '__main__':
    {'design': design, 'validation': validation}[sys.argv[1]]()
