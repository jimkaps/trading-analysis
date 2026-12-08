import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lg4
from lg4 import book
tr = book(50,'trend200'); tr['R']=tr.r/tr.stop
tr['q']=pd.qcut(tr.stop,4,labels=['tightest','2','3','widest'])
print(tr.groupby('q',observed=True).agg(n=('r','size'),stop_pct=('stop','mean'),pct_per_trade=('r','mean'),R_per_trade=('R','mean')).round(3).to_string())
for per,lo in [("2018-26",'2018'),("2022-26",'2022')]:
    t=tr[tr.t>=lo]; busy=-1; eq=10000; peak=eq; mdd=0
    for _,x in t.iterrows():
        if x.i<=busy: continue
        eq+=eq*1.0*x.r; peak=max(peak,eq); mdd=max(mdd,1-eq/peak); busy=x.i+24
    print(f"Fixed 1x notional (no risk sizing), one at a time, {per}: end ${eq:,.0f}, maxDD {mdd*100:.1f}%")
