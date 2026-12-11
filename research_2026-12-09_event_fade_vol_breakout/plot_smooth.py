import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
best, cash = pd.read_pickle('vb_smooth.pkl')
S = pd.read_csv('streams.csv', index_col=0, parse_dates=True)
V = pd.read_csv('vb_streams.csv', index_col=0, parse_dates=True)
D = S[['EventFade']].join(V['Branch, entries to 10:30'].rename('VB'), how='outer').fillna(0.0); D = D[D.index.dayofweek < 5]
idx = D.loc['2019':].index
c = {k: pd.Series(v, idx) for k, v in cash.items()}
curves = {'1 account: vol breakout (now)': c['VB'],
          '2 accounts: + event fade': c['VB'] + c['EventFade'],
          '3 accounts: + Method E': c['VB'] + c['EventFade'] + c['MethodE'],
          '4 accounts: + ORB15': c['VB'] + c['EventFade'] + c['MethodE'] + c['ORB15']}
def flat(C, start):
    C = C.loc[start:]; C = C - C.iloc[0]; hi = C.cummax(); pts = [C.index[0]] + list(C[(C >= hi) & (C > 0)].index) + [C.index[-1]]
    return max((b - a).days for a, b in zip(pts[:-1], pts[1:]))
for k, v in curves.items():
    C = v.cumsum(); m = v.resample('ME').sum()
    print(f"{k:32s} net ${C.iloc[-1]:,.0f}  flat since 2019 {flat(C,'2019')} d, since 2022 {flat(C,'2022')} d, "
          f"months with cash in (2022+) {(m.loc['2022':] > 0).mean():.0%}, losing 6-mo windows (2022+) {(m.loc['2022':].rolling(6).sum().dropna() <= 0).mean():.0%}")
C4 = ['#257de0', '#f47230', '#00b894', '#a35bd6']
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.size': 10, 'text.parse_math': False, 'axes.edgecolor': GRID, 'xtick.color': TXT2, 'ytick.color': TXT2})
fmt = matplotlib.ticker.FuncFormatter(lambda v, _: (f'${v/1000:,.0f}k') if abs(v) >= 1000 else f'${v:,.0f}')
fig, ax = plt.subplots(2, 1, figsize=(11, 9), gridspec_kw={'height_ratios': [2, 1]}, sharex=True)
for a in ax:
    a.grid(axis='y', color=GRID, lw=0.8); a.spines[['top', 'right', 'left']].set_visible(False); a.tick_params(length=0); a.yaxis.set_major_formatter(fmt)
for (k, v), col in zip(curves.items(), C4):
    C = v.cumsum(); ax[0].plot(C.index, C, color=col, lw=2, drawstyle='steps-post', label=k)
    ax[0].annotate(f'${C.iloc[-1]/1000:,.0f}k', (C.index[-1], C.iloc[-1]), xytext=(6, 0), textcoords='offset points', va='center', color=TXT, fontsize=9)
ax[0].axhline(0, color=TXT2, lw=0.8)
ax[0].set_title('Lucid Flex 50K cash (payouts minus fees): one account per strategy, 2019 - Nov 2026', loc='left', color=TXT, fontsize=12)
ax[0].legend(loc='upper left', frameon=False)
ax[0].text(0.99, 0.02, 'Sizes (eval/funded MNQ): breakout 3/1, event fade 6/2, Method E 2/2, ORB15 3/3.\nPython backtests on NQ index data, after costs; 90% split; busted accounts re-bought.',
           transform=ax[0].transAxes, ha='right', va='bottom', color=TXT2, fontsize=8)
for (k, v), col in zip([list(curves.items())[0], list(curves.items())[3]], [C4[0], C4[3]]):
    m = v.resample('QE').sum(); w = 30
    ax[1].bar(m.index + pd.Timedelta(days=-20 if col == C4[0] else 20), m, width=w * 1.2, color=col, label=k + ', per quarter')
ax[1].axhline(0, color=TXT2, lw=0.8)
ax[1].set_title('Cash per quarter: 1 account vs 4 accounts', loc='left', color=TXT, fontsize=12)
ax[1].legend(loc='upper left', frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig('funded_multi_account.png', dpi=130)
