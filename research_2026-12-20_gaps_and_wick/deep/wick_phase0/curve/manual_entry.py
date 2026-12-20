"""Wick catcher traded by hand: buy at market some minutes AFTER the fill minute, sell at the same exit time. Costs 6+6 bp taker."""
import os, sys
import numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); P0=os.path.dirname(HERE); ROOT=os.path.dirname(os.path.dirname(P0))
sys.path.insert(0,f'{ROOT}/paper_tests'); import common as cm
t=pd.read_csv(f'{HERE}/trades.csv',parse_dates=['entry','exit']); px={k:pd.read_pickle(f'{P0}/phemex_{k}USDT_m1.pkl').c for k in ('ETH','SOL')}
def line(n,r):
    r=np.array(r); y=t.entry.dt.year.values
    print(f'{n:44} avg {r.mean():+6.1f}bp t {cm.tstat(r.tolist()):+.2f} win {(r>0).mean():.0%} $ {r.sum()/10:+.0f}  by year',[round(r[y==k].mean(),1) for k in (2023,2024,2025,2026)])
line('limit order already resting (backtest)',t.net)
for d in (0,1,2,3,5,10):
    r=[];late=[]
    for x in t.itertuples():
        s=px[x.coin]; e=s.asof(x.entry+pd.Timedelta(minutes=d)); r.append((x.exit_px/e-1)*1e4-12); late.append((e/x.limit-1)*1e4)
    line(f'market buy at close of fill minute +{d}',r); print('     price vs limit, average bp',round(np.mean(late),1),'median',round(np.median(late),1))
