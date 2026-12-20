"""Deep carry search (PREREG.md). Loader and cost model follow gaps_check/g1_4_paid_data/code/t3_carry.py and
trend_futures.py (same formulas, re-implemented here so any instrument can be loaded; those files are not modified)."""
import itertools
import os
import numpy as np
import pandas as pd

BASE = os.path.expanduser('~/work/nq-es-edge-search')
REPO = os.path.join(BASE, 'pst_data', 'repo', 'data', 'futures')
UPD = os.path.join(BASE, 'pst_data', 'updated', 'data')
REPO_END = '2024-03-28'
FX_END = '2021-12-31'          # HANDOFF.md item 6: FX 2022+ locked
LOCK_START = '2024-04-01'      # user's lock: metals and FX from Apr 2024

SECTORS = {
    'ENERGY': 'BRENT_W CRUDE_W GASOIL GASOILINE GAS_US HEATOIL',
    'METALS': 'COPPER GOLD PALLAD PLAT SILVER',
    'GRAINS': 'CORN WHEAT REDWHEAT WHEAT_ICE OATIES RICE SOYBEAN SOYMEAL SOYOIL CANOLA',
    'SOFTS': 'COCOA COCOA_LDN COTTON2 OJ SUGAR11 SUGAR_WHITE',
    'LIVESTOCK': 'FEEDCOW LEANHOG LIVECOW MILK',
}
SECTORS = {k: v.split() for k, v in SECTORS.items()}
UNIVERSES = dict(SECTORS)
UNIVERSES['ALLCOM'] = sum(SECTORS.values(), [])
UNIVERSES['BONDS'] = ('US2 US5 US10 US20 US30 GILT BUND BOBL SHATZ BUXL OAT BTP BTP3 BONO JGB CAD5 CAD10 CH10 KR3 '
                      'KR10').split()
UNIVERSES['EQUITY'] = ('SP500 NASDAQ RUSSELL DOW SP400 FTSE100 FTSE250 DAX CAC AEX IBEX SMI OMX EUROSTX HANG NIKKEI '
                       'TOPIX KOSPI MSCISING FTSECHINAA').split()
UNIVERSES['FX'] = 'AUD CAD CHF EUR GBP JPY MXP NZD BRE ZAR NOK SEK PLN CZK'.split()
ORDER = ['ALLCOM', 'ENERGY', 'METALS', 'GRAINS', 'SOFTS', 'LIVESTOCK', 'BONDS', 'EQUITY', 'FX']
MIN_N = {'METALS': 3, 'LIVESTOCK': 3}
METALS_ALL = set(SECTORS['METALS']) | {'GOLD_micro', 'COPPER-micro', 'GOLD-mini', 'COPPER-mini', 'SILVER-mini'}
FX_ALL = set(UNIVERSES['FX']) | {'AUD_micro', 'CAD_micro', 'CHF_micro', 'EUR_micro', 'GBP_micro', 'JPY_mini',
                                 'EUR_mini'}
MICRO = {
    'MICRO_COM': ['GOLD_micro', 'COPPER-micro', 'CRUDE_W_micro', 'GAS_US_mini', 'GASOILINE_micro', 'CORN_mini',
                  'WHEAT_mini', 'SOYBEAN_mini'],
    'MICRO_EQ': ['SP500_micro', 'NASDAQ_micro', 'RUSSELL', 'DOW'],
    'MICRO_FX': ['AUD_micro', 'CAD_micro', 'CHF_micro', 'EUR_micro', 'GBP_micro', 'JPY_mini'],
    'US_BONDS4': ['US2', 'US5', 'US10', 'US20'],
}
MICRO_PARENT = {'MICRO_COM': 'ALLCOM', 'MICRO_EQ': 'EQUITY', 'MICRO_FX': 'FX', 'US_BONDS4': 'BONDS'}

L_GRID = [1, 5, 21, 63, 126, 252]
Q_GRID = [0.20, 1 / 3, 0.50]  # 0.33 in PREREG = one third
CATS = dict(smooth=['SMA', 'EMA'], norm=['raw', 'vol'], reb=['W', 'M'], wt=['iv', 'eq'], pvt=['static', 'dyn'])


def grid(universe):
    neutral = [False, True] if universe == 'ALLCOM' else [False]
    keys = ['mode', 'L', 'smooth', 'norm', 'q', 'reb', 'wt', 'pvt', 'neutral']
    vals = [['LS', 'LO'], L_GRID, CATS['smooth'], CATS['norm'], Q_GRID, CATS['reb'], CATS['wt'], CATS['pvt'], neutral]
    return [dict(zip(keys, v)) for v in itertools.product(*vals)]


def vkey(p):
    return f"{p['mode']}|L{p['L']}|{p['smooth']}|{p['norm']}|q{p['q']:.2f}|{p['reb']}|{p['wt']}|{p['pvt']}|{'N' if p['neutral'] else 'X'}"


# ---------------------------------------------------------------- data
_cfg = {}


def config():
    if not _cfg:
        _cfg['cfg'] = pd.read_csv(REPO + '/csvconfig/instrumentconfig.csv').set_index('Instrument').fillna(0)
        _cfg['spread'] = pd.read_csv(REPO + '/csvconfig/spreadcosts.csv').set_index('Instrument').SpreadCost
    return _cfg['cfg'], _cfg['spread']


def yearfrac(c):
    c = c.astype('int64') // 100
    return c // 100 + (c % 100) / 12.0


def fix_sugar_white(f):
    """trend_futures.fix_errors (PREREG_PARAMS amendment 1): misprinted white sugar prices 1989-93."""
    q = f.PRICE / f.PRICE.rolling(11, center=True, min_periods=3).median()
    f = f[(q >= 0.5) & (q <= 2)].copy()
    day = pd.Timestamp('1989-07-17')
    step = f.adj.loc[day] - f.adj.loc[:day].iloc[-2]
    f.loc[f.index < day, 'adj'] += step
    return f


def instrument_cost(name, recent_price):
    cfg, spread = config()
    c = cfg.loc[name]
    value = recent_price * c.Pointsize
    commission = max(c.PerBlock / value, c.PerTrade / value, c.Percentage)
    return max(spread[name] / recent_price, 0.0001) + commission


def read_market(name, folder=REPO, file=None, end=None, cost_name=None, allow_locked=False):
    file = file or name
    if not allow_locked and folder == UPD and (name in METALS_ALL | FX_ALL or file in METALS_ALL | FX_ALL):
        raise PermissionError(f'{name}: metals/FX after Mar 2024 are a locked window (PREREG section 4)')
    adj = pd.read_csv(f'{folder}/adjusted_prices_csv/{file}.csv', parse_dates=['DATETIME']).set_index('DATETIME').price
    mp = pd.read_csv(f'{folder}/multiple_prices_csv/{file}.csv', parse_dates=['DATETIME']).set_index('DATETIME').sort_index()
    f = pd.DataFrame({'adj': adj.sort_index().resample('1D').last()})
    m = mp[['PRICE', 'PRICE_CONTRACT']].resample('1D').last().ffill()
    both = mp.dropna(subset=['PRICE', 'CARRY', 'CARRY_CONTRACT', 'PRICE_CONTRACT'])
    c = both[['CARRY', 'CARRY_CONTRACT', 'PRICE', 'PRICE_CONTRACT']].rename(columns=lambda x: 'c_' + x).resample('1D').last()
    f = f.join(m).join(c).dropna(subset=['adj'])
    f[['PRICE', 'PRICE_CONTRACT']] = f[['PRICE', 'PRICE_CONTRACT']].ffill()
    f = f[f.index.dayofweek < 5].dropna(subset=['PRICE'])
    if name == 'SUGAR_WHITE':
        f = fix_sugar_white(f)
    if name in FX_ALL:
        end = min(pd.Timestamp(end or '2100-01-01'), pd.Timestamp(FX_END))
    if end is not None:
        f = f.loc[:end]
    dt = yearfrac(f.c_PRICE_CONTRACT.fillna(0)) - yearfrac(f.c_CARRY_CONTRACT.fillna(0))
    raw = (f.c_CARRY - f.c_PRICE) / f.c_PRICE / dt.where(dt != 0)
    f['carry'] = raw.where(f.c_PRICE > 0).replace([np.inf, -np.inf], np.nan).clip(-3, 3)
    cn = cost_name or file
    rp = pd.read_csv(f'{REPO}/multiple_prices_csv/{cn}.csv', parse_dates=['DATETIME']).set_index('DATETIME').PRICE
    recent = rp.loc['2023-01-01':REPO_END].median()
    f.attrs['cost'] = instrument_cost(cn, recent)
    f.attrs['recent'] = recent
    f.attrs['cost_name'] = cn
    return f


class Panel:
    """Daily arrays on a business-day calendar for one universe; signals precomputed for every (L, smooth, norm)."""

    def __init__(self, data, start='1986-01-01', end=REPO_END, groups=None, min_n=4):
        cal = pd.bdate_range(start, end)
        self.cal, self.names, self.min_n = cal, list(data), min_n
        T, N = len(cal), len(self.names)
        self.ret, self.roll = np.zeros((T, N)), np.zeros((T, N), bool)
        self.vol, self.live = np.full((T, N), np.nan), np.zeros((T, N), bool)
        self.sig = {}
        self.cost = np.array([data[n].attrs['cost'] for n in self.names])
        sigs = {}
        for j, n in enumerate(self.names):
            f = data[n]
            ret = f.adj.diff() / f.PRICE.shift()
            vol = (ret.rolling(60).std() * np.sqrt(252)).clip(lower=0.01)
            live = pd.Series(np.arange(len(f)) >= 250, index=f.index)
            roll = f.PRICE_CONTRACT.ne(f.PRICE_CONTRACT.shift())
            self.ret[:, j] = ret.reindex(cal).fillna(0.0).values
            self.roll[:, j] = roll.reindex(cal).astype(float).fillna(0.0).values > 0
            self.vol[:, j] = vol.reindex(cal).ffill(limit=10).values
            self.live[:, j] = live.reindex(cal).astype(float).ffill(limit=10).fillna(0.0).values > 0
            for L in L_GRID:
                mp = max(1, int(0.6 * L))
                sma = f.carry.rolling(L, min_periods=mp).mean()
                ema = f.carry.ewm(span=L, min_periods=mp, ignore_na=True).mean() if L > 1 else sma
                ema = ema.where(f.carry.notna().rolling(L, min_periods=1).sum() >= 1)  # stop EMA carrying stale values forever
                for sm, s in (('SMA', sma), ('EMA', ema)):
                    for nm in ('raw', 'vol'):
                        x = s if nm == 'raw' else s / vol
                        sigs.setdefault((L, sm, nm), {})[n] = x.reindex(cal).ffill(limit=10).values
        for k, d in sigs.items():
            self.sig[k] = np.column_stack([d[n] for n in self.names])
        self.groups = None
        if groups:
            self.groups = [np.array([self.names.index(n) for n in g if n in self.names], dtype=int) for g in groups.values()]
            self.groups = [g for g in self.groups if len(g)]
        per = cal.to_period('M')
        self.reb = {'M': np.where(np.append(per[1:] != per[:-1], False))[0]}
        wk = cal.to_period('W')
        self.reb['W'] = np.where(np.append(wk[1:] != wk[:-1], False))[0]
        self.year = cal.year.values

    # ------------------------------------------------------------ weights
    def _leg_weights(self, S, V, valid, q, mode, wt):
        Sm = np.where(valid, S, np.nan)
        rank = pd.DataFrame(Sm).rank(axis=1, method='first').values
        n = valid.sum(1)
        k = np.maximum(1, np.floor(q * n + 1e-9)).astype(float)
        b = 1.0 / V if wt == 'iv' else np.full_like(V, 1 / 0.2)
        if mode == 'TS':  # reference only: sign of carry, equal risk across live markets
            return np.nan_to_num(np.where(valid, np.sign(Sm) * b / np.maximum(n, 1)[:, None], 0.0)), n
        longm = valid & (rank > (n - k)[:, None])
        W = np.where(longm, (0.5 if mode == 'LS' else 1.0) * b / k[:, None], 0.0)
        if mode == 'LS':
            shortm = valid & (rank <= k[:, None])
            W = W - np.where(shortm, 0.5 * b / k[:, None], 0.0)
        return np.nan_to_num(W), n

    def weights(self, p):
        R = self.reb[p['reb']]
        S = self.sig[(p['L'], p['smooth'], p['norm'])][R]
        V = self.vol[R]
        valid = ~np.isnan(S) & self.live[R] & ~np.isnan(V)
        if p['neutral'] and self.groups:
            W = np.zeros_like(S)
            ng = np.zeros(len(R))
            parts = []
            for g in self.groups:
                Wg, n = self._leg_weights(S[:, g], V[:, g], valid[:, g], p['q'], p['mode'], p['wt'])
                ok = n >= 3
                parts.append((g, Wg * ok[:, None]))
                ng += ok
            for g, Wg in parts:
                W[:, g] += Wg / np.maximum(ng, 1)[:, None]
            ntot = valid.sum(1)
        else:
            W, ntot = self._leg_weights(S, V, valid, p['q'], p['mode'], p['wt'])
        W[ntot < self.min_n] = 0.0
        return R, W

    # ------------------------------------------------------------ backtest
    def _pnl(self, R, W):
        T = len(self.cal)
        idx = np.searchsorted(R, np.arange(T), side='right') - 1
        decided = np.where((idx >= 0)[:, None], W[np.maximum(idx, 0)], 0.0)
        held = np.vstack([np.zeros((1, W.shape[1])), decided[:-1]])
        earning = np.vstack([np.zeros((1, W.shape[1])), held[:-1]])
        prev = np.vstack([np.zeros((1, W.shape[1])), held[:-1]])
        turnover = np.abs(held - prev) + 2 * np.abs(earning) * self.roll
        g = (earning * self.ret).sum(1)
        c = (turnover * self.cost).sum(1)
        return g, c, held

    def run(self, p, return_held=False):
        R, W = self.weights(p)
        g, c, held = self._pnl(R, W)
        if p['pvt'] == 'dyn':
            sd = pd.Series(g).rolling(126, min_periods=60).std().values * np.sqrt(252)
            sc = np.clip(0.10 / sd[R], 0.25, 4.0)
            sc = np.where(np.isfinite(sc), sc, 1.0)
            W = W * sc[:, None]
            g, c, held = self._pnl(R, W)
        return (g, c, held) if return_held else (g, c)

    def yearly(self, g, c):
        """per calendar year: n, sum g, sum c, sum g^2, sum g c, sum c^2 (lets any whole-year window and cost multiple
        be scored without re-running)."""
        y = self.year - 1986
        nb = y.max() + 1
        out = [np.bincount(y, minlength=nb).astype(float)]
        for w in (g, c, g * g, g * c, c * c):
            out.append(np.bincount(y, weights=w, minlength=nb))
        return np.array(out)  # 6 x years


def agg_sharpe(A, y0, y1, mult=1.0):
    """A: (..., 6, years) yearly aggregates; window years y0..y1 inclusive. Returns Sharpe (annualised), t, n."""
    sl = slice(y0 - 1986, y1 - 1986 + 1)
    s = A[..., :, sl].sum(-1)
    n, sg, sc, sgg, sgc, scc = [s[..., i] for i in range(6)]
    s1 = sg - mult * sc
    s2 = sgg - 2 * mult * sgc + mult ** 2 * scc
    with np.errstate(invalid='ignore', divide='ignore'):
        m = s1 / n
        sd = np.sqrt(np.maximum(s2 / n - m * m, 0))
        sh = m / sd * np.sqrt(252)
    sh = np.where(sd > 1e-12, sh, np.nan)
    return sh, sh * np.sqrt(n / 252), n


def stats(r):
    r = pd.Series(r).dropna()
    if len(r) < 20 or r.std() == 0:
        return dict(sharpe=np.nan, t=np.nan, ann=np.nan, vol=np.nan, maxdd=np.nan, n_days=len(r))
    eq = r.cumsum()
    dd = eq - eq.cummax().clip(lower=0)
    return dict(sharpe=r.mean() / r.std() * np.sqrt(252), t=r.mean() / r.std() * np.sqrt(len(r)), ann=r.mean() * 252,
                vol=r.std() * np.sqrt(252), maxdd=-dd.min(), n_days=len(r))


def load_universe(u, folder=REPO, alias=None, end=REPO_END, allow_locked=False):
    data = {}
    for n in UNIVERSES[u] if u in UNIVERSES else MICRO[u]:
        file = (alias or {}).get(n, n)
        if folder == UPD and not os.path.exists(f'{folder}/multiple_prices_csv/{file}.csv'):
            continue
        data[n] = read_market(n, folder, file, end=end, allow_locked=allow_locked)
    return data


def make_panel(u, data, start='1986-01-01', end=REPO_END, min_n=None):
    groups = {k: v for k, v in SECTORS.items()} if u == 'ALLCOM' else None
    if u in UNIVERSES and u not in ('ALLCOM',) and min_n is None:
        min_n = MIN_N.get(u, 4)
    return Panel(data, start, end, groups, min_n or 4)
