"""Score Phase 0 against the plan's pass marks (PAPER_TEST_WICK_CATCHER.md section 3)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'C:/Users/jimka/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/scratch-workspaces/a1003522-d68d-4762-ae07-f93fb5524a56/59237bc3-b039-42e5-a58d-7c45827789a2/scratch-2026-12-08-f40c70/deep/recent_regime/code')
from fam_wick import run
HERE = os.path.dirname(os.path.abspath(__file__))
def tstat(x): x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan
c = pd.read_csv(f'{HERE}/check_rows.csv')
print('rows', len(c), 'status', c.status.value_counts().to_dict())
c = c[c.status == 'ok']
lines = []
for coins, label in ((['ETHUSDT', 'SOLUSDT'], 'ETH+SOL (scored)'), (['ETHUSDT'], 'ETH'), (['SOLUSDT'], 'SOL'), (['BTCUSDT'], 'BTC (logged)')):
    s = c[c.coin.isin(coins)]
    for lat in (0, 1, 2, 5):
        k = s[s[f'fill{lat}']]
        k10 = k[k[f'thru{lat}'] >= 10_000]
        lines.append(dict(group=label, latency_s=lat, model_fills=len(s), confirmed=len(k), share=len(k) / len(s),
                          net_confirmed=k.net.mean(), t=tstat(k.net), rejected_postonly=int(s[f'rej{lat}'].sum()),
                          conf_10k=len(k10), share_10k=len(k10) / len(s), net_10k=k10.net.mean(),
                          median_thru_usdt=k[f'thru{lat}'].median(), median_first_s=k[f'tfirst{lat}'].median()))
B = pd.DataFrame(lines)
pd.set_option('display.width', 250)
print(B.round(2).to_string(index=False))
B.to_csv(f'{HERE}/binance_check_summary.csv', index=False)
p = B[(B.group == 'ETH+SOL (scored)') & (B.latency_s == 1)].iloc[0]
print(f"\nPASS MARKS (1 s latency, ETH+SOL): confirmed share {p.share:.0%} (need >= 70%), net {p.net_confirmed:+.1f} bp (need >= +40) ->",
      'PASS' if p.share >= 0.70 and p.net_confirmed >= 40 else 'FAIL')
# Phemex: same rule on Phemex's own 1m prices
for sym in ('ETHUSDT', 'SOLUSDT'):
    fp = f'{HERE}/phemex_{sym}_m1.pkl'
    if not os.path.exists(fp): print(sym, 'no phemex data yet'); continue
    d = pd.read_pickle(fp); d = d[d.v > 0]
    O, L, C = (d[x].to_numpy(float) for x in ('o', 'l', 'c'))
    e, g = run(O, L, C, np.full(len(C), 0.02), 60)
    net = g - 7; et = d.index[e]
    bn = set(pd.to_datetime(c[c.coin == sym].t))
    overlap = sum(1 for t in et if t in bn or (t - pd.Timedelta(minutes=1)) in bn or (t + pd.Timedelta(minutes=1)) in bn)
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    by_year = pd.Series(net, index=et).groupby(et.year).agg(['count', 'mean']).round(1)
    print(f"\nPHEMEX {sym}: fills {len(e)} ({len(e)/yrs:.0f}/yr), net {net.mean():+.1f} bp, t {tstat(net):.2f}, "
          f"worst {net.min():+.0f} bp; within 1 min of a Binance fill: {overlap}/{len(e)}; Binance model fills {len(bn)}")
    print(by_year.T.to_string())
