import json; from engine import *
B={c:load(c) for c in OLD+NEW}; pk=json.load(open(f'{H_}/picks.json')); A=GRID[pk['A']]; T26=int(pd.Timestamp('2026-12-01').timestamp()); T20=int(pd.Timestamp('2020-01-01').timestamp())
def prep(cs,p,a,b):
    d=trades(B,cs,p,t0=a,t1=b); d=d[d.x<b]; L=[]
    for r in d.itertuples():
        b_=B[r.coin]; i,j=np.searchsorted(b_['t'],[r.t,r.x]); lim=b_['c'][i-p[0]]*(1-dist1(b_,p,i)); L.append((b_['t'][i:j]//60,(b_['l'][i:j]/lim-1)*1000))
    return d.reset_index(drop=True),L
def dist1(b,p,i): return p[1][1]/100 if p[1][0]=='pct' else max(0.0075,p[1][1]*b['sd'][i])
def run(d,L,K,a,b,rng):
    o=np.lexsort((rng.random(len(d)),d.t.values)); T=d.t.values;X=d.x.values;N=d.net.values; ope=[];keep=[]
    for i in o:
        ope=[x for x in ope if x>=T[i]]
        if len(ope)<K: ope.append(X[i]); keep.append(i)
    n=(b-a)//60+10; m=np.zeros(n); r=np.zeros(n)
    for i in keep: m[L[i][0]-a//60]+=L[i][1]; r[X[i]//60-a//60]+=N[i]/10
    c=np.cumsum(r); pk=np.maximum(np.maximum.accumulate(c),0); return len(keep),N[keep].mean(),c[-1],(c-pk).min(),(c+m-pk).min()
for nm,p in (('FROZEN 2%/60m',FROZEN),('PICK A',A)):
    for per,a,b in (('2020-22',T20,T23),('2023+',T23,T26)):
        y=(b-a)/31557600
        for cs,cn,Ks in ((['ETH','SOL'],'ETH+SOL',(2,)),(OLD+NEW,'20 coins',(3,5,10,20))):
            d,L=prep(cs,p,a,b)
            for K in Ks:
                s=np.mean([run(d,L,K,a,b,np.random.default_rng(q)) for q in range(50 if K<len(cs) else 1)],axis=0)
                print(f'{nm:14} {per:8} {cn:9} max {K:2} open: {s[0]/y:5.0f} trades/yr avg {s[1]:+6.1f}bp  return on ${K}k capital {s[2]/y/K/10:+5.1f}%/yr  closed DD {s[3]/K/10:6.1f}%  open DD {s[4]/K/10:6.1f}%  ratio {s[2]/y/-s[4]:.2f}',flush=True)
