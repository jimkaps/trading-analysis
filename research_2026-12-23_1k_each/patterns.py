"""Correlation between the strategies, and does one do better or worse depending on another (only things known before the trade)?
Luck check: the condition is shifted by a random amount in time (1,000 times), which keeps its rhythm but breaks any real link."""
import json, numpy as np, pandas as pd
import pots
from pots import R, cum, held, cfd
rng = np.random.default_rng(1); N = 1000
rd = lambda p, **k: pd.read_csv(R + p, **k)
G9 = "research_2026-12-09_gaps/"; EV = "research_2026-12-09_event_fade_vol_breakout/results/"
S = {}                                                     # result per day of each strategy, only days (or entry days) with a result, £ on £1,000
c = pots.c; S["IBS"] = held(c["IBS app rule"]) / 2; S["T3"] = cum(c["T3 trend sleeve"]) / 2; S["Month-end"] = held(c["IBS + month-end"] - c["IBS app rule"]) / 2
for k in ("IBS", "Month-end"): S[k] = S[k].where(~S[k].round(3).isin([-.1, -.067, -.033]), 0.0)      # days with only a closing cost: nothing was held
t = pots.t; orb = pd.DataFrame(dict(p=cfd((t.exit - t.entry) * t.dir / t.entry).values, dir=t.dir.values), pd.to_datetime(t.time)); S["ORB"] = orb.p
v = rd(EV + "vb_trades_base.csv"); v = v[v.day.isin(pots.st.index[pots.st != 0]) & (v.day >= "2017")]; S["Vol breakout"] = pd.Series(cfd((v.exit - v.entry) * v.side / v.entry).values, pd.to_datetime(v.day))
f = pots.f[pots.f.date >= "2017"]; S["Event fade"] = pd.Series(cfd((f.pout - f.pin) * f.side / f.pin).values, pd.to_datetime(f.date))
a = rd(G9 + "sfp_vol_rebuilt_trades.csv"); b = rd(G9 + "bbb_vol_4h_trades_binance.csv"); b = b[b.leg == "BB-B"].copy(); b["R"] = b.pnl * b.R / (b.q * (b.exit - b.entry) * b.side)
for n, x in (("BTC SFP+VOL", a), ("BTC BB-B", b)): S[n] = (x.R * 5).groupby(pd.to_datetime(x.entry_t.str[:10])).sum()
S["Wick"] = pots.P["Wick catcher"]
S = {k: x.groupby(level=0).sum() for k, x in S.items()}; S = {k: x[(x != 0) & (x.index >= "2016-12-01")].sort_index() for k, x in S.items()}
cal = pd.date_range("2016-12-01", "2026-11-30")
def opened(x):                                             # days that begin with a trade already open
    s = pd.Series(0, cal)
    for p, q in zip(x.entry_t, x.exit_t):
        d = pd.date_range(p[:10], q[:10])[1:]; s[s.index.isin(d)] = 1
    return s
on = lambda k: pd.Series(cal.isin(S[k].index), cal).astype(int)
ST = {"IBS is in a trade": ("IBS", on("IBS")), "Month-end is in a trade": ("Month-end", on("Month-end")), "BTC SFP+VOL is in a trade": ("BTC SFP+VOL", opened(a)), "BTC BB-B is in a trade": ("BTC BB-B", opened(b)),
      "Wick fired in the last 3 days": ("Wick", on("Wick").rolling(3).max().shift(1)), "Event fade traded in the last 3 days": ("Event fade", on("Event fade").rolling(3).max().shift(1)), "Vol breakout traded yesterday": ("Vol breakout", on("Vol breakout").shift(1))}
exits = {**S, "BTC SFP+VOL": (a.R * 5).groupby(pd.to_datetime(a.exit_t.str[:10])).sum(), "BTC BB-B": (b.R * 5).groupby(pd.to_datetime(b.exit_t.str[:10])).sum()}
for k, x in exits.items():
    y = x.reindex(cal); ST[f"{k}'s last result was a loss"] = (k, (y.ffill() < 0).astype(float).where(y.ffill().notna()).shift(1))
    z = x.reindex(cal).fillna(0).rolling(90).sum(); ST[f"{k} is down over 90 days"] = (k, (z < 0).astype(float).where((cal >= x.index[0] + pd.Timedelta(days=90))).shift(1))
def tstat(p, m): 
    n1 = m.sum(-1); n0 = m.shape[-1] - n1; m1 = (m @ p) / n1; m0 = ((1 - m) @ p) / n0; q = p ** 2; v1 = (m @ q) / n1 - m1 ** 2; v0 = ((1 - m) @ q) / n0 - m0 ** 2
    return (m1 - m0) / np.sqrt(v1 / n1 + v0 / n0), m1, m0, n1, n0
def test(p, s):
    s = s.reindex(p.index); ok = s.notna().values; p, s = p[ok], s[ok].values.astype(float)
    if s.sum() < 25 or (1 - s).sum() < 25: return None
    t0, m1, m0, n1, n0 = tstat(p.values, s); L = len(s); sh = rng.integers(int(L * .05) + 1, int(L * .95), N); M = np.stack([np.roll(s, k) for k in sh]); T = tstat(p.values, M)[0]; h = L // 2
    d = []
    for z in (slice(0, h), slice(h, L)): u, w = p.values[z], s[z]; d.append(u[w == 1].mean() - u[w == 0].mean() if 0 < w.sum() < len(w) else np.nan)
    return dict(n_yes=int(n1), n_no=int(n0), yes=m1, no=m0, t=t0, luck=(np.abs(T) >= abs(t0)).mean(), diff_1st_half=d[0], diff_2nd_half=d[1])
if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); P = pots.P
    print("MONTHLY / WEEKLY / DAILY average pair correlation 2023-26:", *[round(P.resample(q).sum().corr().where(~np.eye(9, dtype=bool)).stack().mean(), 3) for q in ("MS", "W", "D")])
    print("weekly\n", P.resample("W").sum().corr().round(2).to_string())
    m = pd.DataFrame({k: x.reindex(cal).fillna(0).resample("MS").sum() for k, x in S.items()}); print("monthly 2017-26 (Nasdaq ones + T3)\n", m.loc["2017":, ["IBS", "ORB", "Vol breakout", "Event fade", "T3", "Month-end"]].corr().round(2).to_string())
    q = P.resample("MS").sum(); print("\naverage £ a month of each, when ORB / IBS / BTC SFP+VOL had a losing / winning month, 2023-26")
    print(pd.DataFrame({f"{k} {n}": q[(q[k] < 0) if n == "lost" else (q[k] > 0)].mean() for k in ("ORB E", "IBS", "BTC SFP+VOL") for n in ("lost", "won")}).round(1).to_string())
    print("\nORB E and IBS, £ a trade on £1,000, 2017-26"); h = on("IBS").reindex(orb.index).values == 1
    for nm, k in (("IBS holding", h), ("IBS flat", ~h), ("IBS holding, ORB long", h & (orb.dir == 1)), ("IBS holding, ORB short", h & (orb.dir == -1)), ("IBS flat, ORB long", ~h & (orb.dir == 1)), ("IBS flat, ORB short", ~h & (orb.dir == -1))):
        x = orb.p[k]; print(f"{nm:26} n {len(x):4}  avg {x.mean():6.3f}  t {x.mean() / x.std() * len(x) ** .5:5.2f}  win {np.mean(x > 0):.0%} | 2017-19 {x[:'2019'].mean():.2f}  2020-22 {x['2020':'2022'].mean():.2f}  2023-26 {x['2023':].mean():.2f}")
    o = [dict(strategy=k, condition=n, **r) for n, (w, s) in ST.items() for k in S if k != w or "loss" in n or "down" in n for r in [test(S[k], s)] if r]
    o = pd.DataFrame(o).sort_values("luck"); o["same_sign"] = np.sign(o.diff_1st_half) == np.sign(o.diff_2nd_half); o.round(3).to_csv("patterns.csv", index=False)
    print(f"\n{len(o)} tests; luck < 5%: {(o.luck < .05).sum()} (by chance {len(o) * .05:.0f}); luck < 1%: {(o.luck < .01).sum()} (by chance {len(o) * .01:.1f}); needed for one real find after {len(o)} tries: < {.05 / len(o):.4f}")
    print(o.head(18).round(3).to_string(index=False)); print("\nORB / IBS rows"); print(o[((o.strategy == "ORB") & o.condition.str.startswith("IBS")) | ((o.strategy == "IBS") & o.condition.str.startswith("ORB"))].round(3).to_string(index=False))
