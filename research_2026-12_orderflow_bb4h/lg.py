"""Liquidity-grab (sweep + reclaim) backtests with a random-entry control.

A grab = a bar trades through a reference level (prior bar / prior day / N-bar extreme)
and closes back inside it. Long after a low is swept, short after a high is swept.
Entry: signal bar close. Stop: the sweep extreme (+ buffer). Target: k x risk, else time exit.
If stop and target are both hit in one bar, the stop is assumed (conservative).
Control: same number of trades, same sides and same stop distance (%), on random bars
of the same period; 500 draws -> where the real strategy ranks.
"""
import sys, numpy as np, pandas as pd
from numba import njit
rng = np.random.default_rng(7)

@njit(cache=True)
def sim(o,h,l,c, i, side, stop_pct, k, hold, cost_pct):
    e=c[i]; risk=e*stop_pct
    st = e-side*risk; tg = e+side*k*risk if k>0 else np.nan
    n=len(c); j=i
    for j in range(i+1, min(i+1+hold, n)):
        if side>0.0:
            if l[j]<=st: return -stop_pct - cost_pct
            if k>0 and h[j]>=tg: return k*stop_pct - cost_pct
        else:
            if h[j]>=st: return -stop_pct - cost_pct
            if k>0 and l[j]<=tg: return k*stop_pct - cost_pct
    return side*(c[j]-e)/e - cost_pct

@njit(cache=True)
def simmany(o,h,l,c,ii,ss,pp,k,hold,cost):
    out=np.empty(len(ii))
    for t in range(len(ii)): out[t]=sim(o,h,l,c,ii[t],ss[t],pp[t],k,hold,cost)
    return out

def signals(df, ref):
    """ref: 'prev' prior bar; int N: N-bar extreme; 'pday' prior day (intraday data)."""
    h,l,c = df.high.values, df.low.values, df.close.values
    if ref=='prev':
        rh, rl = df.high.shift(1).values, df.low.shift(1).values
    elif ref=='pday':
        day = (df.index.tz_convert('America/New_York') + pd.Timedelta(hours=6)).date  # CME day 18:00-17:00
        g = df.groupby(day)
        dh = g.high.max().shift(1); dl = g.low.min().shift(1)
        rh = pd.Series(day).map(dh).values; rl = pd.Series(day).map(dl).values
    else:
        rh = df.high.rolling(ref).max().shift(1).values; rl = df.low.rolling(ref).min().shift(1).values
    longs  = (l<rl)&(c>rl)&~((h>rh)&(c<rh))
    shorts = (h>rh)&(c<rh)&~((l<rl)&(c>rl))
    return longs, shorts

def run(df, ref, k, hold, cost_pct, split, buf=0.0, label="", ndraw=500, mask=None):
    o,h,l,c = (df[x].values for x in ["open","high","low","close"])
    L,Sx = signals(df, ref)
    if mask is not None: L&=mask; Sx&=mask
    idx = np.r_[np.where(L)[0], np.where(Sx)[0]]; side = np.r_[np.ones(L.sum()), -np.ones(Sx.sum())]
    ok = idx < len(c)-1; idx, side = idx[ok], side[ok]
    stop = np.where(side>0, (c[idx]-l[idx])/c[idx], (h[idx]-c[idx])/c[idx]) + buf
    stop = np.maximum(stop, 1e-4)
    res=[]
    for per, sel in [("in", df.index[idx] < split), ("out", df.index[idx] >= split)]:
        ii, ss, sp = idx[sel], side[sel], stop[sel]
        if len(ii)<20: res.append((per,len(ii),np.nan,np.nan,np.nan,np.nan)); continue
        r = simmany(o,h,l,c,ii,ss,sp,float(k),hold,cost_pct)
        pool = np.where((df.index < split) if per=="in" else (df.index >= split))[0]
        pool = pool[pool < len(c)-1]
        if mask is not None: pool = pool[mask[pool]]
        draws=[]
        for _ in range(ndraw):
            rb = rng.choice(pool, len(ii))
            draws.append(simmany(o,h,l,c,rb,ss,sp,float(k),hold,cost_pct).mean())
        draws=np.array(draws)
        t = r.mean()/r.std(ddof=1)*np.sqrt(len(r))
        res.append((per, len(r), r.mean()*100, t, (draws<r.mean()).mean()*100, (r.mean()+cost_pct)*100))
    s = f"{label:<44}"
    for per,n,m,t,pct,g in res:
        s += f" | {per} n={n:>5} net={m:+.3f}% gross={g:+.3f}% t={t:+.1f} beats-rand={pct:>3.0f}%"
    print(s, flush=True)

if __name__ == "__main__":
    D = sys.argv[1]
    which = sys.argv[2:] or ["nqd","nqh","btc"]
    if "nqd" in which:
        print("\n=== NQ daily (Yahoo NQ=F), in-sample 2000-2012, out-of-sample 2013-2026; cost 0.02%/trade ===")
        d = pd.read_parquet(f"{D}/nq_1d.parquet")
        for ref in ['prev', 5, 20]:
            for k,hold in [(0,1),(0,3),(1,5),(2,10)]:
                run(d, ref, k, hold, 0.0002, pd.Timestamp("2013-01-01",tz="UTC"),
                    label=f"ref={ref} target={k or 'none'}R hold={hold}d")
    if "nqh" in which:
        print("\n=== NQ 1h (Yahoo NQ=F, Jul 2024-Dec 2026), split 2025-10-01; cost 1.6pt ~0.008% ===")
        d = pd.read_parquet(f"{D}/nq_1h.parquet")
        d = d[(d.index.minute==0)&(d.index.second==0)]
        et = d.index.tz_convert('America/New_York')
        rth = np.asarray((et.hour>=9)&(et.hour<=15))
        for ref,lab in [('pday','prior-day H/L'),('prev','prior 1h bar'),(24,'24-bar extreme')]:
            for k,hold in [(1,7),(2,7),(3,24),(0,4)]:
                run(d, ref, k, hold, 0.00008, pd.Timestamp("2025-10-01",tz="UTC"), mask=rth,
                    label=f"RTH {lab} {k or 'none'}R hold={hold}h", ndraw=300)
        d4 = d.resample('4h', offset='2h').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
        for k,hold in [(1,6),(2,6),(0,1),(0,2)]:
            run(d4, 'prev', k, hold, 0.00008, pd.Timestamp("2025-10-01",tz="UTC"),
                label=f"4h sweep of prior 4h {k or 'none'}R hold={hold}x4h", ndraw=300)
    if "btc" in which:
        print("\n=== BTCUSDT (Binance), in-sample 2018-2021, out-of-sample 2022-Oct 2026; cost 0.12%/trade (taker) ===")
        d = pd.read_parquet(f"{D}/btc_1h.parquet")
        d4 = d.resample('4h').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
        for name,x in [("1h",d),("4h",d4)]:
            for ref in ['prev', 20, 50]:
                for k,hold in [(1,12),(2,24),(3,48),(0,6)]:
                    run(x, ref, k, hold, 0.0012, pd.Timestamp("2022-01-01",tz="UTC"),
                        label=f"BTC {name} ref={ref} {k or 'none'}R hold={hold}", ndraw=200)
