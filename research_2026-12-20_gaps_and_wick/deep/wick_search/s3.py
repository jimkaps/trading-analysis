"""Step 2 test of the picks and step 3 checks, 2023-01 to 2026-11."""
import json; from engine import *
B={c:load(c) for c in OLD+NEW}; ALL=OLD+NEW; pk=json.load(open(f'{H_}/picks.json'))
P={'FROZEN 2%/60m':FROZEN,'PICK A':GRID[pk['A']],'PICK B':GRID[pk['B']]}; YR=(pd.Timestamp('2026-12-01')-pd.Timestamp('2023-01-01')).days/365.25
def port(d):
    """$1,000 per fill; open losses marked at the worst low of each open trade at the end of each minute-by-minute low."""
    d=d.sort_values('x'); t0=T23//60; n=(int(pd.Timestamp('2026-12-01').timestamp())//60)-t0+500
    op=np.zeros(n); real=np.zeros(n); cnt=np.zeros(n,np.int16)
    for c,g in d.groupby('coin'):
        b=B[c]
        for s,x,net,lim in zip(g.t.values,g.x.values,g.net.values,g.lim.values):
            i,j=np.searchsorted(b['t'],[s,x]); k=b['t'][i:j]//60-t0
            op[k]+=(b['l'][i:j]/lim-1)*1000; cnt[k]+=1; real[x//60-t0]+=net/10
    r=np.cumsum(real); pk_=np.maximum(np.maximum.accumulate(r),0); 
    return r[-1],(r-pk_).min(),(r+op-pk_).min(),int(cnt.max()),r
def add(d,p):
    o=[]
    for c,g in d.groupby('coin'):
        i=np.searchsorted(B[c]['t'],g.t.values); X=dist(B[c],p[1]); o.append(g.assign(lim=B[c]['c'][i-p[0]]*(1-X[i])))
    return pd.concat(o)
def row(n,d,p):
    m,t=ct(d.net,d.day); d=add(d,p); tot,ddc,ddo,mx,r=port(d); dy=d.groupby('day').net.sum()/10
    print(f'{n:30} {len(d)/YR:5.0f}/yr avg {m:+6.1f}bp t {t:+.2f} win {(d.net>0).mean():.0%} | $/yr {tot/YR:+6.0f} closedDD {ddc:6.0f} openDD {ddo:6.0f} max open {mx:2} | ex best 10 days {dy.sum()-dy.nlargest(10).sum():+6.0f} worst day {dy.min():+.0f} days {len(dy)}',flush=True); return r
for n,p in P.items():
    print('\n==',n,p)
    for g,cs in (('17 new coins',NEW),('old 3 coins',OLD),('all 20',ALL)): row('  '+g,trades(B,cs,p,t0=T23),p)
    d=trades(B,NEW,p,t0=T23)
    print('   by year',{int(y):(len(g),round(g.net.mean(),1),round(ct(g.net,g.day)[1],1)) for y,g in d.groupby('year')},'coins positive',int((d.groupby('coin').net.mean()>0).sum()),'/17')
    for nm,kw in (('2x cost',dict(tk=12.,mk=2.)),('5bp through',dict(thr=5e-4)),('10bp through',dict(thr=1e-3)),('short side (info)',dict(side=-1))):
        e=trades(B,NEW,p,t0=T23,**kw); m,t=ct(e.net,e.day); print(f'   {nm:20} n {len(e)} avg {m:+.1f}bp t {t:+.2f}')
    rng=np.random.default_rng(1); sims=[]; mo={}
    for c in NEW:
        t=B[c]['t']; mo[c]=pd.to_datetime(t,unit='s').year.values*12+pd.to_datetime(t,unit='s').month.values
    for k in range(300):
        s=[]
        for c,g in d.groupby('coin'):
            key=mo[c][np.searchsorted(B[c]['t'],g.t.values)]; lo=np.searchsorted(mo[c],key); hi=np.searchsorted(mo[c],key,side='right')
            i=(lo+rng.random(len(g))*(hi-lo)).astype(int); j=np.minimum(i+p[2],len(B[c]['c'])-1); s.append((B[c]['c'][j]/B[c]['c'][i]-1)*1e4-7)
        sims.append(np.concatenate(s).mean())
    print(f'   random entries: mean {np.mean(sims):+.1f}bp, best of 300 {max(sims):+.1f}bp')
# whole grid on the new coins 2023+: how well did 2020-22 ranking carry over (information only)
G=pd.read_csv(f'{H_}/grid_design.csv'); XD={(c,x):dist(B[c],x) for c in NEW for x in DIST}; R=[]
for p in GRID:
    r=[];dy=[]
    for c in NEW:
        e,q,x,m=go(B[c],p,t0=T23,X=XD[c,p[1]]); r.append(x); dy.append(B[c]['t'][e]//86400)
    r=np.concatenate(r); m,t=ct(r,np.concatenate(dy)); R.append((len(r),m,t))
G[['n2','mean2','t2']]=R; G['usd_yr']=G.n2*G.mean2/10/YR; G.to_csv(f'{H_}/grid_both.csv',index=False)
print('\nGRID new coins 2023+: share mean>0',round((G.mean2>0).mean(),2),'rank corr design t vs test t',round(G.t.corr(G.t2,method='spearman'),2),'design mean vs test mean',round(G['mean'].corr(G.mean2,method='spearman'),2))
pd.set_option('display.width',220); f=G[(G.lag==1)&(G.kind=='pct')&(G.tp==0)]
print('lag 1, time exit: avg bp | $/yr per $1k a fill | t'); 
for v in ('mean2','usd_yr','t2'): print(v,'\n',f.pivot(index='d',columns='h',values=v).round(1).to_string())
print('fills/yr',(f[f.h==60].set_index('d').n2/YR).round(0).to_dict())
print('best by test t (hindsight!)\n',G.sort_values('t2',ascending=False).head(8).round(1).to_string())
