import sys, numpy as np, pandas as pd
sys.path.insert(0, '.')
from event_fade_bt import load, Engine
b = load(); eng = Engine(b)
ev_i, _ = eng.events((510, 840), 3.0, 10)
ev = pd.DataFrame({'t': b.index[ev_i]}); ev['slot'] = np.where(ev.t.dt.hour == 8, '08:30', '14:00')
ev = ev[ev.t >= pd.Timestamp('2019', tz='America/New_York')]
ev['y'] = ev.t.dt.year; ev['dow'] = ev.t.dt.day_name().str[:3]; ev['dom'] = ev.t.dt.day
tr = pd.read_pickle('confluence2_trades.pkl')[(60, 'skip', 0.05)]
tr = tr[tr.entry >= pd.Timestamp('2019', tz='America/New_York')]
print('events per year:', ev.groupby('y').size().to_dict())
print('trades per year (v2):', tr.groupby(tr.entry.dt.year).size().to_dict())
print('event slot:', ev.slot.value_counts().to_dict())
print('08:30 by weekday:', ev[ev.slot == '08:30'].dow.value_counts().to_dict())
print('14:00 by weekday:', ev[ev.slot == '14:00'].dow.value_counts().to_dict())
fri = ev[(ev.slot == '08:30') & (ev.dow == 'Fri')]
print('08:30 Fridays in first 7 days of month (jobs report):', int((fri.dom <= 7).sum()), 'of', len(fri))
w = ev[(ev.slot == '14:00') & (ev.dow == 'Wed')]
print('14:00 Wednesdays:', len(w), 'months:', w.t.dt.month.value_counts().sort_index().to_dict())
x = ev[ev.slot == '08:30']; mid = x[(x.dom >= 10) & (x.dom <= 15) & x.dow.isin(['Tue', 'Wed', 'Thu'])]
print('08:30 Tue-Thu on 10th-15th (CPI/PPI window):', len(mid), 'of', len(x))
months = ev.t.dt.to_period('M').nunique(); print('months with >=1 event:', months, 'of', ev.t.dt.to_period('M').nunique())
