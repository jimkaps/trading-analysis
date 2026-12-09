"""ORB preset E: prop firm (Lucid Flex 50K prop mode) vs own money, Jul 2013 - Nov 2026.

Own money : ORB E net daily P&L (futures_test.daily_pnl, Dukascopy Nasdaq-100 1-min, 1.62 pts costs) on 1 and 2 MNQ.
Prop      : Lucid Flex 50K prop mode as in the skill: 2 MNQ, evaluation days capped at +$1,200, funded uncapped,
            payouts per lucidflex_sim Rules() defaults; cash = payouts you receive (90%) minus $88 per evaluation.
            One continuous run (a new evaluation is bought the day after any failure or breach), plus the same run
            started fresh on 2 Jan 2020.
Outputs: prop_vs_own.png, prop_vs_own_yearly.csv.
"""
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = "/home/user/trading-analysis/"
sys.path.insert(0, ROOT)
sys.path.insert(0, ROOT + ".claude/skills/trading-research/scripts")
import futures_test  # noqa: E402
import lucidflex_sim as lf  # noqa: E402

e, _ = futures_test.daily_pnl(ROOT + "data/nq_1m_2013_2026.parquet")
e.index = pd.DatetimeIndex(e.index).tz_localize(None)
e = e[e.index >= "2013-07-01"]
d = e.reindex(pd.bdate_range(e.index[0], e.index[-1])).fillna(0.0)


def prop_cash(pnl1):
    rules = lf.Rules()
    p2 = 2 * pnl1.values
    rows = [(t.date(), x, min(x, 0.0), min(x, 1200.0), min(min(x, 1200.0), 0.0)) for t, x in zip(pnl1.index, p2)]
    res = lf.simulate(rows, rules, log=True)
    cash = pd.Series(0.0, index=pnl1.index)
    n_eval = n_pay = 0
    for line in res.events:
        day = pd.Timestamp(line[:10])
        msg = line[12:]
        if msg.startswith("buy evaluation"):
            cash[day] -= rules.eval_cost; n_eval += 1
        elif msg.startswith("funded account starts"):
            cash[day] -= rules.activation_cost
        elif msg.startswith("payout"):
            cash[day] += float(msg.split("you get ")[1].split(")")[0]); n_pay += 1
    assert abs(cash.sum() - res.net) < 1 + n_pay, (cash.sum(), res.net)
    return cash, res, n_eval, n_pay


own1, own2 = d, 2 * d
prop, res, n_eval, n_pay = prop_cash(d)
d20 = d[d.index >= "2020-01-01"]
prop20, res20, ne20, np20 = prop_cash(d20)

yr = pd.DataFrame({"own 1 MNQ": own1.groupby(own1.index.year).sum(),
                   "own 2 MNQ": own2.groupby(own2.index.year).sum(),
                   "prop (Lucid, 2 MNQ)": prop.groupby(prop.index.year).sum(),
                   "prop fresh start 2020": prop20.groupby(prop20.index.year).sum()}).round(0)
yr.loc["total"] = yr.sum()
yr.to_csv(ROOT + "research_2026-12-10_scalping/prop_vs_own_yearly.csv")


def dd(s):
    c = s.cumsum()
    return (c - c.cummax()).min()


print(yr.astype("Int64").to_string())
print(f"\nworst drawdown: own 1 MNQ ${dd(own1):,.0f}, own 2 MNQ ${dd(own2):,.0f}, prop cash ${dd(prop):,.0f}")
print(f"prop 2013-26: {n_eval} evaluations (${n_eval * 88:,.0f} fees), {res.passes} passes, {n_pay} payouts, "
      f"received ${res.received:,.0f}")
print(f"prop fresh 2020: {ne20} evaluations, {np20} payouts, net ${res20.net:,.0f}")
for lab, lo in (("2013-19", "2013-07-01"), ("2020-26", "2020-01-01")):
    hi = "2020-01-01" if lab == "2013-19" else "2027-01-01"
    m = (d.index >= lo) & (d.index < hi)
    print(f"{lab}: own 2 MNQ ${own2[m].sum():,.0f}; prop ${prop[m].sum():,.0f}")

# ---------------------------------------------------------------- chart
plt.rcParams.update({"text.parse_math": False, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#999999", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666"})
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 8.5), gridspec_kw={"height_ratios": [3, 2]})
fig.subplots_adjust(left=0.08, right=0.84, top=0.90, bottom=0.07, hspace=0.38)
series = [(own2.cumsum(), C1, "Own money, 2 MNQ"), (own1.cumsum(), C3, "Own money, 1 MNQ"),
          (prop.cumsum(), C2, "Prop firm (Lucid), 2 MNQ")]
for s, c, lab in series:
    a1.plot(s.index, s.values / 1000, color=c, lw=2)
    a1.annotate(f"{lab}\n${s.iloc[-1] / 1000:,.1f}k", (s.index[-1], s.iloc[-1] / 1000), xytext=(8, 0),
                textcoords="offset points", va="center", fontsize=9, color="#191919")
a1.axhline(0, color="#999999", lw=0.8)
a1.axvline(pd.Timestamp("2020-01-01"), color="#bbbbbb", lw=0.8, ls="--")
a1.text(pd.Timestamp("2016-09-01"), a1.get_ylim()[1] * 0.92, "2013–19: ORB E lost money", ha="center",
        color="#666666", fontsize=9)
a1.text(pd.Timestamp("2023-06-01"), a1.get_ylim()[1] * 0.92, "2020–26: ORB E worked", ha="center",
        color="#666666", fontsize=9)
a1.set_ylabel("Cumulative profit, $ thousands")
a1.grid(axis="y", color="#eeeeee")
a1.set_title("Cumulative P&L, Jul 2013 – Nov 2026 (after all costs and fees)", loc="left", fontsize=10,
             color="#191919")

y = yr.drop("total")
x = np.arange(len(y))
w = 0.38
a2.bar(x - w / 2 - 0.01, y["own 2 MNQ"] / 1000, w, color=C1, label="Own money, 2 MNQ")
a2.bar(x + w / 2 + 0.01, y["prop (Lucid, 2 MNQ)"] / 1000, w, color=C2, label="Prop firm (Lucid), 2 MNQ")
a2.axhline(0, color="#999999", lw=0.8)
a2.set_xticks(x, [str(i) for i in y.index])
a2.set_ylabel("$ thousands")
a2.grid(axis="y", color="#eeeeee")
a2.legend(frameon=False, loc="upper left", fontsize=9)
a2.set_title("Profit by year (2013 is Jul–Dec, 2026 is Jan–Nov)", loc="left", fontsize=10, color="#191919")
fig.suptitle("ORB preset E: prop firm vs your own money", x=0.08, ha="left", fontsize=14, color="#191919")
fig.text(0.08, 0.935, f"Own money needs a funded futures account (worst drawdown on 2 MNQ ${-dd(own2):,.0f}). "
         f"Prop needs only evaluation fees ({n_eval} × $88 = ${n_eval * 88:,.0f} over 13 years).",
         fontsize=9, color="#666666")
fig.savefig(ROOT + "research_2026-12-10_scalping/prop_vs_own.png", dpi=110)
print("saved prop_vs_own.png")
