"""NQ intraday volatility breakout in funded accounts, year by year: Lucid Flex 50K (k 0.3, stop 0.15 ADR, target 1 ADR)
and MFFU Builder 50K (k 0.3, stop 0.15 ADR, no target), 1-3 MNQ, starting Jan 2018, re-buying every failed evaluation
and blown funded account (engine ../prop_firms.py, worst open loss each day checked against the floor). Per calendar
year: evaluations bought, passes, payouts, fees, money received, net. Plus the spread over monthly start dates."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("prop_tpsl.py").read(); exec(src[:src.index("ALL = []")].replace("cache=True", "cache=False"))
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
dates = days[d_]; lines = []
def say(x=""): lines.append(x); print(x, flush=True)
def engine_inputs(pnl, low, high, m):
    fin = ((pnl[m] + 3.24) / 2).astype(float); adv = np.zeros((m.sum(), 1), np.float32); fav = adv.copy()
    adv[:, 0] = (low[m] + 3.24) / 2; fav[:, 0] = high[m] / 2
    return fin, adv, fav, np.ones(m.sum(), np.int64)
rows = []
for plan, tg in (("Lucid Flex 50K", 1.0), ("MFFU Builder 50K", np.nan)):
    p = pf.PLANS[plan]; P = np.array([float(p[f]) for f in pf.FIELDS])
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, 0.15 * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    for q in (1, 2, 3):
        pnl, low, high = usd(g, lo, hi, np.ones(len(d_)), "nq", q)
        m = dates >= "2018-01-01"; dd = dates[m]; fin, adv, fav, nlen = engine_inputs(pnl, low, high, m)
        cal = ((dd - dd[0]).days).to_numpy().astype(np.int64)
        prev = (0, 0, 0, 0.0, 0.0); prev_net = 0.0
        say(f"\n== {plan}, {q} MNQ (k 0.3, stop 0.15 ADR, {'target 1 ADR' if tg == tg else 'no target'}), start Jan 2018 ==")
        say(f"{'year':6s}{'evals':>7s}{'passed':>8s}{'payouts':>9s}{'fees $':>9s}{'received $':>12s}{'net $':>9s}{'own acct $':>12s}")
        for y in range(2018, 2027):
            cut = int(np.searchsorted(dd.values, np.datetime64(f"{y + 1}-01-01")))
            curve, bought, passed, npay, paid, fbust, retired = pf.simulate(fin[:cut], adv[:cut], fav[:cut], nlen[:cut], cal[:cut], 0, 1, 1, P)
            fees = bought * p["fee"]; net = curve[-1]
            yb, yp, yn, yf, yr = bought - prev[0], passed - prev[1], npay - prev[2], fees - prev[3], paid - prev[4]
            own = pnl[(dates >= f"{y}-01-01") & (dates < f"{y + 1}-01-01")].sum()
            say(f"{y:<6d}{yb:7d}{yp:8d}{yn:9d}{yf:9,.0f}{yr:12,.0f}{net - prev_net:9,.0f}{own:12,.0f}")
            rows.append(dict(plan=plan, size=q, year=y, evals=yb, passed=yp, payouts=yn, fees=yf, received=yr, net=net - prev_net, own_account=own))
            prev = (bought, passed, npay, fees, paid); prev_net = net
        tot = pd.DataFrame([r for r in rows if r["plan"] == plan and r["size"] == q])
        say(f"{'total':6s}{tot.evals.sum():7d}{tot.passed.sum():8d}{tot.payouts.sum():9d}{tot.fees.sum():9,.0f}{tot.received.sum():12,.0f}{tot.net.sum():9,.0f}{tot.own_account.sum():12,.0f}")
        # spread over monthly start dates per period
        for lab, (s, e) in (("2018-22", TRAIN), ("2023-26", TEST)):
            med, worst, pay = sim(dates, pnl, low, high, plan, s, e, 21)
            say(f"   {lab}: net per year across monthly starts: median ${med:,.0f}, worst ${worst:,.0f}")
pd.DataFrame(rows).to_csv("results/vb_funded_yearly.csv", index=False)
open("results/vb_funded.txt", "w").write("\n".join(lines) + "\n")
