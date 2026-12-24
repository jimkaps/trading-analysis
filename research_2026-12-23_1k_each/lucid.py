"""£1,000 set aside for Lucid Flex 50K evaluations, ORB E prop mode (2/2 MNQ, $1,200 cap), a start every month from Jan 2023.
Cash only: payouts received minus evaluation fees. A trade's worst open loss counts for breaches. When the £1,000 is gone, it stops."""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H) + "/"; sys.path.insert(0, R + ".claude/skills/trading-research/scripts")
import lucidflex_sim as lf
FX = 1.2749; POT = 1000 * FX                                                # GBPUSD 23 Dec 2026 (Yahoo)
e = pd.read_csv(R + "research_2026-12-11_one_funded_account/results/e_trades.csv", parse_dates=["date"])
def run(a, b, cost=115.0):
    t = e[(e.date >= a) & (e.date <= b)]; ru = lf.Rules(eval_cost=cost)
    rows = [(d.date(), 2 * x, min(2 * w, 0), min(2 * x, 1200.0), min(2 * w, 0)) for d, x, w in zip(t.date, t.usd, t.worst_usd)]
    res = lf.simulate(rows, ru, log=True); c = []
    for l in res.events:
        m = l[12:]
        if m.startswith("buy evaluation"): c.append((l[:10], -cost))
        elif m.startswith("payout"): c.append((l[:10], float(m.split("you get ")[1].split(")")[0].replace("$", "").replace(",", ""))))
    s = pd.Series([x for _, x in c], pd.to_datetime([d for d, _ in c])); assert abs(s.sum() - res.net) < 5 + len(s); q = s.cumsum(); broke = np.flatnonzero(q.values < -POT)   # first evaluation it can't pay for
    if len(broke): s = s.iloc[:broke[0]]
    return s, res, bool(len(broke))
if __name__ == "__main__":
    s, r, x = run("2023-01-01", "2026-11-30"); y = (s.groupby(s.index.year).sum() / FX).round(); print("start Jan 2023: £", y.to_dict(), "total £", round(s.sum() / FX), "ran out:", x, "| evals", r.evals_bought, "payouts", r.payouts, "lowest cash £", round(s.cumsum().min() / FX))
    for nm, a, b in (("2023-26", "2023-01-01", "2025-11-01"), ("2018-22", "2018-01-01", "2021-12-01"), ("2013-18", "2013-06-01", "2018-01-01")):
        o = []
        for d in pd.date_range(a, b, freq="MS"):
            s, r, x = run(d, d + pd.DateOffset(months=12)); o.append((s.sum() / FX, x))
        v = np.array([q[0] for q in o]); print(f"12 months from any month, {nm}: starts {len(v)}, median £{np.median(v):.0f}, worst £{v.min():.0f}, best £{v.max():.0f}, lost money {np.mean(v < 0):.0%}, £1,000 used up {np.mean([q[1] for q in o]):.0%}")
