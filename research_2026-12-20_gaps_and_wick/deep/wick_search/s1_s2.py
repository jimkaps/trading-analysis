"""Step 1 (frozen rule on new coins) and the design-period grid with the two picks. Prints nothing from 2023+ for the grid."""
import json,time; from engine import *
B={c:load(c) for c in OLD+NEW}
def show(n,d):
    m,t=ct(d.net,d.day); print(f'{n:34} n {len(d):5} avg {m:+6.1f}bp t(day) {t:+.2f} win {(d.net>0).mean():.0%} worst {d.net.min()/100:+.1f}%'); return m,t
print('STEP 1: frozen rule, 2023+'); d=trades(B,NEW,FROZEN,t0=T23); show('17 new coins',d); 
for c,g in d.groupby('coin'): show('  '+c,g)
for y,g in d.groupby('year'): show(f'  {y}',g)
show('old 3 coins',trades(B,OLD,FROZEN,t0=T23)); show('new coins 2020-22',trades(B,NEW,FROZEN,t1=T23))
t_=time.time(); rows=[]; XD={(c,d):dist(B[c],d) for c in B for d in DIST}
yrs=sum((T23-max(B[c]['t'][0],0))/31557600 for c in B)
for k,p in enumerate(GRID):
    r=[];dy=[]
    for c in B:
        e,q,x,m=go(B[c],p,t1=T23,X=XD[c,p[1]]); r.append(x); dy.append(B[c]['t'][e]//86400)
    r=np.concatenate(r); m,t=ct(r,np.concatenate(dy)); rows.append(dict(lag=p[0],kind=p[1][0],d=p[1][1],h=p[2],tp=p[3],n=len(r),mean=m,t=t))
G=pd.DataFrame(rows); ix={p:i for i,p in enumerate(GRID)}
def nb(p):
    a,d,h,tp=p; ds=[x for x in DIST if x[0]==d[0]]; out=[p]
    for L,cur,f in ((LAGS,a,lambda v:(v,d,h,tp)),(ds,d,lambda v:(a,v,h,tp)),(HOLD,h,lambda v:(a,d,v,tp)),(TP,tp,lambda v:(a,d,h,v))):
        i=L.index(cur); out+= [f(L[j]) for j in (i-1,i+1) if 0<=j<len(L)]
    return [ix[q] for q in out]
N=[nb(p) for p in GRID]; G['pt']=[G.t.values[i].mean() for i in N]; G['pm']=[G['mean'].values[i].mean() for i in N]
G.to_csv(f'{H_}/grid_design.csv',index=False); print('\ngrid done',len(G),'settings',round(time.time()-t_),'s; share with mean>0 in 2020-22:',round((G['mean']>0).mean(),2))
A=int(G.pt.idxmax()); q=G[(G.pm>=30)&(G.pt>=3)]; Bp=int(q.n.idxmax()) if len(q) else None
pd.set_option('display.width',200); print('top 12 by plateau t\n',G.sort_values('pt',ascending=False).head(12).round(2).to_string())
print('most trades with plateau mean>=30 and t>=3\n',q.sort_values('n',ascending=False).head(8).round(2).to_string())
print('frozen rule in the grid\n',G.loc[[ix[FROZEN]]].round(2).to_string(),'rank by pt',int((G.pt>G.pt[ix[FROZEN]]).sum())+1)
print('mean by setting (bp)'); [print(G.groupby(k)['mean'].mean().round(1).to_dict()) for k in (['lag'],['kind','d'],['h'],['tp'])]
json.dump(dict(A=A,B=Bp),open(f'{H_}/picks.json','w')); print('picks',A,GRID[A],Bp,GRID[Bp] if Bp is not None else None)
