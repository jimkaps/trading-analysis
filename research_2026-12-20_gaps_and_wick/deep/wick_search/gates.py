"""How often would the planned gates pass the backtest edge, half of it, and no edge? Bootstrap whole event days (Phemex, pick A, 17 coins)."""
import json; from engine import *
p=GRID[json.load(open(f'{H_}/picks.json'))['A']]; B={c:load(c,'phemex') for c in NEW}; d=trades(B,NEW,p,t0=T23)
D=[g.net.values for _,g in d.groupby('day')]; mu=d.net.mean(); rng=np.random.default_rng(3); print('trades',len(d),'days',len(D),'mean',round(mu),'largest day',max(map(len,D)))
def one(shift,keep,n1,n2,first):
    r=[];k=[];j=0
    while len(r)<n2: x=D[rng.integers(len(D))]-shift; r+=list(x); k+=[j]*len(x); j+=1
    r=np.array(r);k=np.array(k)
    if r[:first].mean()<0: return f'STOP at {first}'
    m,t=ct(r[:n1],k[:n1])
    if m<30: return f'STOP at {n1}'
    if m>=keep and t>=1.65: return f'KEEP at {n1}'
    m,t=ct(r[:n2],k[:n2]); return f'KEEP at {n2}' if m>=keep and t>=1.65 else f'STOP at {n2}'
for cfg in ((90,150,300,75),(90,200,300,100),(90,200,400,100)):
    print('keep>=%d bp, t>=1.65 at %d/%d, stop if <0 at %d'%cfg)
    for n,s in (('backtest edge',0),('half the edge',mu/2),('no edge',mu)):
        z=pd.Series([one(s,*cfg) for _ in range(3000)]).value_counts(normalize=True).round(2).to_dict(); print('  ',n,z,'KEEP total',round(sum(v for k,v in z.items() if k[0]=='K'),2))
