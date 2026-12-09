"""NQ intraday volatility breakout (branch ccr-c1a45780-zniquh, FINDINGS_2026-12-09_prop.md section 4), rebuilt on the
local Dukascopy NQ 1m data (2013 - Nov 2026), plus a full parameter grid.

Rule (as the branch's prop_tpsl.py / vb_downtime.py):
  session 09:30-15:55 NY; a session is valid if > 60% of its minutes have data.
  09:30 open o, prior valid session range r: buy stop o + k*r, sell stop o - k*r.
  first touch in minutes 09:31..15:54 (both levels inside one minute -> no trade); fill at the level, or the minute's
  open if it gapped through. Stop sl x ADR, target tg x ADR (none allowed); stop checked from the fill minute, target
  from the next minute; flat at the 15:54 close. ADR = mean of the last 14 valid session ranges (min 8).
  Costs 1 pt + $1.24 per MNQ round trip ($2/pt).
Extra grid dimensions: band basis (prior range or ADR), ADR length, narrow-day filter (prior range < its N-day
average x thr), last entry time.
Usage: python vb_bt.py base | grid
"""
import glob
import itertools
import sys
import time

import numpy as np
import pandas as pd
from numba import njit

DATA = 'C:/Users/jimka/work/nq-es-edge-search/data/idx'
WS, WE = 570, 955
COST_PTS, COMM, PV = 1.0, 1.24, 2.0
PERIODS = [('2013-17', '2013-01-01', '2017-12-31'), ('2018-22', '2018-01-01', '2022-12-31'),
           ('2023-26', '2023-01-01', '2026-12-31'), ('2019+', '2019-01-01', '2026-12-31')]


def load():
    fs = sorted(glob.glob(f'{DATA}/USATECHIDXUSD_20??_m1.pkl'))
    d = pd.concat([pd.read_pickle(f)[['o', 'h', 'l', 'c']] for f in fs]).sort_index()
    d = d[~d.index.duplicated()]
    med = d.c.rolling(11, center=True, min_periods=3).median()
    for col in ('h', 'l'):
        bad = (d[col] / med - 1).abs() > 0.01
        d.loc[bad, col] = d.loc[bad, ['o', 'c']].max(axis=1) if col == 'h' else d.loc[bad, ['o', 'c']].min(axis=1)
    loc = d.tz_convert('America/New_York') if d.index.tz is not None else d.tz_localize('UTC').tz_convert('America/New_York')
    day = loc.index.normalize().tz_localize(None)
    mins = (loc.index.hour * 60 + loc.index.minute).to_numpy()
    days, di = np.unique(day.to_numpy(), return_inverse=True)
    M = {}
    for k, c in (('O', 'o'), ('H', 'h'), ('L', 'l'), ('C', 'c')):
        a = np.full((len(days), 1440), np.nan); a[di, mins] = loc[c].to_numpy(); M[k] = a
    days = pd.DatetimeIndex(days)
    keep = days.dayofweek < 5
    return days[keep], M['O'][keep], M['H'][keep], M['L'][keep], M['C'][keep]


class Engine:
    def __init__(self):
        self.days, self.O, self.H, self.L, self.C = load()
        H, L, O = self.H[:, WS:WE], self.L[:, WS:WE], self.O[:, WS:WE]
        n = np.sum(~np.isnan(self.C[:, WS:WE]), axis=1)
        self.valid = n > (WE - WS) * 0.6
        with np.errstate(all='ignore'):
            hi, lo = np.nanmax(H, axis=1), np.nanmin(L, axis=1)
        op = np.array([r[~np.isnan(r)][0] if (~np.isnan(r)).any() else np.nan for r in O])
        rng = np.where(self.valid, hi - lo, np.nan)
        self.op = np.where(self.valid, op, np.nan)
        s = pd.Series(rng)
        self.prior = s.ffill().shift(1).to_numpy()
        self.adr = {n: s.rolling(n, min_periods=max(5, int(n * 0.57))).mean().shift(1).ffill().to_numpy() for n in (7, 14, 20, 40)}
        self.avgr = {n: s.rolling(n, min_periods=max(5, n // 2)).mean().shift(1).ffill().to_numpy() for n in (10, 20, 40)}
        self.year = self.days.year.to_numpy()

    def trades(self, k=0.3, sl=0.15, tg=1.0, adr_n=14, band='prior', narrow=0, thr=1.0, last_entry=WE - 1):
        base = self.prior if band == 'prior' else self.adr[adr_n]
        adr = self.adr[adr_n]
        ok = self.valid & ~np.isnan(self.op) & ~np.isnan(base) & (adr > 0)
        if narrow:
            ok &= self.prior < thr * self.avgr[narrow]
        res = sim(self.O, self.H, self.L, self.C, np.where(ok)[0].astype(np.int64), self.op, base, adr, k, sl,
                  tg if tg == tg else -1.0, last_entry)
        d, m, side, e, x, why = res
        keep = side != 0
        t = pd.DataFrame(dict(day=self.days[d[keep]], minute=m[keep], side=side[keep], entry=e[keep], exit=x[keep],
                              why=why[keep]))
        t['pts'] = t.side * (t.exit - t.entry) - COST_PTS
        t['usd'] = t.pts * PV - COMM
        return t


@njit(cache=True)
def sim(O, H, L, C, idx, op, base, adr, k, sl, tg, last_entry):
    n = len(idx)
    d_o = np.zeros(n, np.int64); m_o = np.zeros(n, np.int64); s_o = np.zeros(n, np.int64)
    e_o = np.zeros(n); x_o = np.zeros(n); w_o = np.zeros(n, np.int64)
    for ii in range(n):
        d = idx[ii]; o = op[d]; r = base[d]
        bu = o + k * r; bd = o - k * r
        side = 0; m0 = -1; e = 0.0
        for m in range(WS + 1, min(last_entry + 1, WE)):
            hh = H[d, m]
            if hh != hh:
                continue
            u = hh >= bu; dn = L[d, m] <= bd
            if u and dn:
                break
            if u:
                side = 1; m0 = m; e = max(bu, O[d, m]); break
            if dn:
                side = -1; m0 = m; e = min(bd, O[d, m]); break
        if side == 0:
            continue
        stop = e - side * sl * adr[d]
        tgt = e + side * tg * adr[d] if tg > 0 else np.nan
        x = np.nan; why = 0; lastc = e
        for m in range(m0, WE):
            if H[d, m] != H[d, m]:
                continue
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop):
                x = stop; why = 1; break
            lastc = C[d, m]
            if tg > 0 and m > m0 and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)):
                x = tgt; why = 2; break
        if x != x:
            x = lastc
        d_o[ii] = d; m_o[ii] = m0; s_o[ii] = side; e_o[ii] = e; x_o[ii] = x; w_o[ii] = why
    return d_o, m_o, s_o, e_o, x_o, w_o


def period_stats(t):
    out = {}
    for name, a, b in PERIODS:
        x = t[(t.day >= a) & (t.day <= b)]
        yrs = max((pd.Timestamp(min(b, '2026-11-13')) - pd.Timestamp(a)).days / 365.25, 0.1)
        if len(x) < 5:
            out[name] = (len(x), np.nan, np.nan, np.nan); continue
        out[name] = (len(x), x.usd.mean(), x.usd.mean() / x.usd.std() * np.sqrt(len(x)), x.usd.sum() / yrs)
    return out


def dd(t):
    c = t.usd.cumsum(); return (c.cummax() - c).max()


if __name__ == '__main__':
    t0 = time.time(); E = Engine(); print(f'loaded {len(E.days)} days in {time.time() - t0:.0f}s', flush=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'base'
    if mode == 'base':
        for lab, kw in (('branch pick (target 1 ADR)', {}), ('no target', dict(tg=np.nan)), ('narrow-day filter', dict(narrow=20)),
                        ('narrow + no target', dict(narrow=20, tg=np.nan))):
            t = E.trades(**kw)
            ps = period_stats(t)
            print(lab, ' | '.join(f"{k}: n {v[0]} ${v[1]:.1f}/tr t {v[2]:.2f} ${v[3]:,.0f}/yr" for k, v in ps.items()), f"| DD ${dd(t[t.day >= '2018']):,.0f}")
            yr = t.groupby(t.day.dt.year).usd.sum()
            print('   by year: ' + '  '.join(f"{y}: {v:+,.0f}" for y, v in yr.items()))
        t = E.trades(); t.to_csv('vb_trades_base.csv', index=False)
        # compare with the branch's trade list (its own CFD data, 2017-06+)
        br = pd.read_csv('C:/Users/jimka/AppData/Local/Temp/claude/s/456679208316/scratchpad/ccr/s/vb_trades_tg1.csv', parse_dates=['date'])
        m = br.merge(t, left_on='date', right_on='day', how='outer', indicator=True)
        both = m[m._merge == 'both']
        print(f"branch trades {len(br)}, mine (2017-06+) {int((t.day >= '2017-06-01').sum())}, same day {len(both)}, "
              f"same side {(both.dir == both.side).mean():.0%}, usd corr {both.usd_x.corr(both.usd_y):.2f}")
        rng_ = (both.day >= '2017-06-01') & (both.day <= '2026-11-13')
        print(f"  totals on common days: branch ${both.usd_x.sum():,.0f} mine ${both.usd_y.sum():,.0f}")
    elif mode == 'grid':
        G = dict(k=[0.1, 0.2, 0.3, 0.4, 0.5, 0.7], sl=[0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5], tg=[0.5, 0.75, 1.0, 1.5, 2.0, np.nan],
                 adr_n=[7, 14, 20], band=['prior', 'adr'], narrow=[0, 10, 20, 40], last_entry=[630, 720, WE - 1])
        keys = list(G); rows = []; t0 = time.time()
        combos = list(itertools.product(*G.values()))
        print(len(combos), 'variants', flush=True)
        for i, c in enumerate(combos):
            kw = dict(zip(keys, c))
            t = E.trades(**kw)
            ps = period_stats(t)
            r = dict(kw)
            for name, v in ps.items():
                r[f'n_{name}'], r[f'avg_{name}'], r[f't_{name}'], r[f'yr_{name}'] = v
            r['dd_2018'] = dd(t[t.day >= '2018'])
            rows.append(r)
            if i % 2000 == 0:
                print(i, f'{time.time() - t0:.0f}s', flush=True)
        g = pd.DataFrame(rows); g.to_pickle('vb_grid.pkl'); g.to_csv('vb_grid.csv', index=False)
        print('done', f'{time.time() - t0:.0f}s')
