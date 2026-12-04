"""Step 1 of the smooth-curve search: simulate every BB-B and VOL setting on Binance perp 1m (Sep 2020 - Oct 2026)
and save each setting's trade list (entry, exit, direction, R). Selection and scoring are in smooth_pick.py.
BB: TF 2h/4h x BB length x width x initial stop (ATR) x trend filter; exit = stop trailed to the middle band, 100-bar cap,
    entry = post-only limit 0.1% better for 15 min then market.
VOL: TF 2h/4h x volume multiple x body/ATR x chandelier trail (ATR) x trend filter; 60-bar cap; market entry."""
import sys, os, pickle, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from of_entry import m, O, H, L, C, st, entry_rule, sim
N=len(C); START=pd.Timestamp("2020-09-01",tz="UTC"); T0=np.searchsorted(m.index.values,START.to_datetime64())
BARS={tf:(lambda b:(b,st.end_positions(m,b,tf),st.atr(b).to_numpy()))(st.bars(m,tf)) for tf in (120,240)}

def trades(se,dirs,dist,mode,mx,mid,rule,W):
    keep=(se>=T0)&(dist>0); se,dirs,dist=se[keep],dirs[keep],dist[keep]
    ent,px,fee=entry_rule(se,dirs,dist,rule,W,True)
    ok=ent>=0; ent,px,fee,dirs,dist=ent[ok],px[ok],fee[ok],dirs[ok],dist[ok]
    x,used,xj=sim(ent,px,dirs.astype(np.int64),dist.astype(float),H,L,C,O,mid,mode,mx)
    net=dirs*(x/px-1)-fee-0.0006; frac=dist/px; R=np.where(frac>=1/300,net/frac,net*300)
    return pd.DataFrame(dict(ent=m.index[ent],exit=m.index[np.minimum(xj,N-1)],dir=dirs,R=R,px=px,frac=np.maximum(frac,1/300)))[used].reset_index(drop=True)

def bb_grid():
    out={}
    for tf,ln in itertools.product((120,240),(20,25,30,40,50)):
        b,e,a=BARS[tf]; mid=b.close.rolling(ln).mean(); sd=b.close.rolling(ln).std(ddof=0)
        mid1m=np.full(N,np.nan); mid1m[e]=mid.to_numpy(); mid1m=pd.Series(mid1m).ffill().to_numpy()
        for k,tr in itertools.product((2.0,2.25,2.5,2.75,3.0),(0,100,200)):
            up,dn=mid+k*sd,mid-k*sd; ema=b.close.ewm(span=tr or 1,adjust=False).mean()
            lg=(b.close>up)&~(b.close.shift()>up.shift()); sh=(b.close<dn)&~(b.close.shift()<dn.shift())
            if tr: lg&=b.close>ema; sh&=b.close<ema
            sel=np.where((lg|sh).to_numpy())[0]; sel=sel[sel>=200]
            for sl in (1.0,1.5,2.0):
                out[(tf,ln,k,tr,sl)]=trades(e[sel],np.where(lg.to_numpy()[sel],1,-1),sl*a[sel],1,100*tf,mid1m,"limit 0.1%",15)
        print("BB",tf,ln,flush=True)
    return out

def vol_grid():
    out={}; z=np.zeros(N)
    for tf in (120,240):
        b,e,a=BARS[tf]; A=pd.Series(a,index=b.index); body=(b.close-b.open).abs()
        trends={"50/200":b.close.ewm(span=50,adjust=False).mean()>b.close.ewm(span=200,adjust=False).mean(),
                "200":b.close>b.close.ewm(span=200,adjust=False).mean(),"none":None}
        for vm,bm,(tn,up) in itertools.product((1.5,2.0,2.5,3.0),(0.5,0.8,1.1),trends.items()):
            big=(b.volume>vm*b.volume.rolling(50).mean().shift())&(body>bm*A)
            lg=big&(b.close>b.open); sh=big&(b.close<b.open)
            if up is not None: lg&=up; sh&=~up
            sel=np.where((lg|sh).to_numpy())[0]; sel=sel[sel>=200]
            for tk in (2.0,2.5,3.0,3.5):
                out[(tf,vm,bm,tn,tk)]=trades(e[sel],np.where(lg.to_numpy()[sel],1,-1),tk*a[sel],0,60*240,z,"market",0)
        print("VOL",tf,flush=True)
    return out

if __name__=="__main__":
    res={"BB":bb_grid(),"VOL":vol_grid()}
    p=os.path.join(os.environ.get("OUT","."),"smooth_grid.pkl"); pickle.dump(res,open(p,"wb")); print(p,len(res["BB"]),len(res["VOL"]))
