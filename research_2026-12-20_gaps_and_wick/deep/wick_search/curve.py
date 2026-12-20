"""P&L page for the deep wick rule: Phemex prices, 17 new coins, max 5 open, $1,000 a trade, 2023-01 to 2026-11."""
import json,sys; from engine import *
R=os.path.normpath(f'{H_}/../..'); sys.path.insert(0,f'{R}/paper_tests'); import wick_deep_logger as w
A=GRID[json.load(open(f'{H_}/picks.json'))['A']]; B={c:load(c,'phemex') for c in NEW}; w.COINS.append('MATIC'); rows=[]; lows={}
for c in NEW:
    b=B[c]; bars=list(zip(b['t'].tolist(),*(b[k].tolist() for k in 'ohlc'),[1.0]*len(b['t'])))
    for x in w.replay(bars,T23,bars[-1][0]+60)[0]:
        k=(c,w.iso(x['ts'])); lows[k]=x['lows']; rows.append(dict(coin=c,fill_minute=k[1],exit_minute=w.iso(x['exit_ts']),net_bp=x['net'],reason=x['reason']))
tk,tot,dd,odd,_=w.portfolio(rows,lows); ev={}
for r in tk:
    e,x=w.unix(r['fill_minute']),w.unix(r['exit_minute']); ev.setdefault(x,[0,0])[0]+=r['net_bp']/10
    for m,v in lows[r['coin'],r['fill_minute']]:
        if e+m*60<x: ev.setdefault(e+m*60,[0,0])[1]+=v*10
s=p=0; eq=[]; D=[]
for t in sorted(ev):
    s+=ev[t][0]; p=max(p,s); 
    if ev[t][0]: eq.append([t,round(s,1)])
    D.append((t//86400*86400,s+ev[t][1]-p,s-p))
D=pd.DataFrame(D,columns=['d','o','c']); g=D.groupby('d').agg(o=('o','min'),c=('c','last')); out=[]
for d,x in g.iterrows(): out+=[[int(d),round(prev if out else 0,1)] if out else [int(d),0],[int(d)+43200,round(x.o,1)],[int(d)+86400,round(x.c,1)]]; prev=x.c
n=pd.DataFrame(tk); n['u']=n.net_bp/10; n['y']=n.exit_minute.str[:4]; M=lambda v:('-' if v<0 else '+')+'$'+format(abs(round(v)),',')
Y=[(y,len(q),(q.u>0).mean(),q.net_bp.mean()/100,q.u.sum()) for y,q in n.groupby('y')]
z=n.groupby(n.exit_minute.str[:10]).u.sum().sort_values(); print('trades',len(n),'total',round(tot),'win',round((n.u>0).mean(),3),'avg',round(n.net_bp.mean()),'PF',round(n.u[n.u>0].sum()/-n.u[n.u<0].sum(),2),'bounce share',round((n.reason=='bounce').mean(),2),'closedDD',round(dd*50),'openDD',round(odd*50)); print(Y); print('days',len(z),'best10',round(z[-10:].sum()),'worst',z[:3].round().to_dict(),'best',z[-3:].round().to_dict(),'worst trade',round(n.u.min()),'2026 since Mar',round(n.u[n.exit_minute>='2026-03'].sum()),(n.exit_minute>='2026-03').sum())
T=open(f'{H_}/../wick_phase0/curve/page_template.html',encoding='utf-8').read()
def rep(a,b):
    global T; assert a in T,a; T=T.replace(a,b)
rep('Wick catcher P&amp;L curve','Deep wick catcher P&amp;L curve'); rep('Wick catcher: backtest P&amp;L','Deep wick catcher: backtest P&amp;L')
rep('ETH and SOL on Phemex prices, Jan 2023 to Nov 2026. $1,000 per trade, no compounding, after costs. Backtest, not live results.','17 coins on Phemex prices, Jan 2023 to Nov 2026. $1,000 per trade, at most 5 open ($5,000 in all), no compounding, after costs. Backtest, not live results.')
rep('1,-100,2000,[0,500,1000,1500,2000]','1,-300,6500,[0,2000,4000,6000]'); rep('0,-450,0,[0,-200,-400]','0,-2800,0,[0,-1000,-2000]')
rep('<th>Win rate</th><th>Profit</th>','<th>Win rate</th><th>Average</th><th>Profit</th>')
rep('__TILES__',''.join(f'<div><span>{a}</span><b>{b}</b></div>' for a,b in (('Total profit',M(tot)),('Trades',len(n)),('Win rate',f'{(n.u>0).mean():.0%}'),('Average per trade',f'{n.net_bp.mean()/100:+.2f}%'))))
rep('__ROWS__',''.join(f"<tr><td>{y+(' (to Nov)' if y=='2026' else '')}</td><td>{k}</td><td>{a:.0%}</td><td>{m:+.2f}%</td><td>{M(u)}</td></tr>" for y,k,a,m,u in Y)); rep('__DATA__',json.dumps(dict(eq=eq,dd=out),separators=(',',':')))
open(f'{R}/deep_wick_pnl.html','w',encoding='utf-8').write(T)
