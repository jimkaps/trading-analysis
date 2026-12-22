"""BB-B against SFP+VOL: correlation of closed P&L by day, week, month, quarter. Uses only trade lists in the repo."""
import os, pandas as pd
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
a = pd.read_csv(R + 'research_2026-12-09_gaps/bbb_vol_4h_trades_phemex.csv', parse_dates=['exit_t'])
b = pd.read_csv(R + 'research_2026-12-09_gaps/sfp_vol_rebuilt_trades.csv', parse_dates=['exit_t'])
t = pd.read_csv(R + 'sfp_vol_trades.csv', parse_dates=['date'])
S = {'BB-B': a[a.leg == 'BB-B'].set_index('exit_t').R, 'TradingView SFP+VOL ($)': t.set_index('date').pnl,
     'rebuilt SFP+VOL (R)': b.set_index('exit_t').R, 'rebuilt VOL': b[b.leg == 'VOL'].set_index('exit_t').R,
     'rebuilt SFP': b[b.leg == 'SFP'].set_index('exit_t').R}
print(pd.DataFrame({n: pd.concat({k: s.resample(q).sum() for k, s in S.items()}, axis=1, sort=True).fillna(0).corr()['BB-B']
                    for n, q in (('day', 'D'), ('week', 'W'), ('month', 'ME'), ('quarter', 'QE'))}).drop('BB-B').round(2).to_string())
