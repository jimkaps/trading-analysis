"""Pick A and the frozen rule on Phemex prices, 17 new coins, position caps (post hoc); tail numbers."""
import json; from engine import *
src=open(f'{H_}/cap.py').read(); src=src[src.index('def prep'):src.index('for nm,p in')]; B={c:load(c,'phemex') for c in NEW}; exec(src)
pk=json.load(open(f'{H_}/picks.json')); T26=int(pd.Timestamp('2026-12-01').timestamp()); y=(T26-T23)/31557600
for nm,p in (('FROZEN',FROZEN),('PICK A',GRID[pk['A']])):
    d,L=prep(NEW,p,T23,T26); print(nm,'trades',len(d),'worst open loss',round(d.mae.min(),1),'%; median',round(d.mae.median(),1),'%; share falling >10% while open',round((d.mae<-10).mean(),2),'mean hold min',round(((d.x-d.t)/60).mean()))
    z=d.groupby('day').net.agg(['sum','size']).sort_values('sum'); print('  worst days',[(str(pd.Timestamp(k*86400,unit='s').date()),int(v['size']),round(v['sum']/10)) for k,v in z.head(3).iterrows()],'total $',round(d.net.sum()/10),'without best 10 days',round((z['sum'].sum()-z['sum'].nlargest(10).sum())/10),'event days/yr',round(len(z)/y))
    for K in (3,5,17):
        s=np.mean([run(d,L,K,T23,T26,np.random.default_rng(q)) for q in range(50 if K<17 else 1)],axis=0)
        print(f'  max {K:2}: {s[0]/y:4.0f}/yr avg {s[1]:+.0f}bp  {s[2]/y/K/10:+.1f}%/yr on capital  closed DD {s[3]/K/10:.1f}%  open DD {s[4]/K/10:.1f}%')
