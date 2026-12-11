import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
src = open('funded_vs_own.py', encoding='utf-8').read()
ns = {'np': np}; exec(src[src.index('FEE, TGT'):src.index("P('=== Lucid Flex")], ns); flex = ns['flex_timeline']
S = pd.read_csv('vb_streams.csv', index_col=0, parse_dates=True)
x = S['Branch, entries to 10:30'].loc['2019':]; v = x.to_numpy()
curves = {
    'Own money, 1 MNQ': x.cumsum(),
    'Own money, 3 MNQ': (3 * x).cumsum(),
    'Lucid: eval 2 MNQ, then funded 1 MNQ': pd.Series(flex(v, 2, 1)[0], x.index).cumsum(),
    'Lucid: eval 3 MNQ, then funded 3 MNQ': pd.Series(flex(v, 3, 3)[0], x.index).cumsum(),
}
C = ['#257de0', '#f47230', '#00b894', '#f2a600']
TXT, TXT2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.size': 10, 'text.parse_math': False, 'axes.edgecolor': GRID, 'xtick.color': TXT2, 'ytick.color': TXT2})
fmt = matplotlib.ticker.FuncFormatter(lambda v, _: (f'${v/1000:,.1f}k'.replace('.0k', 'k')) if abs(v) >= 1000 else f'${v:,.0f}')
fig, ax = plt.subplots(2, 1, figsize=(11, 9), gridspec_kw={'height_ratios': [2, 1]}, sharex=True)
def style(a):
    a.grid(axis='y', color=GRID, lw=0.8); a.spines[['top', 'right', 'left']].set_visible(False); a.tick_params(length=0); a.yaxis.set_major_formatter(fmt)
a = ax[0]; style(a)
for (k, y), c in zip(curves.items(), C):
    a.plot(y.index, y, color=c, lw=2, label=k, drawstyle='steps-post' if k.startswith('Lucid') else 'default')
    a.annotate(f'${y.iloc[-1]/1000:,.1f}k', (y.index[-1], y.iloc[-1]), xytext=(6, 0), textcoords='offset points', va='center', color=TXT, fontsize=9)
a.axhline(0, color=TXT2, lw=0.8)
a.set_title('NQ vol breakout (entries until 10:30): own money vs Lucid Flex 50K, cash P&L 2019 - Nov 2026, after costs', loc='left', color=TXT, fontsize=12)
a.legend(loc='upper left', frameon=False)
a.text(0.99, 0.02, 'Lucid = payouts received (90% split) minus evaluation fees, one account at a time.\nOwn money = full P&L after commissions and 1 pt slippage. Python backtest on NQ index data.',
       transform=a.transAxes, ha='right', va='bottom', color=TXT2, fontsize=8)
a = ax[1]; style(a)
for k, c in zip(list(curves)[:2], C[:2]):
    y = curves[k]; dd = y - y.cummax(); a.plot(dd.index, dd, color=c, lw=1.5, label=f'{k}: drop from its high')
for k, c in zip(list(curves)[2:], C[2:]):
    y = curves[k]; cash = y.diff().fillna(y.iloc[0]); f = cash.clip(upper=0).cumsum()
    a.plot(f.index, f, color=c, lw=1.5, drawstyle='steps-post', label=f'{k}: fees paid so far')
a.axhline(0, color=TXT2, lw=0.8)
a.set_title('Money at risk: own-money drawdowns vs Lucid evaluation fees', loc='left', color=TXT, fontsize=12)
a.legend(loc='lower left', frameon=False, fontsize=8, ncol=2)
a.set_xlim(x.index[0], x.index[-1] + pd.Timedelta(days=220))
fig.tight_layout(); fig.savefig('vb_funded_vs_own.png', dpi=130)
print({k: round(y.iloc[-1]) for k, y in curves.items()}, {k: round((y.cummax()-y).max()) for k, y in list(curves.items())[:2]})
