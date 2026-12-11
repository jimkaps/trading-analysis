"""IBS mean reversion on the Nasdaq-100 (proxy for the Trading 212 US Tech 100 CFD), decided and filled at
15:50 New York from 1-minute data (the app's real decision time). Split 2018-22 / 2023-26.
App rule: buy if (IBS<0.30 and yesterday's IBS<0.30) or IBS<0.10 or RSI(2)<10 (Wilder, live price as the
last close); never buy on Friday, sell any position on Friday; exit next day unless the signal fires again.
Costs per trade (% of exposure): 2-point spread, 0.01 % slippage a side, financing 6.5 %/yr per night held,
0.5 % FX on |P&L|. Units: % per trade, and GBP a year at GBP 2,000 a trade."""
import warnings; warnings.filterwarnings("ignore")
import itertools
import numpy as np, pandas as pd
from nq_lib import load, matrices
from common import row, fmt_row, grid_report, both, by_year

days, O, H, L, C, _ = matrices(load("nq"))
a, b, k = 9 * 60 + 30, 15 * 60 + 50, 16 * 60
hi_s = np.nanmax(H[:, a:b], axis=1); lo_s = np.nanmin(L[:, a:b], axis=1)
cnt = np.sum(~np.isnan(C[:, a:b]), axis=1)
p_s = np.array([r[~np.isnan(r)][-1] if (~np.isnan(r)).any() else np.nan for r in C[:, b - 5:b]])
hi_d = np.nanmax(H[:, a:k], axis=1); lo_d = np.nanmin(L[:, a:k], axis=1)
c_d = np.array([r[~np.isnan(r)][-1] if (~np.isnan(r)).any() else np.nan for r in C[:, k - 5:k]])
D = pd.DataFrame({"hi_s": hi_s, "lo_s": lo_s, "p": p_s, "hi": hi_d, "lo": lo_d, "c": c_d, "n": cnt}, index=days)
D = D[(D.n > 300) & (D.index.dayofweek < 5)].dropna()
D["ibs_live"] = (D.p - D.lo_s) / (D.hi_s - D.lo_s)
D["ibs_full"] = (D.c - D.lo) / (D.hi - D.lo)
D["ibs_prev"] = D.ibs_full.shift()
# RSI(2) Wilder (alpha 0.5) on daily closes; today's value uses the live 15:50 price
def rsi_live(c, p, n=2):
    ch = c.diff(); up = ch.clip(lower=0); dn = (-ch).clip(lower=0)
    au = up.ewm(alpha=1 / n, adjust=False).mean(); ad = dn.ewm(alpha=1 / n, adjust=False).mean()
    chl = p - c.shift()
    au_l = au.shift() * (1 - 1 / n) + chl.clip(lower=0) / n
    ad_l = ad.shift() * (1 - 1 / n) + (-chl).clip(lower=0) / n
    return 100 - 100 / (1 + au_l / ad_l)
D["rsi"] = rsi_live(D.c, D.p)
D["fri"] = D.index.dayofweek == 4
D["prev_hi"] = D.hi.shift()
D = D.iloc[5:]

def costs(entry, exit_, nights, gross):
    return 2.0 / entry + 2 * 0.0001 + 0.065 * nights / 365 + 0.005 * np.abs(gross)

def simulate(sig, exit_rule="next", allow_fri=False):
    """sig: boolean Series (decided at 15:50). exit_rule 'next' = app (hold while the signal repeats),
    'ibs08' = exit when live IBS > 0.8 or price > yesterday's high, 'one' = always next day."""
    idx = D.index; p = D.p.to_numpy(); s = sig.to_numpy(); fri = D.fri.to_numpy()
    il = D.ibs_live.to_numpy(); ph = D.prev_hi.to_numpy()
    out = []; pos = False; e = 0.0; t0 = None
    for i in range(len(idx)):
        can_buy = s[i] and (allow_fri or not fri[i])
        if pos:
            if exit_rule == "next":
                keep = can_buy
            elif exit_rule == "ibs08":
                keep = not (il[i] > 0.8 or p[i] > ph[i]) and (allow_fri or not fri[i])
            else:
                keep = False
            if not keep:
                g = p[i] / e - 1
                nights = (idx[i] - t0).days
                out.append((t0, idx[i], g, g - costs(e, p[i], nights, g)))
                pos = False
                if exit_rule != "next" and can_buy and exit_rule != "one":
                    pass
        if not pos and can_buy and (exit_rule == "next" or True):
            if out and out[-1][1] == idx[i] and exit_rule == "next":
                pass
            pos = True; e = p[i]; t0 = idx[i]
    t = pd.DataFrame(out, columns=["time", "exit_time", "gross", "net"])
    t["pnl"] = t.net * 100
    return t

rows, lines = [], []
def say(s): lines.append(s); print(s, flush=True)
def rep(name, t, note=""):
    r = row(name, t, "%/trade", note=note); rows.append(r); say(fmt_row(r))
    a_, b_ = both(t)
    say(f"    -> GBP/yr at GBP 2,000 a trade: train {a_['yr_avg']*20:.0f}, test {b_['yr_avg']*20:.0f}; worst DD train {a_['dd']*20:.0f} test {b_['dd']*20:.0f}")
    return r

app = ((D.ibs_live < 0.3) & (D.ibs_prev < 0.3)) | (D.ibs_live < 0.1) | (D.rsi < 10)
t_app = simulate(app)
rep("IBS app rule @15:50 (CFD costs)", t_app)
say("    by year %: " + str(by_year(t_app).round(2).to_dict()))
t_app16 = None
rep("Textbook IBS<0.2 -> exit IBS>0.8 or > prev high", simulate(D.ibs_live < 0.2, "ibs08"))
rep("IBS<0.2, exit next day", simulate(D.ibs_live < 0.2, "one", allow_fri=True))
rep("RSI(2)<10 alone (app exits)", simulate(D.rsi < 10))
rep("Old app rule (double IBS<0.3 or IBS<0.1, no RSI)", simulate(((D.ibs_live < 0.3) & (D.ibs_prev < 0.3)) | (D.ibs_live < 0.1)))
rep("App rule allowing Friday entries/holds", simulate(app, allow_fri=True))
# random entries: same number of entries per year, random non-Friday days, 1-night hold
rr = []
for s in range(100):
    rng = np.random.default_rng(s)
    pool = D.index[~D.fri]
    pick = pd.Series(False, index=D.index)
    pick.loc[rng.choice(pool, size=len(t_app), replace=False)] = True
    t = simulate(pick, "one")
    a_, b_ = both(t); rr.append((a_["avg"], b_["avg"]))
rr = np.array(rr)
say(f"RANDOM entries (100 sets, 1-night holds): train avg {rr[:,0].mean():.3f}% (95th {np.percentile(rr[:,0],95):.3f}), "
    f"test avg {rr[:,1].mean():.3f}% (95th {np.percentile(rr[:,1],95):.3f})")
# grid
res = []
for single, dbl, rs, fri in itertools.product([0.05, 0.1, 0.15, 0.2, 0.25, 0.3], [0, 0.2, 0.25, 0.3, 0.35, 0.4],
                                              [0, 5, 10, 15, 20], [False, True]):
    sig = (D.ibs_live < single)
    if dbl: sig |= (D.ibs_live < dbl) & (D.ibs_prev < dbl)
    if rs: sig |= D.rsi < rs
    t = simulate(sig, allow_fri=fri); a_, b_ = both(t)
    res.append(dict(single=single, dbl=dbl, rsi=rs, fri=fri, train_n=a_["n"], train_avg=a_["avg"], train_t=a_["t"],
                    train_yr=a_["yr_avg"], test_n=b_["n"], test_avg=b_["avg"], test_t=b_["t"], test_yr=b_["yr_avg"]))
res = pd.DataFrame(res); res.to_csv("results/nq_ibs_grid.csv", index=False)
g, ok = grid_report(res, ["single", "dbl", "rsi", "fri"], min_n_train=60)
say(f"GRID IBS (360 settings): {g}")
ar = res[(res.single == 0.1) & (res.dbl == 0.3) & (res.rsi == 10) & (~res.fri)]
say("App rule inside grid: train rank %d, test rank %d of %d" % ((ok.train_t > ar.train_t.iloc[0]).sum() + 1,
    (ok.test_t > ar.test_t.iloc[0]).sum() + 1, len(ok)))
pd.DataFrame(rows).to_csv("results/nq_ibs_summary.csv", index=False)
t_app.to_csv("results/nq_ibs_app_trades.csv", index=False)
open("results/nq_ibs_out.txt", "w").write("\n".join(lines) + "\n")
