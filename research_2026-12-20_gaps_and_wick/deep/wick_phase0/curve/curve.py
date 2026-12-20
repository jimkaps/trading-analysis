"""P&L of the frozen wick catcher rule on Phemex 1m prices, 2023-01 to 2026-11, $1,000 per fill, no compounding, after 7 bp."""
import sys, os, json
import numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); P0=os.path.dirname(HERE); ROOT=os.path.dirname(os.path.dirname(P0))
sys.path.insert(0,f'{ROOT}/paper_tests'); import wick_logger as wk, common as cm
rows=[]; px={}
for coin in ('ETHUSDT','SOLUSDT'):
    x=pd.read_pickle(f'{P0}/phemex_{coin}_m1.pkl'); x=x[x.index<'2026-12-01']; x=x[x.v>0]; px[coin]=x
    ts=x.index.as_unit('s').asi8
    f,_,_=wk.replay(list(zip(ts.tolist(),x.o.tolist(),x.l.tolist(),x.c.tolist(),x.v.tolist())),0,int(ts[-1])+60)
    for i in f:
        a,b=pd.Timestamp(i['ts'],unit='s',tz='UTC'),pd.Timestamp(i['exit_ts'],unit='s',tz='UTC')
        low=x.l[a:b].min(); rows.append(dict(coin=coin[:3],entry=a,exit=b,limit=i['limit'],exit_px=i['exit'],net=i['gross']-7,mae=(low/i['limit']-1)*100))
t=pd.DataFrame(rows).sort_values('exit').reset_index(drop=True); t['usd']=t.net/10
t.to_csv(f'{HERE}/trades.csv',index=False)
def st(n,s):
    c=s.usd.cumsum(); dd=(c-np.maximum(c.cummax(),0)).min(); gp=s.usd[s.usd>0].sum(); gl=-s.usd[s.usd<0].sum()
    print(f'{n:9} n {len(s):3} total ${s.usd.sum():+7.0f} avg {s.net.mean():+6.1f}bp t {cm.tstat(s.net.tolist()):.2f} win {(s.usd>0).mean():.0%} PF {gp/gl:.2f} maxDD ${dd:.0f} worst ${s.usd.min():.0f} best ${s.usd.max():.0f} worst MAE {s.mae.min():.1f}% medianMAE {s.mae.median():.1f}%')
st('both',t); [st(k,g) for k,g in t.groupby('coin')]; [st(str(k),g) for k,g in t.groupby(t.exit.dt.year)]
st('last 12m',t[t.exit>='2025-12-01'])
q=t.groupby(t.exit.dt.tz_localize(None).dt.to_period('M')).usd.sum().reindex(pd.period_range('2023-01','2026-11',freq='M'),fill_value=0)
print('months: positive',(q>0).sum(),'negative',(q<0).sum(),'no trades',(q==0).sum(),'worst',q.idxmin(),round(q.min()))
d=t.groupby(t.exit.dt.date).usd.agg(['sum','size']); print('worst days\n',d.sort_values('sum').head(3)); print('best days\n',d.sort_values('sum').tail(3))
# mark-to-market equity every minute while positions are open
pos=pd.DataFrame(0.0,index=pd.date_range('2023-01-01','2026-12-01',freq='1min',tz='UTC'),columns=['ETH','SOL'])
real=pd.Series(0.0,index=pos.index)
for r in t.itertuples():
    l=px[r.coin+'USDT'].l[r.entry:r.exit]; pos.loc[l.index[:-1],r.coin]=((l.iloc[:-1]/r.limit-1)*1000).values; real[r.exit]+=r.usd
eq=real.cumsum()+pos.sum(axis=1); pk=np.maximum(real.cumsum().cummax(),0); dd=eq-pk
print('worst drawdown including open trades at minute lows $',round(dd.min()),dd.idxmin())
c=t.usd.cumsum(); dd2=c-np.maximum(c.cummax(),0); i=dd2.idxmin(); j=c[:i+1].idxmax(); rec=c[i:][c[i:]>=c[j]]
print('closed maxDD from',t.exit[j],'to',t.exit[i],'recovered',t.exit[rec.index[0]] if len(rec) else 'no')
und=[];peak=0;last=pd.Timestamp('2023-01-01',tz='UTC')
for a,b in zip(t.exit,c):
    if b>=peak: und.append((a-last,last,a)); peak=b; last=a
und.append((pd.Timestamp('2026-12-01',tz='UTC')-last,last,'end')); print('longest without new high',max(und,key=lambda z:z[0]))
print('both coins open at once, share of fills', round(np.mean([((t.coin!=r.coin)&(t.entry<=r.entry)&(t.exit>r.entry)).any() for r in t.itertuples()]),2))
print('\ntrades that fell >10% below entry while open'); print(t[t.mae<-10].sort_values('mae')[['coin','entry','limit','exit_px','net','mae']].round(2).to_string()); print('counts MAE < -5/-10/-20:',[(t.mae<-k).sum() for k in (5,10,20)])
day=dd.groupby(dd.index.date).min(); w=day[day<0]
out=dict(eq=[[int(a.timestamp()),round(b,1),c_,round(n/100,2)] for a,b,c_,n in zip(t.exit,c,t.coin,t.net)], dd=[[int(pd.Timestamp(a,tz='UTC').timestamp()),round(b,1)] for a,b in day.items()])
w_=[out['dd'][0]]
for k in range(1,len(out['dd'])-1):
    if not(out['dd'][k][1]==w_[-1][1]==out['dd'][k+1][1]): w_.append(out['dd'][k])
w_.append(out['dd'][-1]); out['dd']=w_
json.dump(out,open(f'{HERE}/curve.json','w'),separators=(',',':')); print('json',os.path.getsize(f'{HERE}/curve.json'),len(w_),'final',round(c.iloc[-1]))
