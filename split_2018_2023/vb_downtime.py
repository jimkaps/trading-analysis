"""Can the NQ intraday volatility breakout spend less time below its last high?

Base: 09:30 open +/- 0.3 x prior RTH range stop orders, stop 0.15 ADR, target 1 ADR, flat 15:55, 1 MNQ own money,
1 pt + $1.24 a trade. A small, fixed list of changes, each judged on 2018-22 (TRAIN) and then on 2023-26 (unseen):
  - trend filters (trade only with the prior close vs its 50- or 200-day average)
  - volatility filters (14-day ADR above its 100-day average; prior day narrower / wider than its 20-day average)
  - entry cut-off (no new entries after 10:30 / 11:00 / 12:00)
  - break-even stop (move stop to entry once +0.15 or +0.3 ADR in profit)
  - equal-risk sizing (size so each trade risks the same $: more contracts in quiet years, fewer in wild ones)
  - running it next to ORB E and IBS
Down time = longest stretch from an equity high to the next new high (calendar days), and % of weekdays below the
last high by more than $500. Filters are also compared with random skips of the same share of trades (200 draws)."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("prop_tpsl.py").read(); exec(src[:src.index("ALL = []")].replace("cache=True", "cache=False"))
from common import TRAIN, TEST

D = load("nq"); days = D["days"]
prior_rng = prev_valid(np.where(D["valid"], D["hi"] - D["lo"], np.nan)); k = 0.3
ent = []
for d in range(len(days)):
    o = D["op"][d]; r = prior_rng[d]
    if not (o == o and r == r and D["adr"][d] > 0 and D["valid"][d]): continue
    bu, bd = o + k * r, o - k * r
    for m in range(WS + 1, WE):
        hh, ll = D["H"][d, m], D["L"][d, m]
        if hh != hh: continue
        u, dn = hh >= bu, ll <= bd
        if u and dn: break
        if u: ent.append((d, m, max(bu, D["O"][d, m]), 1, D["adr"][d])); break
        if dn: ent.append((d, m, min(bd, D["O"][d, m]), -1, D["adr"][d])); break
E = np.array(ent); d_, m_, e_, s_, adr_ = E[:, 0].astype(np.int64), E[:, 1].astype(np.int64), E[:, 2], E[:, 3].astype(np.int64), E[:, 4]
dates = days[d_]

@njit(cache=False)
def walk_be(H, L, C, d_, m_, e_, side_, sd_, td_, be_, end):
    n = len(d_); g = np.zeros(n)
    for i in range(n):
        d = d_[i]; m0 = m_[i]; e = e_[i]; side = side_[i]; stop = e - side * sd_[i]; tgt = e + side * td_[i]
        lastc = e; x = np.nan; moved = False
        for m in range(m0, end):
            if H[d, m] != H[d, m]: continue
            if (side == 1 and L[d, m] <= stop) or (side == -1 and H[d, m] >= stop):
                x = stop; break
            lastc = C[d, m]
            if m > m0 and ((side == 1 and H[d, m] >= tgt) or (side == -1 and L[d, m] <= tgt)):
                x = tgt; break
            fav = (H[d, m] - e) if side == 1 else (e - L[d, m])
            if not moved and fav >= be_[i]: stop = e; moved = True   # active from the next minute
        if x != x: x = lastc
        g[i] = side * (x - e)
    return g

sd, td = 0.15 * adr_, 1.0 * adr_
g0, lo0, hi0 = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, sd, td, WE)
base = usd(g0, lo0, hi0, np.ones(len(d_)), "nq", 1)[0]

# daily-close features known before 09:30
cl = pd.Series(np.where(D["valid"], D["cl"], np.nan), index=days)
def prior(series_valid, fn):
    s = series_valid.dropna(); return fn(s).reindex(series_valid.index).shift(1).ffill()  # value as of the prior session
sma50 = prior(cl, lambda s: s.rolling(50).mean()); sma200 = prior(cl, lambda s: s.rolling(200).mean()); pcl = prior(cl, lambda s: s)
rng = pd.Series(np.where(D["valid"], D["hi"] - D["lo"], np.nan), index=days)
avg20 = prior(rng, lambda s: s.rolling(20).mean()); prng = prior(rng, lambda s: s)
adr = pd.Series(D["adr"], index=days); adr100 = adr.rolling(100, min_periods=60).mean()
f = lambda x: np.asarray(x.iloc[d_] if hasattr(x, "iloc") else x[d_])
up50 = f(pcl > sma50); up200 = f(pcl > sma200)
masks = {
    "Trend: with 50-day average": np.where(s_ == 1, up50, ~up50),
    "Trend: with 200-day average": np.where(s_ == 1, up200, ~up200),
    "Vol: 14d ADR above 100d average": f(adr > adr100),
    "Vol: prior day narrower than 20d avg": f(prng < avg20),
    "Vol: prior day wider than 20d avg": f(prng > avg20),
    "Entry by 10:30": m_ < 630, "Entry by 11:00": m_ < 660, "Entry by 12:00": m_ < 720,
}
variants = {"Base": base.copy()}
for nm, mk in masks.items(): variants[nm] = np.where(mk, base, 0.0)
for r in (1, 2):
    g = walk_be(D["H"], D["L"], D["C"], d_, m_, e_, s_, sd, td, r * sd, WE)
    variants[f"Break-even after +{r}R ({0.15*r:.2f} ADR)"] = usd(g, g, g, np.ones(len(d_)), "nq", 1)[0]
stop_usd = sd * 2 + 3.24; w = np.median(stop_usd[dates < "2023-01-01"]) / stop_usd   # median TRAIN risk per trade
variants["Equal-risk sizing"] = base * w

orb = pd.read_csv("results/nq_orbE_trades.csv", parse_dates=["time"]); orb = orb.groupby(pd.DatetimeIndex(orb.time).normalize()).usd.sum()
ibs = pd.read_csv("results/nq_ibs_app_trades.csv", parse_dates=["exit_time"]); ibs = ibs.groupby(pd.DatetimeIndex(ibs.exit_time).normalize()).pnl.sum() * 25
BD = pd.bdate_range("2018-01-01", "2026-11-13")
def daily(pnl): return pd.Series(pnl, index=dates).groupby(level=0).sum().reindex(BD).fillna(0)
extra = {"Base + ORB E + IBS": daily(base) + orb.reindex(BD).fillna(0) + ibs.reindex(BD).fillna(0),
         "ORB E + IBS (no VB)": orb.reindex(BD).fillna(0) + ibs.reindex(BD).fillna(0)}

def downtime(x):
    eq = x.cumsum(); peak = eq.cummax(); under = (eq < peak - 1e-9).to_numpy()
    longest = 0; start = None; ix = x.index
    for i, u in enumerate(under):
        if u and start is None: start = i - 1 if i > 0 else 0
        if not u and start is not None: longest = max(longest, (ix[i] - ix[start]).days); start = None
    if start is not None: longest = max(longest, (ix[-1] - ix[start]).days)
    return longest, np.mean((eq < peak - 500).to_numpy()) * 100, (eq - peak).min()

def row(x, per):
    s, e = per; x = x[(x.index >= s) & (x.index < e)]; yrs = len(x) / 260
    lg, pu, dd = downtime(x); m = x.resample("ME").sum()
    return dict(per_yr=x.sum() / yrs, worst_dd=dd, longest_days=lg, pct_under=pu, months_pos=np.mean(m > 0) * 100,
                ratio=(x.sum() / yrs) / -dd if dd < 0 else np.nan)

lines = []
def say(t=""): lines.append(t); print(t)
rows = []
allv = {nm: daily(v) for nm, v in variants.items()} | extra
for nm, x in allv.items():
    for lab, per in (("2018-22", TRAIN), ("2023-26", TEST), ("2018-26", ("2018-01-01", "2027-01-01"))):
        r = row(x, per); r.update(name=nm, period=lab); rows.append(r)
R = pd.DataFrame(rows)
for lab in ("2018-22", "2023-26", "2018-26"):
    say(f"\n== {lab} (1 MNQ own money; ORB E 1 MNQ; IBS GBP 2,000 a trade) ==")
    say(f"{'':40s} {'$/yr':>7s} {'worst DD':>9s} {'longest flat':>13s} {'% days >$500 under':>19s} {'months +':>8s} {'$/yr ÷ DD':>9s}")
    for _, r in R[R.period == lab].iterrows():
        say(f"{r['name']:40s} {r.per_yr:7,.0f} {r.worst_dd:9,.0f} {r.longest_days:9.0f} days {r.pct_under:15.0f}%   {r.months_pos:6.0f}%  {r.ratio:8.2f}")

# random skips of the same share, for every filter
say("\n== Filters vs random skips of the same share of trades (200 draws): percentile of the filter among randoms ==")
say("   (higher = better than chance; for 'longest flat' and '% under', lower days is better so we rank the negative)")
rs = np.random.default_rng(7)
for nm, mk in masks.items():
    keep = mk.mean(); out = {}
    for lab, per in (("2018-22", TRAIN), ("2023-26", TEST)):
        real = row(daily(np.where(mk, base, 0.0)), per); sims = []
        for _ in range(200):
            rm = rs.random(len(base)) < keep; sims.append(row(daily(np.where(rm, base, 0.0)), per))
        S = pd.DataFrame(sims)
        out[lab] = (np.mean(S.per_yr < real["per_yr"]) * 100, np.mean(S.longest_days > real["longest_days"]) * 100, np.mean(S.ratio < real["ratio"]) * 100)
    say(f"   {nm:38s} keeps {keep*100:3.0f}% | train: profit {out['2018-22'][0]:3.0f}  flat {out['2018-22'][1]:3.0f}  ratio {out['2018-22'][2]:3.0f} | unseen: profit {out['2023-26'][0]:3.0f}  flat {out['2023-26'][1]:3.0f}  ratio {out['2023-26'][2]:3.0f}")

# yearly for the main candidates
say("\n== Yearly $ (1 MNQ) ==")
Y = pd.DataFrame({nm: x.groupby(x.index.year).sum() for nm, x in allv.items()}).round(0).astype(int)
say(Y.T.to_string())
R.to_csv("results/vb_downtime.csv", index=False)
pd.DataFrame({nm: x for nm, x in allv.items()}).to_csv("results/vb_downtime_daily.csv")
open("results/vb_downtime.txt", "w").write("\n".join(lines) + "\n")
