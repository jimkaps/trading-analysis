"""The frozen event fade (pick 115) on real NQ futures 5m bars (nq5m_fut.cv, back-adjusted, Dec 2021 - Oct 2025) vs the
research CFD on the same dates. No parameter changed. Run: cd paper_tests; sh ../deep/recent_regime/code/run.sh ../deep/event_fade_futures/ev_fut.py"""
import sys,os,glob
sys.path.insert(0,os.getcwd()); sys.path.insert(0,'../deep/recent_regime/code')
import pandas as pd, numpy as np, lib, common as cm, event_fade_logger as ev
f=pd.read_csv('C:/Users/jimka/work/nq-es-edge-search/data/nq5m_fut.cv',sep=r'\s+',header=None,names=['t','o','h','l','c','x'])
f.index=pd.to_datetime(f.t,unit='s',utc=True).dt.tz_convert('America/New_York'); f=f[~f.index.duplicated()].sort_index()[list('ohlc')]
d=pd.concat([pd.read_pickle(x)[list('ohlc')] for x in sorted(glob.glob(f'{lib.EDGE}/idx/USATECHIDXUSD_202[1-6]_m1.pkl'))]).sort_index(); d=d[~d.index.duplicated()]
d.index=d.index.tz_convert('America/New_York'); med=d.c.rolling(11,center=True,min_periods=3).median()
for k in 'hl':
    bad=(d[k]/med-1).abs()>0.01
    d.loc[bad,k]=d.loc[bad,['o','c']].max(axis=1) if k=='h' else d.loc[bad,['o','c']].min(axis=1)
c=lib.resample(d,'5min')
def todict(b):
    out={}
    for t,o,h,l,cl in b[list('ohlc')].itertuples():
        m=t.hour*60+t.minute
        if t.weekday()<5 and 510<=m<955: out.setdefault(str(t.date()),{})[m]=(o,h,l,cl,'X')
    return out
F,C=todict(f),todict(c)
first=str(f.index[0].date()); last=str(f.index[-1].date())
print('futures file',f.index[0],f.index[-1],'days',len(F),'days with <89 bars',sum(len(v)<89 for v in F.values()))
days=sorted(set(F)&set(C))
for s,n in ((510,'08:30'),(840,'14:00')):
    r=np.array([((F[x][s][1]-F[x][s][2]),(C[x][s][1]-C[x][s][2])) for x in days if s in F[x] and s in C[x]])
    q=r[:,1]/r[:,0]; big=r[:,0]>=np.quantile(r[:,0],.9)
    print(f'{n} bar, CFD range / futures range: median {np.median(q):.2f}; biggest 10% of bars {np.median(q[big]):.2f}; share of those below 0.8: {np.mean(q[big]<.8):.0%}')
ef=[e for e in ev.run({x:F[x] for x in days})]; ec=[e for e in ev.run({x:C[x] for x in days})]
def stat(n,e):
    r=[x['r_net'] for x in e if 'r_net' in x]; bp=[x['usd_net']/2/x['entry']*1e4 for x in e if 'r_net' in x]
    if len(r)<3: print(f'{n:34} n {len(r)}'); return
    cum=np.cumsum(r); dd=(cum-np.maximum.accumulate(np.r_[0,cum])[1:]).min()
    print(f'{n:34} events {len(e):3} trades {len(r):3}  avg {np.mean(r):+.3f}R (t {cm.tstat(r):+.2f})  {np.mean(bp):+5.1f} bp (t {cm.tstat(bp):+.2f})  win {np.mean(np.array(r)>0):.0%}  total {sum(r):+.1f}R  maxDD {dd:.1f}R')
for n,a,b in (('whole file','2000','2100'),('2022 (part of choosing period)','2000','2023'),('2023 to end','2023','2100'),('2023-Mar 2024','2023','2024-04'),('Apr 2024-Oct 2025','2024-04','2100')):
    print(n)
    stat('   real NQ futures',[e for e in ef if a<=e['day']<b]); stat('   research CFD',[e for e in ec if a<=e['day']<b])
kf={(e['day'],e['slot']):e for e in ef}; kc={(e['day'],e['slot']):e for e in ec}
bth=set(kf)&set(kc)
print('events on both',len(bth),'futures only',len(set(kf)-bth),'CFD only',len(set(kc)-bth))
stat('trades: events on both, futures',[kf[k] for k in sorted(bth)]); stat('trades: events on both, CFD',[kc[k] for k in sorted(bth)])
stat('trades: futures-only events',[kf[k] for k in sorted(set(kf)-bth)]); stat('trades: CFD-only events',[kc[k] for k in sorted(set(kc)-bth)])
for s in ('08:30','14:00'): stat(f'2023+ futures {s}',[e for e in ef if e['slot']==s and e['day']>='2023'])
