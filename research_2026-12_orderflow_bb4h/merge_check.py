"""Does the BB-mid filter improve SFP/VOL by itself, year by year and per leg? (filter added after seeing merge.py)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge as M
df,mid,b4,e4,mid4=M.df,M.mid,M.b4,M.e4,M.mid4
sv=df[df.name!="BB-B"].copy()
bar=np.clip(np.searchsorted(e4,sv.ent.values-1,side="left"),0,len(b4)-1)
above=(b4.close.to_numpy()>mid4.to_numpy())[bar]
sv["ok"]=((sv.dir>0)&above)|((sv.dir<0)&~above)
rows=[]
for leg in ["SFP","VOL","both"]:
    x=sv if leg=="both" else sv[sv.name==leg]
    a=M.simulate(x,mid); f=M.simulate(x[x.ok],mid)
    for lab,t in [("all signals",a),("filtered",f)]:
        y=t.groupby(t.exit.dt.year).R.mean()
        acc=M.account(t)
        rows.append(dict(leg=leg,set=lab,trades=len(t),avgR=t.R.mean(),cagr=acc["cagr"],dd=acc["mdd"],**{str(k):v for k,v in y.items()}))
print(pd.DataFrame(rows).round(2).to_string(index=False))
skipped=sv[~sv.ok]; t=M.simulate(skipped,mid)
print(f"\nThe skipped signals themselves: {len(t)} trades, avg R {t.R.mean():+.3f};  by year {t.groupby(t.exit.dt.year).R.mean().round(2).to_dict()}")
