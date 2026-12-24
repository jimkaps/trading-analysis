"""Worst drop of each strategy at £1,000 over its longest saved history, and all of them at once."""
import pandas as pd, numpy as np, pots
from pots import cfd, cum, held, c, t, R
t = t.assign(time=pd.to_datetime(t.time)); S = {"IBS 2016-26": held(c["IBS app rule"]) / 2, "ORB 2017-26": pd.Series(cfd((t.exit - t.entry) * t.dir / t.entry).values, t.time), "T3 2016-26": cum(c["T3 trend sleeve"]) / 2}
for k, s in S.items():
    q = s.cumsum(); d = q - q.cummax().clip(lower=0); y = s.rolling(252).sum(); print(k, "worst drop", round(d.min()), d.idxmin().date(), "| worst 12 months", round(y.min()), y.idxmin().date())
j = pd.DataFrame({k: s.groupby(level=0).sum() for k, s in S.items()}).loc["2017":].fillna(0); z = j.sum(axis=1); q = z.cumsum(); d = q - q.cummax(); print("the three together (£3,000): worst drop", round(d.min()), d.idxmin().date(), z.groupby(z.index.year).sum().round().to_dict())
b = pd.read_csv(R + "research_2026-12-09_gaps/bbb_vol_4h_trades_binance.csv"); print("BTC legs saved from", b.entry_t.min())
