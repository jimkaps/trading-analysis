"""Follow-up to month_end_rebalance.py: does the stock-vs-bond signal add anything over simply being
long over the same turn-of-month window? Same costs. Usage: python month_end_check.py YF_DIR"""
import sys
sys.argv = [sys.argv[0], sys.argv[1], "results"]
exec(open("month_end_rebalance.py").read().split("if __name__")[0])
for name in ["NDX", "GSPC"]:
    T = build(yf(name, "Close"))
    for N, off in [(4, 2), (4, 3), (5, 1)]:
        d = T[(T.N == N) & (T.off == off)]
        for lab, m in [("always long", d.rel == d.rel), ("long if stocks lagged (rel<0)", d.rel < 0), ("long if stocks led (rel>0)", d.rel > 0)]:
            x = d[m]
            r = pd.Series(net(x, np.ones(len(x))).values, index=pd.DatetimeIndex(x.exit.values))
            st = trade_stats(r, PER)
            print(f"{name} N={N} off={off} {lab:32s} " + "  ".join(f"{p}: n={st[p]['n']} {pct(st[p]['mean'])} t={st[p]['t']:.2f}" for p in st))
        lag, lead = d[d.rel < 0], d[d.rel > 0]
        for lo, hi, p in PER:
            a = net(lag[(lag.exit >= lo) & (lag.exit <= hi)], np.ones(1)); b_ = net(lead[(lead.exit >= lo) & (lead.exit <= hi)], np.ones(1))
            se = np.sqrt(a.var() / len(a) + b_.var() / len(b_))
            print(f"   {p}: lagged minus led = {pct(a.mean() - b_.mean())} (t {(a.mean() - b_.mean()) / se:.2f})")

# --- Is it rebalancing, or just "stocks fell this month"? Split by stocks MTD and bonds MTD separately,
# and a shuffle test of the pre-set comparison (lagged minus led, N=4, off=2, whole 1986-2026).
print("\nSignal decomposition, N=4 off=2, whole period 1986-2026, net per trade:")
for name in ["NDX", "GSPC"]:
    px = yf(name, "Close"); T = build(px)
    d = T[(T.N == 4) & (T.off == 2)].copy()
    days = px.loc["1986-05-01":].index
    s = stk.reindex(days).ffill(); bb = bnd.reindex(days).ffill()
    # rebuild stock-only and bond-only MTD at the same signal day
    sm, bm = [], []
    for m, ex in zip(d.m, d.exit):
        grp = np.where(days.to_period("M") == m)[0]
        prev_end, last = grp[0] - 1, grp[-1]
        sd = last - 4 - 1
        sm.append(s.iloc[sd] / s.iloc[prev_end] - 1); bm.append(bb.iloc[sd] / bb.iloc[prev_end] - 1)
    d["smtd"], d["bmtd"] = sm, bm
    d["r"] = net(d, np.ones(len(d))).values
    def cmp(mask, lab):
        a, b_ = d.r[mask], d.r[~mask]
        print(f"  {name} {lab:40s} yes: n={len(a)} {pct(a.mean())}  no: n={len(b_)} {pct(b_.mean())}  diff t={(a.mean()-b_.mean())/np.sqrt(a.var()/len(a)+b_.var()/len(b_)):.2f}")
    cmp(d.rel < 0, "stocks lagged bonds (rel<0)")
    cmp(d.smtd < 0, "stocks down MTD")
    cmp(d.bmtd > 0, "bonds up MTD")
    cmp((d.smtd >= 0) & (d.rel < 0), "stocks up MTD but lagged bonds")
    cmp((d.smtd < 0) & (d.rel >= 0), "stocks down MTD but beat bonds")
    real = d.r[d.rel < 0].mean() - d.r[d.rel >= 0].mean()
    rng2 = np.random.default_rng(1); sims = []
    for _ in range(5000):
        p = rng2.permutation(d.rel.values) < 0
        sims.append(d.r[p].mean() - d.r[~p].mean())
    print(f"  {name} shuffle test of lagged-minus-led: real {pct(real)}, share of 5000 shuffles >= real {np.mean(np.array(sims) >= real):.3f}")

# --- Neighbourhood: lagged-minus-led difference for every entry/exit window, each period
print("\nNeighbourhood: (long if stocks lagged) minus (long if stocks led), net per trade, t in brackets")
for name in ["NDX", "GSPC"]:
    T = build(yf(name, "Close"))
    T["r"] = net(T, np.ones(len(T))).values
    rows = []
    for (N, off), d in T.groupby(["N", "off"]):
        row = {"N": N, "off": off}
        for lo, hi, p in PER:
            x = d[(d.exit >= lo) & (d.exit <= hi)]
            a, b_ = x.r[x.rel < 0], x.r[x.rel >= 0]
            row[p] = (a.mean() - b_.mean()) / np.sqrt(a.var() / len(a) + b_.var() / len(b_))
        rows.append(row)
    nb = pd.DataFrame(rows)
    print(f"  {name}: {len(nb)} windows; share with diff > 0: " + ", ".join(f"{p} {(nb[p] > 0).mean():.0%}" for _, _, p in PER)
          + "; share with t > 2: " + ", ".join(f"{p} {(nb[p] > 2).mean():.0%}" for _, _, p in PER))
    print("   median t: " + ", ".join(f"{p} {nb[p].median():.2f}" for _, _, p in PER))
    nb.round(2).to_csv(f"results/month_end_neighbourhood_{name}.csv", index=False)
