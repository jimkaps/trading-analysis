import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
S = pd.read_csv('streams.csv', index_col=0, parse_dates=True)
C = {'EventFade': '#257de0', 'ORB15': '#f47230', 'MethodE': '#00b894', 'IBSboth': '#f2a600'}
NAME = {'EventFade': 'Event fade', 'ORB15': 'ORB15', 'MethodE': 'Method E (NQ ORB E)', 'IBSboth': 'IBS-both'}
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'text.parse_math': False, 'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': TXT2, 'xtick.color': TXT2, 'ytick.color': TXT2})
fig, ax = plt.subplots(3, 1, figsize=(11, 12), gridspec_kw={'height_ratios': [1.3, 1, 0.8]})
def style(a):
    a.grid(axis='y', color=GRID, lw=0.8); a.spines[['top', 'right', 'left']].set_visible(False); a.tick_params(length=0)
    a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'${v/1000:,.1f}k'.replace('.0k','k') if abs(v) >= 1000 else f'${v:,.0f}'))
a = ax[0]; style(a)
for k, c in C.items():
    y = S[k].cumsum(); a.plot(y.index, y, color=c, lw=2, label=NAME[k])
    a.annotate(f'{NAME[k]}  ${y.iloc[-1]/1000:,.1f}k', (y.index[-1], y.iloc[-1]), xytext=(6, 0), textcoords='offset points', va='center', color=TXT, fontsize=9)
a.axvline(pd.Timestamp('2019-01-01'), color=TXT2, lw=0.8, ls=':'); a.set_xlim(S.index[0], S.index[-1] + pd.Timedelta(days=900))
a.set_title('Cumulative P&L, 1 MNQ each, after costs (NQ data 2013 - Nov 2026)', loc='left', color=TXT, fontsize=12)
a.legend(loc='upper left', frameon=False)
a = ax[1]; style(a)
y = S.EventFade.cumsum(); dd = y - y.cummax()
a.plot(y.index, y, color=C['EventFade'], lw=2, label='Cumulative P&L')
a.fill_between(dd.index, dd, 0, color='#9c9c9c', alpha=0.35, lw=0, label='Drawdown from peak')
a.axvline(pd.Timestamp('2019-01-01'), color=TXT2, lw=0.8, ls=':')
a.text(pd.Timestamp('2019-02-01'), y.max() * 0.95, '2019', color=TXT2, fontsize=9)
a.set_title('Event fade alone (current settings, 1 MNQ): +$8.1k since 2019, worst drawdown $1.05k', loc='left', color=TXT, fontsize=12)
a.legend(loc='upper left', frameon=False)
a = ax[2]; style(a)
yr = S.EventFade.groupby(S.index.year).sum(); n = (S.EventFade != 0).groupby(S.index.year).sum()
bars = a.bar(yr.index, yr.values, color=C['EventFade'], width=0.6)
for x, v, k in zip(yr.index, yr.values, n.values):
    a.text(x, v + (40 if v >= 0 else -40), f'${v:,.0f}\n{k} tr', ha='center', va='bottom' if v >= 0 else 'top', color=TXT, fontsize=8)
a.axhline(0, color=TXT2, lw=0.8); a.set_xticks(yr.index); a.set_ylim(yr.min() - 400, yr.max() + 500)
a.set_title('Event fade by year (2026 to 13 Nov)', loc='left', color=TXT, fontsize=12)
fig.tight_layout(); fig.savefig('event_fade_pnl.png', dpi=130)
