"""Framework for testing 'adaptive' parameter methods against static and random baselines.

A strategy family is a grid of parameter sets. Each set yields a trade table (entry time, exit time, net %).
Adaptive methods then choose, at every decision date, which set (or whether) to trade, using ONLY trades that
had already CLOSED before that date. Everything is judged on the same later period.

Baselines that adaptation has to beat:
  static_first   : pick the best set on the first training window once, never change it
  ensemble       : trade every set at 1/K weight (no optimisation at all)
  random_select  : same schedule as the adaptive method but a random set each time (2,000 draws = the luck band)
"""
import numpy as np
import pandas as pd
from numba import njit


# ---------------------------------------------------------------- BTC 1h Bollinger breakout family
@njit(cache=True)
def _bb_trades(o, h, l, c, mid, up, lo, atr, sl_mult, tb, fee):
    n = len(c)
    out_i, out_j, out_net = [], [], []
    i = 30
    while i < n - 2:
        d = 0
        if c[i] > up[i] and c[i - 1] <= up[i - 1]:
            d = 1
        elif c[i] < lo[i] and c[i - 1] >= lo[i - 1]:
            d = -1
        if d == 0 or np.isnan(atr[i]) or np.isnan(mid[i]):
            i += 1
            continue
        e = i + 1
        entry = o[e]
        stop = entry - d * sl_mult * atr[i]
        exit_px = c[e]
        j = e
        done = False
        while j < n and not done:
            m_prev = mid[j - 1]
            if d == 1:
                if m_prev > stop:
                    stop = m_prev
                if o[j] <= stop:
                    exit_px = o[j]; done = True
                elif l[j] <= stop:
                    exit_px = stop; done = True
            else:
                if m_prev < stop:
                    stop = m_prev
                if o[j] >= stop:
                    exit_px = o[j]; done = True
                elif h[j] >= stop:
                    exit_px = stop; done = True
            if not done and (j - e + 1) >= tb:
                exit_px = c[j]; done = True
            if not done:
                j += 1
        if not done:
            break
        out_i.append(e); out_j.append(j)
        out_net.append(d * (exit_px / entry - 1.0) * 100.0 - fee)
        i = j + 1 if j > i else i + 1
    return np.array(out_i), np.array(out_j), np.array(out_net)


def bb_family(df, lens, ks, sls, tbs, fee):
    """df: hourly OHLC with DatetimeIndex. Returns (trades DataFrame, list of param tuples)."""
    o, h, l, c = (df[x].to_numpy(float) for x in ("o", "h", "l", "c"))
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[np.nan, c[:-1]]), np.abs(l - np.r_[np.nan, c[:-1]])))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    idx = df.index.values
    rows, params = [], []
    for ln in lens:
        mid = pd.Series(c).rolling(ln).mean().to_numpy()
        sd = pd.Series(c).rolling(ln).std(ddof=0).to_numpy()
        for k in ks:
            up, lo = mid + k * sd, mid - k * sd
            for sl in sls:
                for tb in tbs:
                    ei, xj, net = _bb_trades(o, h, l, c, mid, up, lo, atr, sl, tb, fee)
                    cid = len(params); params.append((ln, k, sl, tb))
                    rows.append(pd.DataFrame({"combo": cid, "entry": idx[ei], "exit": idx[xj], "net": net,
                                              "ei": ei}))
    return pd.concat(rows, ignore_index=True), params


# ---------------------------------------------------------------- QQQ daily IBS family
def ibs_family(df, thrs, rsis, fridays, exits, fee):
    """Daily bars. Signal and fill at the close of day i (optimistic, see report). Exit 'prevhigh' = first close
    above the prior day's high (max 5 days); 'next' = next close."""
    o, h, l, c = (df[x].to_numpy(float) for x in ("Open", "High", "Low", "Close"))
    n = len(c)
    ibs = (c - l) / np.where(h - l > 0, h - l, np.nan)
    dc = np.diff(c, prepend=np.nan)
    g = pd.Series(np.maximum(dc, 0)).rolling(2).mean().to_numpy()
    ls = pd.Series(np.maximum(-dc, 0)).rolling(2).mean().to_numpy()
    rsi = 100 - 100 / (1 + g / np.where(ls > 0, ls, np.nan))
    rsi = np.where(ls == 0, 100, rsi)
    dow = df.index.dayofweek.to_numpy()
    idx = df.index.values
    rows, params = [], []
    for t in thrs:
        for r in rsis:
            for fr in fridays:
                for ex in exits:
                    sig = (ibs < t) & (rsi < r)
                    if fr == "nofri":
                        sig &= dow != 4
                    ei, xj, net = [], [], []
                    i = 20
                    while i < n - 1:
                        if not sig[i]:
                            i += 1; continue
                        j = i + 1
                        if ex == "prevhigh":
                            while j < n - 1 and c[j] <= h[j - 1] and (j - i) < 5:
                                j += 1
                        ei.append(i); xj.append(j); net.append((c[j] / c[i] - 1) * 100 - fee)
                        i = j + 1
                    cid = len(params); params.append((t, r, fr, ex))
                    rows.append(pd.DataFrame({"combo": cid, "entry": idx[ei], "exit": idx[xj], "net": net,
                                              "ei": ei}))
    return pd.concat(rows, ignore_index=True), params


# ---------------------------------------------------------------- scoring
def score(tr, start=None, end=None, label=""):
    """tr: trades with entry/exit/net, unit notional per trade. Returns dict of summary stats."""
    tr = tr.sort_values("exit")
    if start is not None:
        tr = tr[tr.entry >= start]
    if end is not None:
        tr = tr[tr.entry < end]
    if len(tr) < 5:
        return dict(label=label, n=len(tr))
    net = tr.net.to_numpy()
    d = tr.set_index("exit").net.resample("D").sum()
    eq = d.cumsum()
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    y = tr.groupby(tr.exit.dt.year).net.sum()
    return dict(label=label, n=len(tr), per_trade=net.mean(), t=net.mean() / (net.std(ddof=1) / np.sqrt(len(net))),
                pct_per_yr=net.sum() / yrs, maxdd=(eq.cummax() - eq).max(),
                sharpe=d.mean() / d.std() * np.sqrt(365) if d.std() > 0 else np.nan,
                yrs_pos=f"{int((y > 0).sum())}/{len(y)}")


def decision_dates(start, end, months=3):
    return list(pd.date_range(start, end, freq=f"{months}MS"))


# ---------------------------------------------------------------- adaptive selection
def _stats_by_combo(T, lo, hi, metric):
    w = T[(T.exit >= lo) & (T.exit < hi)]
    g = w.groupby("combo").net
    n = g.size()
    if metric == "mean":
        v = g.mean()
    elif metric == "t":
        v = g.mean() / (g.std(ddof=1) / np.sqrt(n))
    else:
        raise ValueError(metric)
    return v[n >= 8]


def walk_forward(T, dates, window_months, metric="mean"):
    """At each date choose the best combo on trades closed in the trailing window (None = expanding);
    trade it until the next date. Returns (trades, chosen list)."""
    out, chosen = [], []
    first = T.exit.min()
    for a, b in zip(dates[:-1], dates[1:]):
        lo = first if window_months is None else a - pd.DateOffset(months=window_months)
        v = _stats_by_combo(T, lo, a, metric).dropna()
        if len(v) == 0:
            chosen.append(None); continue
        cid = v.idxmax(); chosen.append(cid)
        out.append(T[(T.combo == cid) & (T.entry >= a) & (T.entry < b)])
    return pd.concat(out), chosen


def random_select(T, dates, K, rng, ndraw=2000, start=None, end=None):
    """Luck band: same schedule, a random combo each period."""
    by = {}
    for cid, g in T.groupby("combo"):
        by[cid] = g
    res = []
    for _ in range(ndraw):
        parts = [by[rng.integers(K)] for _ in dates[:-1]]
        out = [p[(p.entry >= a) & (p.entry < b)] for p, a, b in zip(parts, dates[:-1], dates[1:])]
        res.append(score(pd.concat(out), label="rand"))
    return pd.DataFrame(res)


def ensemble(T, K, start, end):
    """All combos at 1/K weight each."""
    x = T[(T.entry >= start) & (T.entry < end)].copy()
    x["net"] = x.net / K
    return x


def regime_walk_forward(T, dates, window_months, regime, metric="mean"):
    """Predictable parameter change: learn which combo is best in each market regime from closed trades, and
    switch to the combo that was best in the CURRENT regime (regime tag is a column on T known at entry)."""
    out = []
    first = T.exit.min()
    for a, b in zip(dates[:-1], dates[1:]):
        lo = first if window_months is None else a - pd.DateOffset(months=window_months)
        w = T[(T.exit >= lo) & (T.exit < a)]
        best = {}
        for r, gr in w.groupby(regime):
            g = gr.groupby("combo").net
            n = g.size()
            v = (g.mean() if metric == "mean" else g.mean() / (g.std(ddof=1) / np.sqrt(n)))[n >= 5].dropna()
            if len(v):
                best[r] = v.idxmax()
        cur = T[(T.entry >= a) & (T.entry < b)]
        keep = [cur[(cur[regime] == r) & (cur.combo == cid)] for r, cid in best.items()]
        if keep:
            out.append(pd.concat(keep))
    return pd.concat(out)


def gate_perf(T, ntrades, base=None):
    """Equity-curve gate: take a trade only if the mean of the last `ntrades` CLOSED trades of the same combo is > 0.
    Returns the boolean mask over T."""
    keep = np.zeros(len(T), bool)
    for cid, g in T.groupby("combo"):
        g = g.sort_values("entry")
        ex = g.exit.to_numpy(); en = g.entry.to_numpy(); nt = g.net.to_numpy()
        order = np.argsort(ex); ex_s = ex[order]; cs = np.r_[0, np.cumsum(nt[order])]
        pos = np.searchsorted(ex_s, en, side="left")        # number of trades closed before each entry
        lo = np.maximum(pos - ntrades, 0)
        cnt = pos - lo
        m = np.where(cnt >= max(5, ntrades // 2), (cs[pos] - cs[lo]) / np.maximum(cnt, 1), np.nan)
        keep[g.index.values] = np.where(np.isnan(m), True, m > 0)   # no history yet -> trade
    return keep


def family_gate(T, months_back, start, end):
    """Regime detector for 'does this whole strategy family work right now?': at each month start, average the net of
    ALL closed trades of ALL sets over the trailing `months_back` months; trade this month only if that average > 0.
    Returns a boolean mask over T (trades entered before `start` are kept True)."""
    mask = np.ones(len(T), bool)
    ex, en, nt = T.exit.to_numpy(), T.entry.to_numpy(), T.net.to_numpy()
    for a in pd.date_range(start, end, freq="MS"):
        b = a + pd.DateOffset(months=1)
        lo = a - pd.DateOffset(months=months_back)
        w = (ex >= np.datetime64(lo)) & (ex < np.datetime64(a))
        on = nt[w].mean() > 0 if w.sum() > 20 else True
        mask[(en >= np.datetime64(a)) & (en < np.datetime64(b))] = on
    return mask


# ================================================================ generic families for the no-edge study (7 Dec)
@njit(cache=True)
def bb_gen(o, h, l, c, mid, up, lo, atr, sl_mult, tb, fee, mode):
    """mode 1 = breakout (trade with the first close outside the band, stop trails to the middle band);
    mode -1 = fade (trade against it, target = middle band, fixed ATR stop). Stop counted first. fee = array per bar (%)."""
    n = len(c)
    oi, oj, on = [], [], []
    i = 110
    while i < n - 2:
        d = 0
        if c[i] > up[i] and c[i - 1] <= up[i - 1]:
            d = 1 * mode
        elif c[i] < lo[i] and c[i - 1] >= lo[i - 1]:
            d = -1 * mode
        if d == 0 or np.isnan(atr[i]) or np.isnan(mid[i]):
            i += 1
            continue
        e = i + 1
        entry = o[e]
        stop = entry - d * sl_mult * atr[i]
        xp = c[e]; j = e; done = False
        while j < n and not done:
            mp = mid[j - 1]
            if mode == 1:
                if d == 1 and mp > stop:
                    stop = mp
                if d == -1 and mp < stop:
                    stop = mp
            if d == 1:
                if o[j] <= stop: xp = o[j]; done = True
                elif l[j] <= stop: xp = stop; done = True
                elif mode == -1 and o[j] >= mp: xp = o[j]; done = True
                elif mode == -1 and h[j] >= mp: xp = mp; done = True
            else:
                if o[j] >= stop: xp = o[j]; done = True
                elif h[j] >= stop: xp = stop; done = True
                elif mode == -1 and o[j] <= mp: xp = o[j]; done = True
                elif mode == -1 and l[j] <= mp: xp = mp; done = True
            if not done and (j - e + 1) >= tb:
                xp = c[j]; done = True
            if not done:
                j += 1
        if not done:
            break
        oi.append(e); oj.append(j); on.append(d * (xp / entry - 1.0) * 100.0 - fee[e])
        i = j + 1
    return np.array(oi), np.array(oj), np.array(on)


def bb_gen_family(df, mode, lens, ks, sls, tbs, fee_arr):
    o, h, l, c = (df[x].to_numpy(float) for x in ("o", "h", "l", "c"))
    pc = np.r_[np.nan, c[:-1]]
    atr = pd.Series(np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))).rolling(14).mean().to_numpy()
    idx = df.index.values; rows, P = [], []
    for ln in lens:
        mid = pd.Series(c).rolling(ln).mean().to_numpy(); sd = pd.Series(c).rolling(ln).std(ddof=0).to_numpy()
        for k in ks:
            for sl in sls:
                for tb in tbs:
                    ei, xj, net = bb_gen(o, h, l, c, mid, mid + k * sd, mid - k * sd, atr, sl, tb, fee_arr, mode)
                    cid = len(P); P.append((ln, k, sl, tb))
                    rows.append(pd.DataFrame({"combo": cid, "entry": idx[ei], "exit": idx[xj], "net": net, "ei": ei}))
    return pd.concat(rows, ignore_index=True), P


@njit(cache=True)
def orb_days(O, H, L, C, adr, rs, rl, slm, exit_m):
    """Day x minute matrices. Range [rs, rs+rl); first breakout (stop order) until exit_m; stop slm x ADR; flat at
    exit_m. Both sides in one minute = no trade. Returns per day: pnl points, entry minute, exit minute, entry price."""
    nd = O.shape[0]; out = np.full((nd, 4), np.nan)
    for d in range(nd):
        if np.isnan(adr[d]): continue
        rh = -1e18; rlw = 1e18; k = 0
        for m in range(rs, rs + rl):
            if np.isnan(H[d, m]): continue
            rh = max(rh, H[d, m]); rlw = min(rlw, L[d, m]); k += 1
        if k < max(1, rl // 20): continue          # need data in the range (1-min: >=5% of minutes; 15m bars ok)
        ent = 0; px = 0.0; em = -1
        for m in range(rs + rl, exit_m):
            if np.isnan(H[d, m]): continue
            up = H[d, m] >= rh; dn = L[d, m] <= rlw
            if up and dn: break
            if up: ent = 1; px = max(rh, O[d, m]); em = m; break
            if dn: ent = -1; px = min(rlw, O[d, m]); em = m; break
        if ent == 0: continue
        stop = px - ent * slm * adr[d]; xm = exit_m; xp = np.nan
        for m in range(em, exit_m + 1):
            if np.isnan(H[d, m]): continue
            if (ent == 1 and L[d, m] <= stop) or (ent == -1 and H[d, m] >= stop):
                xp = stop; xm = m; break
        if np.isnan(xp):
            m = exit_m
            while m > em and np.isnan(C[d, m]): m -= 1
            xp = C[d, m]; xm = m
        out[d, 0] = ent * (xp - px); out[d, 1] = em; out[d, 2] = xm; out[d, 3] = px
    return out


def vol_tag(close, win, long_win):
    r = pd.Series(np.log(close)).diff()
    rv = r.rolling(win).std()
    med = rv.rolling(long_win, min_periods=long_win // 3).median()
    return np.where(rv.isna() | med.isna(), "na", np.where(rv > med, "hi", "lo"))


# ---------------------------------------------------------------- fast Sharpe on a fixed calendar
class Cal:
    def __init__(self, start, end):
        self.d0 = np.datetime64(pd.Timestamp(start).normalize(), "D"); self.n = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1

    def sharpe(self, exit_, net, w=1.0):
        di = (np.asarray(exit_, "datetime64[D]") - self.d0).astype(np.int64)
        ok = (di >= 0) & (di < self.n)
        x = np.bincount(di[ok], weights=(net * w)[ok] if not np.isscalar(w) else net[ok] * w, minlength=self.n)
        return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan

    def s(self, tr, w=1.0):
        return self.sharpe(tr.exit.to_numpy(), tr.net.to_numpy(), w)


def battery(T, P, start, end, name, ndraw=1000, seed=0, quiet=False):
    """Run every adaptive method on one family. Returns (rows DataFrame, summary dict)."""
    K = len(P); cal = Cal(start, end); dates = decision_dates(start, end, 3)
    T = T.reset_index(drop=True)
    rows = []
    def add(lab, tr, kind, w=1.0):
        sc = score(tr, start, end, lab); sc["sharpe"] = cal.s(tr[(tr.entry >= start) & (tr.entry < end)], w)
        sc["kind"] = kind; rows.append(sc)
    w0 = T[T.exit < start].groupby("combo").net
    m0 = w0.mean()[w0.size() >= 20]
    b0 = m0.idxmax()
    add("static fair (best on warm-up)", T[T.combo == b0], "static")
    add("ensemble all sets", ensemble(T, K, start, end), "ensemble")
    for W in [12, 24, 36, None]:
        for m in ["mean", "t"]:
            add(f"WF {W or 'exp'} {m}", walk_forward(T, dates, W, m)[0], "adaptive")
    if "vol" in T:
        Tv = T[T.vol != "na"]
        for W in [24, None]:
            add(f"regime-switch vol {W or 'exp'}", regime_walk_forward(Tv, dates, W, "vol"), "adaptive")
    k = gate_perf(T, 20)
    add("ensemble + equity-curve gate 20", ensemble(T[k], K, start, end), "gate")
    for M in [6, 12]:
        g = family_gate(T, M, start, end)
        add(f"ensemble + family gate {M}m", ensemble(T[g], K, start, end), "gate")
        add(f"fair static + family gate {M}m", T[g & (T.combo == b0).to_numpy()], "gate")
    R = pd.DataFrame(rows).set_index("label")
    # luck band: random set each quarter
    rng = np.random.default_rng(seed)
    pieces = {}
    for cid, g in T.groupby("combo"):
        en = g.entry.to_numpy()
        for qi, (a, b) in enumerate(zip(dates[:-1], dates[1:])):
            s_ = (en >= np.datetime64(a)) & (en < np.datetime64(b))
            pieces[(cid, qi)] = (g.exit.to_numpy()[s_], g.net.to_numpy()[s_])
    nq = len(dates) - 1; band = []
    for _ in range(ndraw):
        ch = rng.integers(K, size=nq)
        ex = np.concatenate([pieces[(ch[q], q)][0] for q in range(nq)]); nt = np.concatenate([pieces[(ch[q], q)][1] for q in range(nq)])
        band.append(cal.sharpe(ex, nt))
    band = np.array(band)
    R["beats_random"] = [np.mean(band < s) if k in ("adaptive",) else np.nan for s, k in zip(R.sharpe, R.kind)]
    tt = T[(T.entry >= start) & (T.entry < end)]
    hs = tt.groupby("combo").net.mean()
    ad = R[R.kind == "adaptive"]
    summ = dict(family=name, sets=K, test=f"{pd.Timestamp(start).year}-{pd.Timestamp(end).year}",
                sets_profitable_test=f"{int((hs > 0).sum())}/{K}", static_fair=R.loc["static fair (best on warm-up)", "sharpe"],
                ensemble=R.loc["ensemble all sets", "sharpe"], adaptive_median=ad.sharpe.median(), adaptive_best=ad.sharpe.max(),
                adaptive_positive=f"{int((ad.sharpe > 0).sum())}/{len(ad)}", adaptive_beat95=f"{int((ad.beats_random >= .95).sum())}/{len(ad)}",
                adaptive_beat90=f"{int((ad.beats_random >= .90).sum())}/{len(ad)}",
                random_median=np.median(band), random_95=np.percentile(band, 95),
                best_gate=R[R.kind == "gate"].sharpe.max())
    if not quiet:
        print(f"\n######## {name}  ({K} sets, {len(T):,} trades)")
        print(R[["n", "per_trade", "pct_per_yr", "maxdd", "sharpe", "yrs_pos", "beats_random"]].round(3).to_string())
        print(f"random set each quarter: sharpe median {np.median(band):.2f}, 5-95% {np.percentile(band,5):.2f} .. {np.percentile(band,95):.2f}")
        print(f"hindsight best set in test {P[hs.idxmax()]}: {hs.max():.3f}/trade; sets profitable in test {summ['sets_profitable_test']}")
    return R, summ
