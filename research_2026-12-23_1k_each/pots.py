"""£1,000 in each strategy that passed testing, Jan 2023 - Nov 2026, fixed size (profits not reinvested), after costs.
Uses only result files saved in this repo. % results are applied to a £1,000 pot; currency moves are ignored.
Run from anywhere: python3 pots.py"""
import os, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H) + "/"
A, B = "2023-01-01", "2026-11-30"; days = pd.date_range(A, B)
def day(s): s = s.copy(); s.index = pd.to_datetime(s.index); return s.groupby(level=0).sum().reindex(days).fillna(0.0)
def cfd(gross):                       # £1,000 US Tech 100 CFD opened and closed the same day: 0.02% a round trip, 0.5% FX fee on the P&L
    g = 1000 * gross - 0.2; return g - 0.005 * g.abs()
def cum(c): s = c.dropna(); s.index = pd.to_datetime(s.index); return s.diff().fillna(s.iloc[0])
def held(c):                          # these files book a result on the day of the 15:50 decision; the money is made by 15:50 the next trading day
    return cum(c).shift(1).fillna(0.0)
P = {}
c = pd.read_csv(R + "research_2026-12-10_scalping/pnl_curves.csv", index_col=0)
P["IBS"] = day(held(c["IBS app rule"]) / 2)                                   # saved at £2,000 a trade
s = pd.read_csv(R + "sfp_vol_trades.csv"); P["BTC SFP+VOL"] = day(s.set_index("date").pnl / 10)   # saved on a $10k account
t = pd.read_csv(R + "split_2018_2023/results/nq_orbE_trades.csv"); o = pd.Series((cfd((t.exit - t.entry) * t.dir / t.entry)).values, t.time)
e = pd.read_csv(R + "research_2026-12-11_one_funded_account/results/e_trades.csv"); e = e[e.date > t.time.max()]
P["ORB E"] = day(pd.concat([o, pd.Series(cfd((e.pts + 1) / t.entry.iloc[-1]).values, e.date)]))    # last two weeks: entry price approximated
b = pd.read_csv(R + "research_2026-12-09_gaps/bbb_vol_4h_trades_phemex.csv"); b = b[b.leg == "BB-B"]
b["d"] = b.exit_t.str[:10]; b["net"] = b.pnl * b.R / (b.q * (b.exit - b.entry) * b.side)   # the saved R is before costs, pnl after
P["BTC BB-B"] = day(b.set_index("d").net * 5.0)                              # 0.5% of £1,000 at risk
P["T3 trend"] = day(cum(c["T3 trend sleeve"]) / 2)
D = json.load(open(R + "research_2026-12-20_gaps_and_wick/deep/wick_search/combo_curves.json")); k = [r["mix"] for r in D["rows"]].index("Original + deep max 2")
w = D["curves"][k]; ix = pd.date_range("2023-01-01", periods=len(w["c"])); P["Wick catcher"] = day(pd.Series(np.diff(np.r_[0, w["c"]]), ix) / 4)   # saved on $4,000
v = pd.read_csv(R + "research_2026-12-09_event_fade_vol_breakout/results/vb_trades_base.csv"); st = pd.read_csv(R + "research_2026-12-09_event_fade_vol_breakout/results/vb_streams.csv", index_col=0)["Branch + narrow filter"]
v = v[v.day.isin(st.index[st != 0])]; P["NQ vol breakout"] = day(pd.Series(cfd((v.exit - v.entry) * v.side / v.entry).values, v.day))
f = pd.read_csv(R + "research_2026-12-09_event_fade_vol_breakout/results/trades_eventfade.csv"); P["NQ event fade"] = day(pd.Series(cfd((f.pout - f.pin) * f.side / f.pin).values, f.date))
P["Month-end"] = day(held(c["IBS + month-end"] - c["IBS app rule"]) / 2)
P = pd.DataFrame(P)
def row(s):
    q = s.cumsum(); y = s.groupby(s.index.year).sum(); m = s.resample("MS").sum(); n = len(s) / 365.25
    return dict(total=s.sum(), per_year=s.sum() / n, worst_drop=(q - q.cummax().clip(lower=0)).min(), worst_month=m.min(), months_up=f"{(m > 0).sum()}/{len(m)}", **{str(a): x for a, x in y.items()})
live = ["IBS", "BTC SFP+VOL", "ORB E"]
T = {k: row(P[k]) for k in P}; T["LIVE 3 (£3,000)"] = row(P[live].sum(axis=1)); T[f"ALL {P.shape[1]} (£{P.shape[1]},000)"] = row(P.sum(axis=1)); T = pd.DataFrame(T).T
if __name__ == "__main__":
    pd.set_option("display.width", 250); print(T.map(lambda x: round(x) if isinstance(x, float) else x).to_string())
    print("BB-B best trades, net R:", b[b.d >= A].net.nlargest(3).round(1).tolist(), "of", round(b[b.d >= A].net.sum(), 1))
    print("vol breakout check: file $", round(v[v.day >= A].usd.sum()), "event fade $", round(f[f.date >= A].usd.sum()), "ORB $", round(t[t.time >= A].usd.sum()))
    print("wick open drawdown on £1,000:", round(min(w["o"]) / 4)); print(P.resample("MS").sum().corr().round(2).to_string())
    P.round(3).to_csv(H + "/daily.csv"); T.to_csv(H + "/summary.csv")
