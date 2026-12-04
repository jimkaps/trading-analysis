"""Liquidity grabs + confluence filters. Search on in-sample, judge picks out-of-sample.
Filters are side-aware (long needs bullish condition) and use only data up to the signal bar.
Random control for picks: random bars that pass the SAME filters, same side and stop distance."""
import sys, itertools, numpy as np, pandas as pd
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lg import sim, simmany, signals
rng = np.random.default_rng(11); D = sys.argv[1]

def ema(x,n): return x.ewm(span=n, adjust=False).mean()
def rsi(c,n=14):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); v=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+u/v)

def filters(df, intraday):
    c,h,l,o,v = df.close, df.high, df.low, df.open, df.volume
    e50,e200 = ema(c,50), ema(c,200); r = rsi(c); rng_ = (h-l).replace(0,np.nan)
    atr = (pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)).rolling(14).mean()/c
    F = {}  # name -> (long_ok, short_ok)
    F['trend200'] = (c>e200, c<e200)
    F['ema50>200'] = (e50>e200, e50<e200)
    F['volume2x'] = ((v>2*v.rolling(50).mean()),)*2
    F['wick60'] = (((np.minimum(o,c)-l)/rng_>0.6), ((h-np.maximum(o,c))/rng_>0.6))
    F['rsi_ext'] = (r<35, r>65)
    F['highvol'] = ((atr>atr.rolling(100).median()),)*2
    if intraday:
        hr = df.index.hour
        F['session'] = (pd.Series((hr>=7)&(hr<20),index=df.index),)*2
        day = df.index.floor('D'); g = df.groupby(day)
        pdh = pd.Series(day).map(g.high.max().shift(1)).values; pdl = pd.Series(day).map(g.low.min().shift(1)).values
        F['htf_pday'] = (pd.Series(l.values<pdl,index=df.index), pd.Series(h.values>pdh,index=df.index))
    else:
        F['below_ma10'] = (c<c.rolling(10).mean(), c>c.rolling(10).mean())  # pullback context
        F['weekly_lvl'] = (l<l.rolling(5).min().shift(1), h>h.rolling(5).max().shift(1))
    return {k:(np.asarray(a.fillna(False) if hasattr(a,'fillna') else a,bool), np.asarray(b.fillna(False) if hasattr(b,'fillna') else b,bool)) for k,(a,b) in F.items()}

def evaluate(df, refs, exits, cost, split, intraday, label, min_is):
    o,h,l,c = (df[x].values.astype(float) for x in ["open","high","low","close"])
    F = filters(df, intraday); names = list(F)
    combos = [()] + [(a,) for a in names] + list(itertools.combinations(names,2))
    isin = np.asarray(df.index < split); n=len(c)
    rows=[]
    for ref in refs:
        L,S = signals(df, ref); L=L.copy(); S=S.copy(); L[-1]=S[-1]=False
        for combo in combos:
            lm = L.copy(); sm = S.copy()
            for f in combo: lm &= F[f][0]; sm &= F[f][1]
            idx = np.r_[np.where(lm)[0], np.where(sm)[0]]; side = np.r_[np.ones(lm.sum()), -np.ones(sm.sum())]
            if len(idx)==0: continue
            stop = np.maximum(np.where(side>0,(c[idx]-l[idx])/c[idx],(h[idx]-c[idx])/c[idx]),1e-4)
            for k,hold in exits:
                r = simmany(o,h,l,c,idx,side,stop,float(k),hold,cost)
                a, b = isin[idx], ~isin[idx]
                if a.sum()<min_is or b.sum()<20: continue
                t = lambda x: x.mean()/x.std(ddof=1)*np.sqrt(len(x))
                rows.append(dict(ref=ref,combo='+'.join(combo) or '-',exit=f"{k or 'none'}R/{hold}",
                    n_is=a.sum(), is_net=r[a].mean()*100, is_t=t(r[a]), n_oos=b.sum(), oos_net=r[b].mean()*100, oos_t=t(r[b]),
                    oos_gross=(r[b].mean()+cost)*100, _combo=combo, _k=k, _hold=hold))
    R = pd.DataFrame(rows)
    print(f"\n===== {label}: {len(R)} combinations (base grab x filters x exits) =====")
    print(f"In-sample: {(R.is_net>0).mean()*100:.0f}% net-positive.  Out-of-sample: {(R.oos_net>0).mean()*100:.0f}% net-positive, "
          f"{(R.oos_gross>0).mean()*100:.0f}% gross-positive.  Rank corr IS t vs OOS t: {R.is_t.rank().corr(R.oos_t.rank()):+.2f}")
    top = R.sort_values('is_t', ascending=False).head(10)
    # random control for top picks, OOS: random bars passing same filters, same side & stops
    ctl=[]
    for _,row in top.iterrows():
        Lp = np.ones(n,bool); Sp = np.ones(n,bool)
        for f in row._combo: Lp &= F[f][0]; Sp &= F[f][1]
        Lp &= ~isin; Sp &= ~isin; Lp[-1]=Sp[-1]=False
        L,S = signals(df,row.ref); lm=L&Lp; sm=S&Sp
        idx = np.r_[np.where(lm)[0], np.where(sm)[0]]; side=np.r_[np.ones(lm.sum()),-np.ones(sm.sum())]
        stop = np.maximum(np.where(side>0,(c[idx]-l[idx])/c[idx],(h[idx]-c[idx])/c[idx]),1e-4)
        real = simmany(o,h,l,c,idx,side,stop,float(row._k),row._hold,cost).mean()
        pl, ps = np.where(Lp)[0], np.where(Sp)[0]; nl=int(lm.sum())
        draws=[]
        for _ in range(300):
            rb = np.r_[rng.choice(pl,nl), rng.choice(ps,len(idx)-nl)] if len(pl) and len(ps) else idx
            draws.append(simmany(o,h,l,c,rb,side,stop,float(row._k),row._hold,cost).mean())
        ctl.append((np.array(draws)<real).mean()*100)
    top = top.assign(oos_beats_random=ctl)
    pd.set_option('display.width',250)
    print("Top 10 picked on in-sample t-stat -> how they did out-of-sample (net %/trade after costs):")
    print(top[['ref','combo','exit','n_is','is_net','is_t','n_oos','oos_net','oos_gross','oos_t','oos_beats_random']].round(3).to_string(index=False))
    return R

which = sys.argv[2:]
if 'btc' in which:
    d = pd.read_parquet(f"{D}/btc_1h.parquet"); d4 = d.resample('4h').agg(dict(open='first',high='max',low='min',close='last',volume='sum')).dropna()
    sp = pd.Timestamp("2022-01-01",tz="UTC")
    evaluate(d4, ['prev',20,50], [(1,12),(2,24),(3,48),(0,6)], 0.0012, sp, True, "BTC 4h, 2018-21 search / 2022-Oct 2026 test, 0.12% cost", 60)
    evaluate(d, ['prev',20,50], [(1,12),(2,24),(3,48),(0,6)], 0.0012, sp, True, "BTC 1h, 2018-21 search / 2022-Oct 2026 test, 0.12% cost", 100)
if 'nqd' in which:
    d = pd.read_parquet(f"{D}/nq_1d.parquet")
    evaluate(d, ['prev',5,20], [(0,1),(0,3),(1,5),(2,10)], 0.0002, pd.Timestamp("2013-01-01",tz="UTC"), False,
             "NQ daily, 2000-12 search / 2013-26 test, 0.02% cost", 40)
