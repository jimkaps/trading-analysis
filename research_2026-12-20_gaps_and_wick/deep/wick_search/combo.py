"""Mixes of the original wick rule (2%, ETH+SOL, $1,000/fill) and the deep rule (4%, 17 coins, max K open).
Phemex prices, 2023-01 to 2026-11, after costs. Open drawdown at minute lows. Post-hoc comparison, not a new test."""
import json,sys; from engine import *
R=os.path.normpath(f'{H_}/../..'); sys.path.insert(0,f'{R}/paper_tests'); import wick_deep_logger as w
w.COINS.append('MATIC'); rows=[]; lows={}
for c in NEW:
    b=load(c,'phemex'); bars=list(zip(b['t'].tolist(),*(b[k].tolist() for k in 'ohlc'),[1.0]*len(b['t'])))
    for x in w.replay(bars,T23,bars[-1][0]+60)[0]:
        k=(c,w.iso(x['ts'])); lows[k]=x['lows']; rows.append(dict(coin=c,fill_minute=k[1],exit_minute=w.iso(x['exit_ts']),net_bp=x['net']))
def deep(K):
    w.CAP=K; tk=w.portfolio(rows,lows)[0]; ev={}
    for r in tk:
        e,x=w.unix(r['fill_minute']),w.unix(r['exit_minute']); ev.setdefault(x,[0,0])[0]+=r['net_bp']/10
        for m,v in lows[r['coin'],r['fill_minute']]:
            if e+m*60<x: ev.setdefault(e+m*60,[0,0])[1]+=v*10
    return ev,len(tk)
T=pd.read_csv(f'{R}/deep/wick_phase0/curve/trades.csv',parse_dates=['entry','exit']); O={}
px={c:pd.read_pickle(f'{R}/deep/wick_phase0/phemex_{c}USDT_m1.pkl') for c in ('ETH','SOL')}
for r in T.itertuples():
    O.setdefault(int(r.exit.timestamp()),[0,0])[0]+=r.usd
    l=px[r.coin].l[r.entry:r.exit].iloc[:-1]
    for t,v in zip(l.index.as_unit('s').asi8,l.values): O.setdefault(int(t),[0,0])[1]+=(v/r.limit-1)*1000
YRS=(w.unix('2026-12-01 00:00:00')-T23)/365.25/86400
def stats(parts):
    ev={}
    for e,s in parts:
        for t,(a,b) in e.items(): z=ev.setdefault(t,[0,0]); z[0]+=a*s; z[1]+=b*s
    tot=pk=dd=odd=0; day={}; y26=0; cl={}; od={}
    for t in sorted(ev):
        tot+=ev[t][0]; pk=max(pk,tot); dd=min(dd,tot-pk); odd=min(odd,tot+ev[t][1]-pk); d=t//86400; day[d]=day.get(d,0)+ev[t][0]
        if t>=w.unix('2026-01-01 00:00:00'): y26+=ev[t][0]
        cl[d]=tot; od[d]=min(od.get(d,0),tot+ev[t][1]-pk)
    v=pd.Series(day).reindex(range(T23//86400,w.unix('2026-12-01 00:00:00')//86400),fill_value=0)
    i=v.index; c=pd.Series(cl).reindex(i).ffill().fillna(0); o=pd.Series(od).reindex(i).fillna(0)
    CURVES.append(dict(c=[round(x) for x in c],o=[round(x) for x in o]))
    return tot,dd,odd,y26,v.mean()/v.std()*365**.5
CURVES=[]
D={K:deep(K) for K in (1,2,3,4,5)}; res=[]
def add(name,cap,parts):
    tot,dd,odd,y26,sh=stats(parts); res.append(dict(mix=name,capital=cap,profit=round(tot),per_year_pct=round(tot/YRS/cap*100,1),closed_dd=round(dd),open_dd=round(odd),open_dd_pct=round(odd/cap*100,1),profit_per_dd=round(tot/YRS/-odd,2),y2026=round(y26),sharpe=round(sh,2)))
add('Original only',2000,[(O,1)])
for K in (1,2,3,4,5):
    add(f'Deep only, max {K}',1000*K,[(D[K][0],1)]); add(f'Original + deep max {K}',2000+1000*K,[(O,1),(D[K][0],1)])
for s in (0.5,):
    for K in (3,5): add(f'Original + deep max {K} at ${int(1000*s)}',2000+int(1000*s)*K,[(O,1),(D[K][0],s)])
r=pd.DataFrame(res); pd.set_option('display.width',250); print(r.to_string(index=False)); print({K:D[K][1] for K in D}); r.to_csv(f'{H_}/combo.csv',index=False)
json.dump(dict(day0=T23,rows=res,curves=CURVES),open(f'{H_}/combo_curves.json','w'),separators=(',',':'))
