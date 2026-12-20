"""Flat periods of the wick mix, alone and with the frozen NQ event fade added ($ per R). Post-hoc look, 2023-01 to 2026-11."""
import json, numpy as np, pandas as pd
H='deep/wick_search'; D=json.load(open(f'{H}/combo_curves.json')); R=D['rows']; d0=D['day0']//86400
k=[r['mix'] for r in R].index('Original + deep max 2'); mix=pd.Series(D['curves'][k]['c'],index=range(d0,d0+len(D['curves'][k]['c'])))
od=pd.Series(D['curves'][k]['o'],index=mix.index)
t=pd.read_pickle('deep/recent_regime/out/locked/trades_event.pkl')['trs']['USATECHIDXUSD']; t=t[(t.vid==115)&(t.entry>='2023-01-01')&(t.entry<'2026-12-01')]
ex=(t.entry+t.hold).dt.tz_convert('UTC'); ef=pd.Series(t.r.values,index=[int(x.timestamp())//86400 for x in ex]).groupby(level=0).sum().reindex(mix.index,fill_value=0).cumsum()
print('event fade trades',len(t),'avg R',round(t.r.mean(),3),'total R',round(t.r.sum(),1))
def flat(c):
    c=c.values; pk=np.maximum.accumulate(np.maximum(c,0)); runs=[];s=0
    for i in range(1,len(c)):
        if c[i]>pk[i-1]+1e-9: runs.append(i-s); s=i
    runs.append(len(c)-s); runs=sorted(runs,reverse=True)
    m=pd.Series(np.diff(np.r_[0,c]),index=pd.to_datetime(mix.index*86400,unit='s')).resample('MS').sum()
    q=m.resample('QS').sum()
    return dict(longest_days=runs[0],next=runs[1:3],days_over_90=sum(r for r in runs if r>90),months_up=f'{(m>0).sum()}/{len(m)}',months_flat=int((m.abs()<1).sum()),quarters_up=f'{(q>0).sum()}/{len(q)}',total=round(c[-1]))
rows={}
rows['Mix only']=flat(mix)
for u in (100,200,300): rows[f'Mix + event fade ${u}/R']=flat(mix+ef*u)
rows['Event fade only $200/R']=flat(ef*200)
print(pd.DataFrame(rows).T.to_string())
out=dict(day0=D['day0'],mix=[int(x) for x in mix],ef=[round(float(x),2) for x in ef],od=[int(x) for x in od]); json.dump(out,open(f'{H}/flat_curves.json','w'),separators=(',',':'))
# drawdown with event fade (closed for EF; EF stops cap a trade near -1R)
for u in (0,200):
    c=mix+ef*u; pk=np.maximum.accumulate(np.maximum(c.values,0)); print(u,'closed DD',round((c.values-pk).min()),'worst with open wick trades',round((c.values-pk+ (od.values-(mix.values-np.maximum.accumulate(np.maximum(mix.values,0))))).min()))
