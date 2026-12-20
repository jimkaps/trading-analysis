"""Same rule, same days: Binance prices vs Phemex's own prices (2023+)."""
import json; from engine import *
pk=json.load(open(f'{H_}/picks.json')); cs=[c for c in NEW if os.path.exists(f'{H_}/phemex/{c}.npz')]; P={};B={}
for c in cs:
    P[c]=load(c,'phemex'); b=load(c); days=np.unique(P[c]['t']//86400); k=np.isin(b['t']//86400,days); B[c]={q:v[k] for q,v in b.items()}
print('coins with Phemex data',len(cs),'missing',[c for c in NEW if c not in cs])
for n,p in (('FROZEN',FROZEN),('PICK A',GRID[pk['A']])):
    a,b=trades(B,cs,p,t0=T23),trades(P,cs,p,t0=T23)
    for nm,d in (('Binance',a),('Phemex',b)):
        m,t=ct(d.net,d.day); print(f'{n} {nm:8} trades {len(d):5} avg {m:+6.1f}bp t {t:+.2f} win {(d.net>0).mean():.0%} worst {d.net.min()/100:+.1f}%  by year',{int(y):(len(g),round(g.net.mean(),1)) for y,g in d.groupby('year')})
    for th in (5e-4,1e-3):
        d=trades(P,cs,p,t0=T23,thr=th); m,t=ct(d.net,d.day); print(f'   Phemex, {th*1e4:.0f}bp through: n {len(d)} avg {m:+.1f}bp t {t:+.2f}')
    ka=a.assign(k=a.t//300); kb=b.assign(k=b.t//300); s=set(zip(kb.coin,kb.k)); near=[any((c,k+z) in s for z in (-1,0,1)) for c,k in zip(ka.coin,ka.k)]
    print('   Binance trades that also fill on Phemex within ~5 min:',f'{np.mean(near):.0%}')
    if n=='PICK A' or 1: print('   per coin Phemex (n, avg):',{c:(len(g),round(g.net.mean())) for c,g in b.groupby('coin')})
