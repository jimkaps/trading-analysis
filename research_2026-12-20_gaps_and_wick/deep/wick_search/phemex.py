"""Phemex's own 1m bars for every coin-day (and the next day) on which the frozen rule or pick A filled on Binance, 2023+."""
import json,sys,time; from engine import *
sys.path.insert(0,os.path.join(H_,'..','..','paper_tests')); import common as cm
os.makedirs(f'{H_}/phemex',exist_ok=True); pk=json.load(open(f'{H_}/picks.json'))
for c in NEW:
    f=f'{H_}/phemex/{c}.npz'
    if os.path.exists(f): continue
    b={c:load(c)}; s=set()
    for p in (FROZEN,GRID[pk['A']]):
        for t in trades(b,[c],p,t0=T23).t: s|={t//86400,(t+10800)//86400}
    got={}; bad=0
    for day in sorted(s):
        a=int(day)*86400
        for q in (a,a+43200):
            try: j=cm.get_json(f'https://api.phemex.com/exchange/public/md/v2/kline/list?symbol={c}USDT&resolution=60&from={q}&to={q+43200}')
            except Exception as e: bad+=1; continue
            if j.get('code')!=0: bad+=1; continue
            for r in j['data']['rows']:
                if float(r[7])>0: got[int(r[0])]=tuple(float(r[k]) for k in (3,4,5,6))
            time.sleep(0.1)
    if not got: print(c,'no data, failed requests',bad,flush=True); continue
    t=np.array(sorted(got)); v=np.array([got[k] for k in t]); np.savez_compressed(f,t=t,o=v[:,0],h=v[:,1],l=v[:,2],c=v[:,3],days=np.array(sorted(s)))
    print(c,'days',len(s),'bars',len(t),'of',len(s)*1440,'failed requests',bad,pd.to_datetime(t[0],unit='s').date(),flush=True)
print('DONE')
