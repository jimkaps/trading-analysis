"""Daily $ P&L streams (1 MNQ each) for: event fade (frozen pick), ORB15 2R, method E (live "NQ ORB E"), IBS-both.
Same NQ data for the three intraday rules: Dukascopy USATECHIDXUSD 1m, 2013 - Nov 2026. IBS-both from cash NDX/SPX daily.
Writes streams.pkl (daily usd) and trades_<name>.csv (with entry/exit times and side, for overlap checks).
"""
import importlib.util
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, '.')
from event_fade_bt import load as load5, DATA  # noqa: E402
import glob

ZC = 'C:/Users/jimka/work/nq-es-edge-search-zipcheck/code/zipcheck'
DAILY = 'C:/Users/jimka/work/nq-es-edge-search-zipcheck/data/adaptive'


def load_m1():
    fs = sorted(glob.glob(f'{DATA}/USATECHIDXUSD_20??_m1.pkl'))
    d = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c']] for f in fs]).sort_index()
    d = d[~d.index.duplicated()]
    med = d.c.rolling(11, center=True, min_periods=3).median()
    for col in ('h', 'l'):
        bad = (d[col] / med - 1).abs() > 0.01
        d.loc[bad, col] = d.loc[bad, ['o', 'c']].max(axis=1) if col == 'h' else d.loc[bad, ['o', 'c']].min(axis=1)
    d.columns = ['open', 'high', 'low', 'close']
    return d


# ---------------------------------------------------------------- ORB15 2R (orb15_2r.pine, fixed 1 MNQ)
def orb15(b):
    """b: 5m bars NY time with o,h,l,c. Range 09:30-09:45, trend = prev RTH close vs SMA20 of RTH closes,
    first 5m close outside the range (signal bars 09:45..14:55) in trend direction -> enter next bar open,
    stop other side, target 2R, flat at the 15:55 bar close. Cost $3.50 per MNQ round trip."""
    t = b.index.hour * 60 + b.index.minute - 570
    b = b[(t >= 0) & (t < 390)].copy(); b['t'] = (b.index.hour * 60 + b.index.minute - 570)
    b['d'] = b.index.normalize()
    rows = []
    rth_close = b.groupby('d').c.last()
    sma = rth_close.rolling(20).mean()
    trend = np.sign(rth_close - sma).shift(1)          # known at today's open
    for d, g in b.groupby('d'):
        tr = trend.get(d, np.nan)
        if not np.isfinite(tr) or tr == 0:
            continue
        rng = g[g.t < 15]
        if len(rng) < 3:
            continue
        hi, lo = rng.h.max(), rng.l.min()
        sig = g[(g.t >= 15) & (g.t < 330)]
        brk = sig[(sig.c > hi) | (sig.c < lo)]
        if brk.empty:
            continue
        first = brk.iloc[0]; s = 1 if first.c > hi else -1
        if s != tr:
            continue
        after = g[g.index > first.name]
        if after.empty:
            continue
        e = after.o.iloc[0]; stop = lo if s == 1 else hi; risk = (e - stop) * s
        if risk <= 0:
            continue
        tgt = e + s * 2 * risk; xp = None; xt = None
        for ts, r in after.iterrows():
            if (s == 1 and r.l <= stop) or (s == -1 and r.h >= stop):
                xp, xt = stop, ts; break
            if (s == 1 and r.h >= tgt) or (s == -1 and r.l <= tgt):
                xp, xt = tgt, ts; break
        if xp is None:
            xp, xt = after.c.iloc[-1], after.index[-1]
        rows.append(dict(date=d.tz_localize(None), entry=after.index[0], exit=xt + pd.Timedelta(minutes=5), side=s,
                         usd=s * (xp - e) * 2 - 3.5, risk_usd=risk * 2))
    return pd.DataFrame(rows)


def main():
    spec = importlib.util.spec_from_file_location('me', f'{ZC}/method_e.py'); me = importlib.util.module_from_spec(spec)
    sys.path.insert(0, ZC); spec.loader.exec_module(me)

    # event fade (frozen pick) from the backtester's trade list
    ef = pd.read_csv('trades_frozen_pick.csv')
    for c in ('entry', 'exit'):
        ef[c] = pd.to_datetime(ef[c], utc=True).dt.tz_convert('America/New_York')
    ef['date'] = ef.entry.dt.normalize().dt.tz_localize(None)
    ef['risk_usd'] = ef.risk_pts * 2

    m1 = load_m1()
    E = me.method_e(m1.tz_convert('UTC'))
    E['date'] = pd.to_datetime(E.date)
    E['risk_usd'] = E.stop * 2
    # E window: entry after 08:30 London, exit 15:55 NY (exact entry minute not returned; whole morning-afternoon)

    b5 = load5()
    O = orb15(b5)

    n, s = pd.read_csv(f'{DAILY}/NDX_1d.csv', index_col=0, parse_dates=True), pd.read_csv(f'{DAILY}/SPX_1d.csv', index_col=0, parse_dates=True)
    idx = n.index.intersection(s.index); n, s = n.loc[idx], s.loc[idx]
    In, Is = (n.c - n.l) / (n.h - n.l), (s.c - s.l) / (s.h - s.l)
    held = pd.Series(False, index=idx); pos = False; last_exit = None; k = 0; tr = []
    for i, t in enumerate(idx):
        if pos:
            held.iloc[i] = True; k += 1
            if In.iloc[i] > 0.8 or k >= 5:
                pos = False; last_exit = t; tr.append((ent, t))
        if not pos and In.iloc[i] < 0.2 and Is.iloc[i] < 0.2 and t != last_exit:
            pos = True; k = 0; ent = t
    ibs_daily = n.c.diff() * held.astype(float) * 2           # 1 MNQ, index points x $2
    # cost $1.24 + 1 tick each way charged on the exit day
    exits = pd.Series([e for _, e in tr]); ibs_daily.loc[exits.values] -= 1.24 + 1.0

    days = pd.bdate_range('2013-01-01', '2026-11-13')
    S = pd.DataFrame(index=days)
    S['EventFade'] = ef.groupby('date').usd.sum().reindex(days).fillna(0)
    S['ORB15'] = O.groupby('date').usd.sum().reindex(days).fillna(0)
    S['MethodE'] = E.groupby('date').usd.sum().reindex(days).fillna(0)
    S['IBSboth'] = ibs_daily.reindex(days).fillna(0)
    S['IBS_held'] = held.reindex(days).fillna(False).astype(bool)
    S.to_pickle('streams.pkl')
    ef.to_csv('trades_eventfade.csv', index=False); O.to_csv('trades_orb15.csv', index=False); E.to_csv('trades_methode.csv', index=False)
    pd.DataFrame(tr, columns=['ent', 'ex']).to_csv('trades_ibsboth.csv', index=False)
    for c in ['EventFade', 'ORB15', 'MethodE', 'IBSboth']:
        print(c, f"total ${S[c].sum():,.0f}", ' '.join(f"{y}:{v:.0f}" for y, v in S[c].groupby(S.index.year).sum().items()))


if __name__ == '__main__':
    main()
