"""Run the pre-registered tests T1-T5 (see PREREG.md). Writes results/events_scored.csv, results/summary.csv,
results/paths.csv, results/coverage.csv."""
import sys, pathlib, pickle
import numpy as np, pandas as pd

root = pathlib.Path(sys.argv[1])
res = root / "results"
ev = pd.read_csv(root / "data" / "events.csv", parse_dates=["listed"])
ev = ev.drop_duplicates(["index", "side", "ticker", "listed"])
P = pickle.load(open(root / "data" / "prices.pkl", "rb"))
LAST = pd.Timestamp("2026-12-07")          # drop any partial bar from today (2026-12-08)
for k in P:
    P[k] = P[k][P[k].index <= LAST]
cal = P["SPY"].index
DESIGN_END, VAL_START = pd.Timestamp("2016-12-31"), pd.Timestamp("2017-01-01")

COST = {"T1": 24, "T2": 26, "T3": 44, "T4": 24, "T5": 24}
TESTS = {  # id: (index, side, filter, bench)
    "T1": ("SP", "add", None, "SPY"),
    "T2": ("SP", "add", None, "SPY"),
    "T3": ("SP", "drop", "mcap", "SPY"),
    "T4": ("NDX", "add", "recon", "QQQ"),
    "T5": ("NDX", "drop", "recon", "QQQ"),
}

def align(t, listed):
    """Return (E position in cal, status)."""
    if t not in P:
        return None, "missing_ticker"
    px = P[t]
    prev = cal[cal < listed]
    if len(prev) == 0:
        return None, "no_calendar"
    cands = [prev[-1]] + ([listed] if listed in cal else [])
    cands = [c for c in cands if c in px.index]
    if not cands:
        return None, "no_price_at_event"
    E = max(cands, key=lambda c: px.at[c, "Volume"])
    e = cal.get_loc(E)
    if e < 70:
        return None, "short_history"
    hist = px.loc[cal[e - 60]:cal[e - 6], "Volume"]
    if len(hist) < 50:
        return None, "short_history"
    med = hist.median()
    if not (med > 0 and px.at[E, "Volume"] >= 1.5 * med):
        return None, "no_volume_spike"
    return e, "ok"

def get(t, pos, col):
    d = cal[pos]
    px = P[t]
    return px.at[d, col] if d in px.index else np.nan

rows, cov = [], []
for tid, (idx, side, filt, bench) in TESTS.items():
    sub = ev[(ev["index"] == idx) & (ev.side == side)]
    if filt:
        sub = sub[sub[filt]]
    for r in sub.itertuples():
        e, st = align(r.ticker, r.listed)
        ret = np.nan
        if e is not None:
            if tid == "T1":
                a, b, ca, cb = e - 1, e, "Close", "Close"
            elif tid == "T4":
                a, b, ca, cb = e - 4, e, "Open", "Close"
            else:
                a, b, ca, cb = e, e + 5, "Close", "Close"
            if b >= len(cal):
                st = "window_not_complete"
            else:
                s0, s1 = get(r.ticker, a, ca), get(r.ticker, b, cb)
                b0, b1 = get(bench, a, ca), get(bench, b, cb)
                if np.isnan([s0, s1, b0, b1]).any():
                    st = "price_gap_in_window"
                else:
                    ret = (s1 / s0 - 1) - (b1 / b0 - 1)
                    if tid == "T2":
                        ret = -ret
        E = cal[e] if e is not None else pd.NaT
        rows.append(dict(test=tid, ticker=r.ticker, listed=r.listed.date(), E=E, status=st,
                         gross_bp=ret * 1e4 if st == "ok" else np.nan))
sc = pd.DataFrame(rows)
sc["net_bp"] = sc.gross_bp - sc.test.map(COST)
sc["period"] = np.where(sc.E.isna(), np.where(pd.to_datetime(sc.listed) <= DESIGN_END, "design", "validation"),
                        np.where(sc.E <= DESIGN_END, "design", "validation"))
sc.to_csv(res / "events_scored.csv", index=False)
cov = sc.groupby(["test", "period", "status"]).size().unstack(fill_value=0)
cov.to_csv(res / "coverage.csv")

def stats(x):
    x = x.dropna()
    n = len(x)
    if n < 2:
        return dict(n=n)
    by = x.groupby(level=0).mean()
    nd = len(by)
    se_d = by.std(ddof=1) / np.sqrt(nd)
    return dict(n_events=n, n_dates=nd, gross_mean=np.nan, net_mean=by.mean(), se_dates=se_d,
                t_dates=by.mean() / se_d, t_events=x.mean() / (x.std(ddof=1) / np.sqrt(n)),
                event_mean=x.mean(), median=x.median(), hit=(x > 0).mean())

out = []
ok = sc[sc.status == "ok"]
for tid in TESTS:
    for per in ["design", "validation"]:
        s = ok[(ok.test == tid) & (ok.period == per)]
        st = stats(s.set_index("E").net_bp)
        g = s.groupby("E").gross_bp.mean().mean()
        st.update(test=tid, period=per, gross_mean=g)
        out.append(st)
summ = pd.DataFrame(out)[["test", "period", "n_events", "n_dates", "gross_mean", "net_mean", "se_dates",
                          "t_dates", "event_mean", "t_events", "median", "hit"]]
# gates
verdicts = []
for tid in TESTS:
    d = summ[(summ.test == tid) & (summ.period == "design")].iloc[0]
    v = summ[(summ.test == tid) & (summ.period == "validation")].iloc[0]
    under = 2 * v.se_dates > d.net_mean if d.net_mean > 0 else False
    if d.net_mean <= 0:
        verdict = "FAIL (design sign)"
    elif v.net_mean > 0 and v.t_dates >= 2 and v.net_mean >= 0.5 * d.net_mean:
        verdict = "PASS" + (" (clears 2.6)" if v.t_dates >= 2.6 else " (not Bonferroni)")
    else:
        verdict = "FAIL" + (" / underpowered" if under else "")
    verdicts.append(dict(test=tid, design_net=d.net_mean, val_net=v.net_mean, val_t=v.t_dates,
                         half_design=0.5 * d.net_mean, mde_val=2 * v.se_dates, underpowered=under, verdict=verdict))
vd = pd.DataFrame(verdicts)
summ.to_csv(res / "summary.csv", index=False)
vd.to_csv(res / "verdicts.csv", index=False)

# descriptive paths: cumulative excess return from close E-10 to close E+k, S&P adds and mcap drops
paths = []
for side, filt in (("add", None), ("drop", "mcap")):
    sub = sc[(sc.test == ("T2" if side == "add" else "T3")) & sc.E.notna()]
    for r in sub.itertuples():
        e = cal.get_loc(r.E)
        if e + 10 >= len(cal):
            continue
        base_s, base_b = get(r.ticker, e - 10, "Close"), P["SPY"].at[cal[e - 10], "Close"]
        rec = dict(side=side, period=r.period)
        for k in range(-10, 11):
            s = get(r.ticker, e + k, "Close"); b = P["SPY"].at[cal[e + k], "Close"]
            rec[k] = ((s / base_s - 1) - (b / base_b - 1)) * 1e4
        paths.append(rec)
pp = pd.DataFrame(paths).groupby(["side", "period"]).mean().round(0)
pp.to_csv(res / "paths.csv")

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(cov); print(summ.round(2)); print(vd.round(1)); print(pp)
