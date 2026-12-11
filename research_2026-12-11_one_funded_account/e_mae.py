"""Method E again (same code as zipcheck method_e) with the worst open loss per trade."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'research_2026-12-09_event_fade_vol_breakout'
OUT = HERE / 'results'
os.chdir(SRC); sys.path.insert(0, str(SRC))
import sys, importlib.util, numpy as np, pandas as pd
ZC = 'C:/Users/jimka/work/nq-es-edge-search-zipcheck/code/zipcheck'
sys.path.insert(0, ZC)
spec = importlib.util.spec_from_file_location('me', f'{ZC}/method_e.py'); me = importlib.util.module_from_spec(spec); spec.loader.exec_module(me)
from portfolio_streams import load_m1
df = load_m1().tz_convert('UTC')
days, O, H, L, C = me.day_matrix(df)
with np.errstate(all='ignore'):
    rng = np.nanmax(H[:, :1260], axis=1) - np.nanmin(L[:, :1260], axis=1)
atr = pd.Series(rng).rolling(14, min_periods=10).mean().shift(1).to_numpy()
ny = pd.DatetimeIndex([pd.Timestamp(x.date()).tz_localize('America/New_York') + pd.Timedelta(hours=15, minutes=55) for x in days]).tz_convert('Europe/London')
exm = (ny.hour * 60 + ny.minute).to_numpy(); rows = []
for i in range(len(days)):
    rs, re_, ex, sld = 450, 510, int(exm[i]), atr[i]
    h = H[i, rs:re_]; l = L[i, rs:re_]; ok = ~np.isnan(h); nbar = ok.sum()
    if nbar < (re_ - rs) * 0.8 or sld != sld: continue
    rh, rl = h[ok].max(), l[ok].min()
    if (h[ok] == l[ok]).sum() > nbar * 0.5 or rh <= rl: continue
    ent = -1
    for k in range(re_, ex):
        hh = H[i, k]
        if hh != hh: continue
        o = O[i, k]; a = hh >= rh; b = L[i, k] <= rl
        if a or b:
            if o >= rh: side, px = 1, o
            elif o <= rl: side, px = -1, o
            elif a and b: side, px = (1, rh) if rh - o <= o - rl else (-1, rl)
            elif a: side, px = 1, rh
            else: side, px = -1, rl
            ent = k; break
    if ent < 0: continue
    lastc, res, worst = px, None, 0.0
    for k in range(ent, ex):
        hh = H[i, k]
        if hh != hh: continue
        lastc = C[i, k]; adv = (L[i, k] - px) if side == 1 else (px - hh); worst = min(worst, adv)
        if adv <= -sld: res = -sld; worst = -sld; break
    if res is None: res = (lastc - px) * side
    rows.append(dict(date=days[i], pts=res - 1.0, worst=worst - 1.0))
T = pd.DataFrame(rows); T['usd'] = T.pts * 2 - 1.24; T['worst_usd'] = T.worst * 2 - 1.24
T['date'] = pd.to_datetime(T.date).dt.tz_localize(None).dt.normalize()
T.to_csv(str(OUT) + '/e_trades.csv', index=False)
print(len(T), round(T.usd.sum()), 'check vs stream total', round(pd.read_csv('results/streams.csv').MethodE.sum()))
print('worst open loss per MNQ: median', round(T.worst_usd.median()), 'p5', round(T.worst_usd.quantile(.05)), 'min', round(T.worst_usd.min()))
