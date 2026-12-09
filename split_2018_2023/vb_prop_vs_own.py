"""Volatility breakout at 3 MNQ: prop firm (Lucid Flex 50K, target 1 ADR; MFFU Builder 50K, no target; blown accounts
re-bought, one run from Jan 2018) vs the same trades on your own money. Cumulative cash curve, yearly table, and the
capital each route ties up. Chart: results/vb_prop_vs_own.png"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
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
dates = days[d_]; Q = 3; curves = {}
for name, plan, tg in (("Prop: Lucid Flex 50K", "Lucid Flex 50K", 1.0), ("Prop: MFFU Builder 50K", "MFFU Builder 50K", np.nan)):
    g, lo, hi = walk_all(D["H"], D["L"], D["C"], d_, m_, e_, s_, 0.15 * adr_, tg * adr_ if tg == tg else np.full(len(d_), np.nan), WE)
    pnl, low, high = usd(g, lo, hi, np.ones(len(d_)), "nq", Q)
    m = dates >= "2018-01-01"; dd = dates[m]
    fin = ((pnl[m] + 3.24) / 2).astype(float); adv = np.zeros((m.sum(), 1), np.float32); fav = adv.copy()
    adv[:, 0] = (low[m] + 3.24) / 2; fav[:, 0] = high[m] / 2
    cal = ((dd - dd[0]).days).to_numpy().astype(np.int64)
    p = pf.PLANS[plan]; P = np.array([float(p[f]) for f in pf.FIELDS])
    curve = pf.simulate(fin, adv, fav, np.ones(m.sum(), np.int64), cal, 0, 1, 1, P)[0]
    curves[name] = pd.Series(curve, index=dd)
    if tg == tg: curves["Own money (Lucid rules' version)"] = pd.Series(np.cumsum(pnl[m]), index=dd)
C = pd.DataFrame(curves).ffill().fillna(0)
own = C["Own money (Lucid rules' version)"]; luc = C["Prop: Lucid Flex 50K"]; mff = C["Prop: MFFU Builder 50K"]
lines = []
def say(x=""): lines.append(x); print(x)
Y = pd.DataFrame({c: s.groupby(s.index.year).last().diff().fillna(s.groupby(s.index.year).last()) for c, s in (("Own money", own), ("Lucid", luc), ("MFFU", mff))}).round(0).astype(int)
say("Yearly $ at 3 MNQ:\n" + Y.to_string()); say("Total: " + Y.sum().to_string().replace("\n", " | "))
for c, s in (("Own money", own), ("Lucid", luc), ("MFFU", mff)):
    dd_ = (s - s.cummax()).min(); low_pt = s.min()
    say(f"{c}: final ${s.iloc[-1]:,.0f}; worst drawdown ${dd_:,.0f}; lowest point vs start ${low_pt:,.0f}")
open("results/vb_prop_vs_own.txt", "w").write("\n".join(lines) + "\n")
# chart
col = {"Own money": "#257de0", "Lucid": "#f47230", "MFFU": "#00b894"}
fig, ax = plt.subplots(figsize=(9, 5), dpi=200)
for lab, s, c in (("Own money, 3 MNQ", own, col["Own money"]), ("Prop: Lucid Flex 50K, 3 MNQ", luc, col["Lucid"]), ("Prop: MFFU Builder 50K, 3 MNQ", mff, col["MFFU"])):
    ax.plot(s.index, s.values, color=c, lw=2, label=lab)
    ax.annotate(f"{lab.split(',')[0]}  ${s.iloc[-1]/1000:,.1f}k", (s.index[-1], s.iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color="#191919")
ax.axhline(0, color="#999999", lw=0.8)
ax.axvline(pd.Timestamp("2023-01-01"), color="#999999", lw=0.8, ls="--"); ax.text(pd.Timestamp("2023-01-20"), ax.get_ylim()[1] * 0.95, "unseen 2023–26 →", fontsize=8, color="#666666", va="top")
ax.set_title("Volatility breakout: cumulative profit, prop firm vs own money (after all fees)", fontsize=10.5, color="#191919", loc="left")
ax.set_ylabel("Cumulative $", color="#666666", fontsize=9); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v/1000:,.0f}k"))
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"): ax.spines[sp].set_color("#cccccc")
ax.tick_params(colors="#666666", labelsize=8.5); ax.grid(axis="y", color="#eeeeee", lw=0.8)
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
ax.set_xlim(C.index[0], C.index[-1] + pd.Timedelta(days=500))
ax.set_xticks(pd.to_datetime([f"{y}-01-01" for y in range(2019, 2027)]))
ax.set_xticklabels([str(y) for y in range(2019, 2027)])
fig.text(0.01, 0.01, "Backtest, NQ CFD data 2018–Nov 2026. Prop: blown accounts re-bought, payouts after split minus evaluation fees. Own money: same trades, 1 pt slippage + $1.24 per MNQ.", fontsize=6.5, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig("results/vb_prop_vs_own.png")
