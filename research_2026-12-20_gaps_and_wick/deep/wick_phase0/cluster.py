import pandas as pd, numpy as np
c = pd.read_csv('check_rows.csv', parse_dates=['t']); c = c[c.coin.isin(['ETHUSDT', 'SOLUSDT'])]
c['day'] = c.t.dt.date
both_min = c.groupby('t').coin.nunique().ge(2).sum()
days = c.groupby('day').agg(n=('net', 'size'), net_sum=('net', 'sum'))
print('fills', len(c), 'days', len(days), 'minutes with both coins', both_min, 'days with 2+ fills', (days.n >= 2).sum())
print('worst days (sum of fill %):'); print((days.sort_values('net_sum').head(5).net_sum / 100).round(2).to_string())
s = c.sort_values('t').net / 100
dd = (s.cumsum() - s.cumsum().cummax()).min()
print('pooled worst drawdown, sum of fill %:', round(dd, 1), '| worst single fill %:', round(s.min(), 1))
print('share of total profit from top 10 fills:', round(s.nlargest(10).sum() / s.sum(), 2))
