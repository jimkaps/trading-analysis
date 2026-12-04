"""Order-flow research on BTC: shared framework.
Bars built from Binance 1m klines (exact taker-buy volume -> delta = buys - sells).
All results in R (net of costs / stop distance) = what a fixed-%-risk account earns per trade."""
import sys, os, numpy as np, pandas as pd
from numba import njit
D = os.environ.get("DATA")
SPLIT = pd.Timestamp("2022-01-01", tz="UTC")
COST = 0.0012
rng = np.random.default_rng(5)

def load_1m(mkt="spot"):
    m = pd.read_parquet(f"{D}/{mkt}_1m.parquet")
    m["delta"] = 2*m.buy - m.volume
    return m

def bars(m, rule):
    b = m.resample(rule).agg(dict(open="first",high="max",low="min",close="last",volume="sum",buy="sum",delta="sum",trades="sum")).dropna()
    b = b[b.volume>0]
    tr = pd.concat([b.high-b.low,(b.high-b.close.shift()).abs(),(b.low-b.close.shift()).abs()],axis=1).max(axis=1)
    b["atr"] = tr.rolling(14).mean()
    b["ema200"] = b.close.ewm(span=200,adjust=False).mean()
    b["ema50"] = b.close.ewm(span=50,adjust=False).mean()
    b["cvd"] = b.delta.cumsum()
    b["dratio"] = b.delta/b.volume
    b["vrel"] = b.volume/b.volume.rolling(50).mean()
    return b

@njit(cache=True)
def sim_r(h,l,c,i,side,stop_px,k,hold,cost):
    """Entry at close[i]; stop at stop_px; target k*R (k<=0: none); time exit after hold bars. Returns R net of cost."""
    e=c[i]; risk=abs(e-stop_px)
    if risk<=0: return np.nan
    tg = e+side*k*risk
    n=len(c); j=i
    cR = cost*e/risk
    for j in range(i+1,min(i+1+hold,n)):
        if side>0:
            if l[j]<=stop_px: return -1.0-cR
            if k>0 and h[j]>=tg: return k-cR
        else:
            if h[j]>=stop_px: return -1.0-cR
            if k>0 and l[j]<=tg: return k-cR
    return side*(c[j]-e)/risk - cR

@njit(cache=True)
def sim_many(h,l,c,ii,ss,sp,k,hold,cost):
    out=np.empty(len(ii))
    for t in range(len(ii)): out[t]=sim_r(h,l,c,ii[t],ss[t],sp[t],k,hold,cost)
    return out

def tstat(x):
    x=x[~np.isnan(x)]
    return x.mean()/x.std(ddof=1)*np.sqrt(len(x)) if len(x)>2 else np.nan

def equity_1pct(r, idx, hold, years):
    """1% risk per trade, one position at a time; returns CAGR %, maxDD %."""
    eq=1.0; peak=1.0; mdd=0; busy=-1
    for x,i in zip(r,idx):
        if i<=busy or np.isnan(x): continue
        eq*=1+0.01*x; peak=max(peak,eq); mdd=max(mdd,1-eq/peak); busy=i+hold
    return ((eq**(1/years))-1)*100, mdd*100

def evaluate(b, idx, side, stop_px, exits, label, out_rows, min_n=30):
    h,l,c = b.high.values,b.low.values,b.close.values
    idx=np.asarray(idx); side=np.asarray(side,float); stop_px=np.asarray(stop_px,float)
    ok=(idx<len(c)-1)&np.isfinite(stop_px); idx,side,stop_px=idx[ok],side[ok],stop_px[ok]
    o=np.argsort(idx); idx,side,stop_px=idx[o],side[o],stop_px[o]
    isin = np.asarray(b.index[idx] < SPLIT)
    yrs_is=(SPLIT-b.index[0]).days/365.25; yrs_oos=(b.index[-1]-SPLIT).days/365.25
    for k,hold in exits:
        r = sim_many(h,l,c,idx,side,stop_px,float(k),hold,COST)
        a,z = isin, ~isin
        if a.sum()<min_n or z.sum()<min_n: continue
        cg,dd = equity_1pct(r[z], idx[z], hold, yrs_oos)
        out_rows.append(dict(setup=label, exit=f"{k or 'none'}R/{hold}", n_is=int(a.sum()), R_is=np.nanmean(r[a]), t_is=tstat(r[a]),
                             n_oos=int(z.sum()), R_oos=np.nanmean(r[z]), t_oos=tstat(r[z]), cagr_oos=cg, dd_oos=dd,
                             _idx=idx, _side=side, _stop=stop_px, _k=k, _hold=hold))

def random_control(b, row, pool_long, pool_short, ndraw=300):
    """OOS only: same count/sides, random bars from the pools (same filter conditions), same stop distance in ATR units."""
    h,l,c,atr = b.high.values,b.low.values,b.close.values,b.atr.values
    idx,side,stop = row["_idx"],row["_side"],row["_stop"]
    z = np.asarray(b.index[idx]>=SPLIT); idx,side,stop = idx[z],side[z],stop[z]
    real = np.nanmean(sim_many(h,l,c,idx,side,stop,float(row["_k"]),row["_hold"],COST))
    dist = np.abs(c[idx]-stop)/atr[idx]
    oos = np.asarray(b.index>=SPLIT); oos[-1]=False
    pl = np.where(pool_long & oos & np.isfinite(atr))[0]; ps = np.where(pool_short & oos & np.isfinite(atr))[0]
    nl = int((side>0).sum()); ns=len(idx)-nl
    if (nl and not len(pl)) or (ns and not len(ps)): return np.nan
    draws=[]
    for _ in range(ndraw):
        rb = np.r_[rng.choice(pl,nl) if nl else np.array([],int), rng.choice(ps,ns) if ns else np.array([],int)].astype(np.int64)
        sd = np.r_[np.ones(nl),-np.ones(ns)]
        dd = np.r_[dist[side>0],dist[side<0]]
        spx = c[rb]-sd*dd*atr[rb]
        draws.append(np.nanmean(sim_many(h,l,c,rb,sd,spx,float(row["_k"]),row["_hold"],COST)))
    return (np.array(draws)<real).mean()*100

def report(rows, title, pools=None, top=8, b=None):
    R = pd.DataFrame(rows)
    if R.empty: print(title, "no results"); return R
    print(f"\n===== {title}: {len(R)} variants =====")
    print(f"Net-positive in R: in-sample {(R.R_is>0).mean()*100:.0f}%, out-of-sample {(R.R_oos>0).mean()*100:.0f}%.  "
          f"Rank corr in vs out: {R.R_is.rank().corr(R.R_oos.rank()):+.2f}")
    T = R.sort_values("t_is",ascending=False).head(top).copy()
    if pools is not None:
        T["beats_rand_oos"] = [random_control(b, r, *pools(r["setup"])) for _,r in T.iterrows()]
    cols=[c for c in ["setup","exit","n_is","R_is","t_is","n_oos","R_oos","t_oos","cagr_oos","dd_oos","beats_rand_oos"] if c in T]
    print("Top picks by in-sample t -> out-of-sample (R per trade net of 0.12% cost; CAGR/DD at 1% risk, one trade at a time):")
    print(T[cols].round(3).to_string(index=False), flush=True)
    return R
