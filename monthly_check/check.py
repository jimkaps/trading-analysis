"""Monthly check: is each strategy still on, and do your real trades match the rules?

    python3 monthly_check/check.py              last finished month
    python3 monthly_check/check.py 2026-12      a chosen month

1. Extends the "by the rules" record of ORB E, IBS and BTC SFP+VOL with fresh public prices (Dukascopy, Phemex), T3 (Yahoo) and the wick rule (Binance).
2. Applies the written stop rules (STRATEGIES.md, "Monthly stop check") at the month end.
3. Compares my_trades.csv, if there is one, with what the rules would have done.
It only reads prices. It cannot place or close trades."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in ("", "ibs-trader", "orb_bot", "research_2026-12-09_gaps", "research_2026-12-23_1k_each"): sys.path.insert(0, os.path.join(ROOT, p))
import fetch_data, sfp_vol_live as sv
from core import early_close
from ibs_trader.backtest import run_backtest
from ibs_trader.config import BacktestConfig, StrategyConfig
from ibs_trader.data import decision_bars
LED, CACHE = os.path.join(HERE, "ledger"), os.path.join(HERE, "cache"); WARN = []; GAP = []
UK, NY = "Europe/London", "America/New_York"


# ------------------------------------------------------------------ prices
def minutes(a, b):
    """Nasdaq-100 1-minute prices, a..b. Finished days are kept in cache/."""
    os.makedirs(CACHE, exist_ok=True); today = pd.Timestamp.now(tz="UTC").date()
    def day(d):
        f = os.path.join(CACHE, f"nq_{d}.pkl")
        if os.path.exists(f): return pd.read_pickle(f)
        x = fetch_data.fetch_day(d)
        if x is not None and len(x) and d < today: x.to_pickle(f)
        return x
    days = [a + timedelta(i) for i in range((b - a).days + 1) if (a + timedelta(i)).weekday() != 5]
    with ThreadPoolExecutor(8) as ex: got = list(ex.map(day, days))
    miss = [str(d) for d, x in zip(days, got) if (x is None or not len(x)) and d.weekday() < 5 and d < today and (d.month, d.day) not in ((12, 25), (1, 1))]
    GAP.extend(miss)
    if miss: WARN.append("No Nasdaq prices for " + ", ".join(miss) + ". If a market was open that day, run the check again later.")
    m = pd.concat([x for x in got if x is not None and len(x)]).sort_index(); return m[~m.index.duplicated()]


def btc_bars():
    f = os.path.join(CACHE, "phemex_4h.csv"); base = os.path.join(ROOT, "research_2026-12-09_gaps", "phemex_4h.csv"); os.makedirs(CACHE, exist_ok=True)
    b = pd.read_csv(f if os.path.exists(f) else base, index_col=0, parse_dates=True).iloc[:-3]          # the last bars may have been unfinished when saved
    now = pd.Timestamp.now(tz="UTC").tz_localize(None); t, rows = int(b.index[-1].timestamp()), []
    while t < now.timestamp():
        u = f"https://api.phemex.com/exchange/public/md/v2/kline/list?symbol=BTCUSDT&resolution=14400&from={t}&to={min(t + 14400 * 900, int(now.timestamp()))}"; d = json.load(urllib.request.urlopen(u, timeout=30))
        if d["code"]: raise RuntimeError(f"Phemex answered {d['code']}")
        rows += d["data"]["rows"]; t += 14400 * 900
    k = pd.DataFrame(rows).iloc[:, [0, 3, 4, 5, 6, 7]]; k.columns = ["t", "open", "high", "low", "close", "volume"]; k.index = pd.to_datetime(k.t.astype("int64"), unit="s"); k.index.name = "time"
    b = pd.concat([b, k.drop(columns="t").astype(float)]); b = b[~b.index.duplicated(keep="last")].sort_index(); b = b[b.index + pd.Timedelta(hours=4) <= now]
    if (np.diff(b.index.values) > np.timedelta64(4, "h")).any(): WARN.append("There is a gap in the BTC prices, so BTC trades near it may be wrong.")
    b.to_csv(f); return f


# ------------------------------------------------------------------ what the rules would have done
def orb_trades(m, first):
    """Preset E, same steps as futures_test.daily_pnl, but keeps each trade. Early-close days exit at 12:55 New York."""
    l = m.tz_convert(UK); out = []; g = {d: x for d, x in l.groupby(l.index.date) if d.weekday() < 5}; days = sorted(g)
    rng = pd.Series({d: (lambda x: x.high.max() - x.low.min() if len(x) else np.nan)(g[d].between_time("00:00", "20:59")) for d in days}); atr = rng.rolling(14, min_periods=10).mean().shift(1)
    for d in days:
        if d < first: continue
        x = g[d]; r = x.between_time("07:30", "08:29"); ex = pd.Timestamp(f"{d} {'12:55' if early_close(d) else '15:55'}", tz=NY); sl = atr[d]
        if len(r) < 48 or (r.high == r.low).sum() > len(r) * .5 or not sl > 0 or m.index[-1] < ex - pd.Timedelta(minutes=5): continue
        up, dn = r.high.max(), r.low.min(); s = x[(x.index >= pd.Timestamp(f"{d} 08:30", tz=UK)) & (x.index < ex)]; h = s[(s.high >= up) | (s.low <= dn)]
        if not len(h) or up <= dn: continue
        k = h.iloc[0]; o = k.open; a, b = k.high >= up, k.low <= dn
        side, px = (1, o) if o >= up else (-1, o) if o <= dn else ((1, up) if up - o <= o - dn else (-1, dn)) if a and b else (1, up) if a else (-1, dn)
        s = s[h.index[0]:]; hit = s[(s.low <= px - sl) if side == 1 else (s.high >= px + sl)]
        out.append(dict(opened=h.index[0], closed=(hit.index[0] if len(hit) else ex).tz_convert(UK), side=side, entry=px, exit=px - side * sl if len(hit) else s.close.iloc[-1], why="stop" if len(hit) else "time"))
    t = pd.DataFrame(out, columns=["opened", "closed", "side", "entry", "exit", "why"]); t["pnl"] = ((t.exit - t.entry) * t.side - 1) * 2 - 1.24; return t


def ibs_run(m):
    """The app's rule at 15:50 New York; £2,000 a trade, Trading 212 costs. A result is booked on the day of the decision, as in the saved record."""
    x = m.rename(columns=str.capitalize); full, snap = decision_bars(x); r = run_backtest(full, StrategyConfig(), BacktestConfig(), snap=snap); pos = r.position; c = snap["Close"].reindex(pos.index)
    g = pos * c.pct_change().shift(-1).fillna(0) * 2000; n = pd.Series(pos.index, index=pos.index).diff().shift(-1).dt.days.fillna(1)
    t = r.trades_frame(); p = g - pos.diff().abs().fillna(pos.abs()) * .2 - .065 * pos * 2000 * n / 365 - .005 * g.abs()
    t = pd.DataFrame([dict(opened=q.entry_date, closed=q.exit_date, side=1, entry=q.entry_price, exit=q.exit_price, why="open" if pd.isna(q.exit_date) else "rule") for q in t.itertuples()], columns=["opened", "closed", "side", "entry", "exit", "why"]); return p, t


def btc_run(f, start=None):
    """start: begin with no open trade at this time, as the live bot did when it was switched on."""
    b = sv.load(f); o = []
    for leg, (s, k) in sv.signals(b).items(): o.append(sv.trades(b, np.where(b.index >= start - pd.Timedelta(hours=6), s, 0) if start is not None else s, k).assign(leg=leg))
    t = pd.concat(o).sort_values("exit_t"); live = (t.exit_t == b.index[-1]) & (t.why == "time"); t.loc[live, "why"] = "open"; t["pnl"] = t.R - 2 * sv.FEE * t.entry / t.dist
    t = t.rename(columns=dict(entry_t="opened", exit_t="closed")).reset_index(drop=True); done = t[t.why != "open"]
    p = done.groupby(done.closed.dt.normalize()).pnl.sum().reindex(pd.date_range("2022-12-01", b.index[-1].normalize())).fillna(0.0); return p, t


# ------------------------------------------------------------------ saved record and stop rules
def extend(name, new, keep_last=True):
    """Add new days to ledger/<name>.csv. Days already saved are recalculated and compared, never changed."""
    f = os.path.join(LED, name + ".csv"); old = pd.read_csv(f, index_col=0, parse_dates=True).pnl; both = old.index.intersection(new.index)[:-1]
    d = (old[both] - new[both]).abs()
    tol = 3 * max(old.abs().median(), .5)
    if len(d) and (d > tol).any(): WARN.append(f"{name.upper()}: {int((d > tol).sum())} saved day(s) no longer match fresh prices (first: {d.index[d > tol][0].date()}). Ask Claude to look before trusting this month.")
    s = pd.concat([old, new[new.index > old.index[-1]]]); s.index.name = "date"; save = s if keep_last else s.iloc[:-1]
    late = [pd.Timestamp(x) for x in GAP if pd.Timestamp(x) > old.index[-1]]          # never save past a day with missing prices: the next run fills it in
    if late: save = save[save.index < min(late) - pd.Timedelta(days=4)] if len(save) > len(old) else save; save = save if len(save) >= len(old) else old
    save.rename_axis("date").rename("pnl").round(4).to_csv(f); return s


def stop_rule(s, year, need_losing_year, asof):
    """Checked at each month end, exactly as in the 10 Dec stop-rule studies. Returns the state at the last month end up to asof."""
    s = s[s.index <= asof]; v, eq, ix = s.values, s.cumsum().values, s.index; end = np.r_[ix[1:].month != ix[:-1].month, True]; sw = s.rolling(year, min_periods=year // 2).std().values * year ** .5
    on, peak, since, r = True, -1e18, None, {}
    for i in range(len(v)):
        peak = max(peak, eq[i])
        if not end[i]: continue
        y = eq[i] - eq[i - year] if i >= year else np.nan; dd = peak - eq[i]; big = dd > sw[i]; r = dict(on=on, below=dd, limit=sw[i], year=y)
        if on and big and (not need_losing_year or y < 0): on, since, sdd, seq = False, ix[i], dd, eq[i]
        elif not on and (y > 0 if need_losing_year else eq[i] >= seq + .5 * sdd): on, since, peak = True, ix[i], eq[i]
        r["on"] = on
    return dict(r, since=since)


# ------------------------------------------------------------------ your real trades
def compare(name, exp, mine, a, b):
    """exp and mine: opened/closed in UTC. Matched one to one on side and opening time. Percentages are price moves in the trade's direction."""
    near = pd.Timedelta(hours=2) if name == "BTC" else None; used, L, gap = set(), [], []
    ex = exp[(exp.opened >= a - pd.Timedelta(days=1)) & (exp.opened < b)]; rows = []
    for t in mine.itertuples():
        c = ex[~ex.index.isin(used) & (ex.side == t.side)]
        c = c[(c.opened - t.opened).abs() <= near] if near else c[c.opened.dt.tz_localize("UTC").dt.tz_convert(NY).dt.date == t.opened.tz_localize("UTC").tz_convert(NY).date()]
        if not len(c): rows.append((t.opened, f"- **Not in the rules:** {show(t)}, result {t.profit:+.2f} {t.currency}")); continue
        e = c.loc[(c.opened - t.opened).abs().idxmin()]; used.add(e.name)
        if e.why == "open" or pd.isna(t.closed):
            both = e.why == "open" and pd.isna(t.closed); rows.append((t.opened, f"- {'Matches, still open' if both else '**One is closed, the other is not**'}: {show(t)}")); continue
        m, r = [(z.exit / z.entry - 1) * z.side * 100 for z in (t, e)]; gap.append(m - r); late = abs((e.closed - t.closed).total_seconds()) / 3600; bar = name == "BTC" and e.why == "time" and late <= 5; bad = (abs(m - r) > .25 and not bar) or (late > 5 and name == "BTC") or (late > .5 and name == "ORB") or (name == "IBS" and late > 12)
        rows.append((t.opened, f"- {'**Different**' if bad else 'Matches'}: {show(t)}. You {m:+.2f}%, rules {r:+.2f}%" + (f"; the rules closed at {e.closed:%d %b %H:%M} UTC ({e.why})" if bad else " (time exit, one candle apart: normal)" if bar and late > .5 else "")))
    miss = ex[~ex.index.isin(used) & (ex.opened >= a)]
    rows += [(t.opened, f"- **Missed:** {show(t)}" + ("" if t.why == "open" else f", rules made {(t.exit / t.entry - 1) * t.side * 100:+.2f}%")) for t in miss.itertuples()]
    L = [x for _, x in sorted(rows, key=lambda z: z[0])]; extra = sum("Not in the rules" in x for x in L)
    L.insert(0, f"{len(mine)} of your trades, {len(gap)} compared, {len(miss)} missed, {extra} not in the rules." + (f" On average you got {np.mean(gap):+.2f}% a trade against the rules, before fees." if gap else "")); return L


def show(t): return f"{t.opened:%d %b %H:%M} UTC {'long' if t.side == 1 else 'short'} at {t.entry:,.0f}"


def my_trades(f):
    if not os.path.exists(f): return None
    t = pd.read_csv(f); need = ["strategy", "opened", "closed", "side", "entry", "exit", "profit", "currency"]; bad = [c for c in need if c not in t.columns]
    if bad: raise SystemExit(f"my_trades.csv has no column {', '.join(bad)}. It needs: {','.join(need)} (see my_trades_example.csv).")
    t["strategy"] = t.strategy.str.strip().str.upper(); t["side"] = t.side.str.strip().str.lower().map({"long": 1, "buy": 1, "short": -1, "sell": -1})
    if t.side.isna().any() or not t.strategy.isin(["BTC", "IBS", "ORB"]).all(): raise SystemExit("my_trades.csv: strategy must be BTC, IBS or ORB, and side must be long or short.")
    for c in ("opened", "closed"): t[c] = pd.to_datetime(t[c], format="ISO8601").dt.tz_localize(UK, ambiguous=True).dt.tz_convert("UTC").dt.tz_localize(None)
    return t


# ------------------------------------------------------------------ T3 and wick
def t3(asof):
    r, p1 = {}, int(pd.Timestamp(asof).timestamp()) + 86400 * 5
    for s in ("QQQ", "TLT", "GLD"):
        q = urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1={p1 - 86400 * 460}&period2={p1}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}); d = json.load(urllib.request.urlopen(q, timeout=30))["chart"]["result"][0]
        c = pd.Series(d["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(d["timestamp"], unit="s").normalize()).dropna(); m = c.groupby(c.index.to_period("M")).last(); k = asof.to_period("M"); r[s] = m[k] / m[k - 12] - 1
    return r


def wick(month):
    import wick_fade as w, engine
    def one(c):
        x = [y for y in (w.month(c, str(month - 1)), w.month(c, str(month))) if y is not None]
        if len(x) < 2: return None
        x = np.concatenate(x); x = x[x[:, 5] > 0]; b = dict(t=(x[:, 0] // 1000).astype(np.int64), o=x[:, 1], h=x[:, 2], l=x[:, 3], c=x[:, 4]); d = engine.trades({c: b}, [c], engine.FROZEN if c in w.ORIG else (1, ("pct", 4), 120, 1.0)); return d[d.t >= month.start_time.timestamp()]
    with ThreadPoolExecutor(6) as ex: g = list(ex.map(one, w.ORIG + [c for c in w.DEEP if c != "MATIC"]))
    if all(x is None for x in g): return None
    return pd.concat([x for x in g if x is not None])


# ------------------------------------------------------------------ the report
def main():
    now = pd.Timestamp.now(tz=UK).tz_localize(None); month = pd.Period(sys.argv[1], "M") if len(sys.argv) > 1 else now.to_period("M") - 1
    a, b = month.start_time, (month + 1).start_time; done = b <= now.normalize(); asof = (b if done else now.normalize()) - pd.Timedelta(days=1)
    m = minutes(min(pd.read_csv(os.path.join(LED, "orb.csv")).date.max(), str(a.date())) and (min(pd.Timestamp(pd.read_csv(os.path.join(LED, "orb.csv")).date.max()), a) - pd.Timedelta(days=45)).date(), now.date())
    first = (m.index[0] + pd.Timedelta(days=28)).date(); o = orb_trades(m, first); od = pd.DatetimeIndex(o.opened.dt.tz_convert(UK).dt.date); orb = extend("orb", pd.Series(o.pnl.values, od)); orb = orb.reindex(pd.bdate_range("2013-07-01", orb.index[-1])).fillna(0.0)
    ip, it = ibs_run(m); ibs = extend("ibs", ip[ip.index >= pd.Timestamp(first)], keep_last=False); bp, bt = btc_run(btc_bars())
    for t in (o,): t["opened"], t["closed"] = t.opened.dt.tz_convert("UTC").dt.tz_localize(None), t.closed.dt.tz_convert("UTC").dt.tz_localize(None)
    for c in ("opened", "closed"): it[c] = (pd.to_datetime(it[c]) + pd.Timedelta(hours=15, minutes=50)).dt.tz_localize(NY).dt.tz_convert("UTC").dt.tz_localize(None)
    if done and orb.index[-1] < asof - pd.Timedelta(days=5): WARN.append(f"Nasdaq prices end on {orb.index[-1].date()}, before the month end.")
    S = [("ORB E", orb, 250, False, lambda v: f"{'−' if v < 0 else ''}${abs(v):,.0f}", "1 MNQ"), ("IBS", ibs, 252, True, lambda v: f"{'−' if v < 0 else ''}£{abs(v):,.0f}", "£2,000 a trade"), ("BTC SFP+VOL", bp, 365, True, lambda v: f"{'−' if v < 0 else ''}{abs(v):.1f} R", "1 R = the risk on one trade")]
    L = [f"# Monthly check: {a:%B %Y}" + ("" if done else " (not finished yet)"), "", "| Strategy | Verdict | This month | Last 12 months | Below its best | Stop level |", "|---|---|---|---|---|---|"]; N = []
    for n, s, y, need, fm, unit in S:
        r = stop_rule(s, y, need, asof); mo = s[(s.index >= a) & (s.index <= asof)].sum(); L.append(f"| {n} ({unit}) | **{'KEEP TRADING' if r['on'] else 'STOP'}** | {fm(mo)} | {fm(r['year'])} | {fm(r['below'])} | {fm(r['limit'])} |")
        if not r["on"]: N.append(f"**{n}: stop.** Stopped since {r['since']:%d %b %Y}. Restart when " + ("its last 12 months turn positive." if need else "it has won back half the drop."))
        elif r["below"] > .6 * r["limit"] or (need and r["year"] < 0): N.append(f"{n}: keep trading, but watch it. It is {fm(r['below'])} below its best" + (" and its last 12 months are negative." if need and r["year"] < 0 else "."))
    L += ["", "These are results by the rules, not your account. " + ("ORB E stops when it is further below its best than the stop level. IBS and BTC stop only if the last 12 months are negative as well.")]; L += [""] + ["- " + x for x in N] if N else []
    L += ["", "## T3 trend (ISA)", ""]
    try: r = t3(asof if done else a - pd.Timedelta(days=1)); L += [f"For {'next month' if done else 'this month'}: " + "; ".join(f"**{'hold' if v > 0 else 'stay out of'} {k}** ({v:+.0%} over 12 months)" for k, v in r.items()) + ". A third of the money each."]
    except Exception as e: L += [f"Could not get prices ({type(e).__name__}). Use the Trend card in the app."]
    L += ["", "## Wick catcher (Binance prices, every trade, no limit on open trades)", ""]
    try:
        w = wick(month) if done else None
        L += ["The month's prices are not published yet. Run the check again in a few days." if w is None else "No trades by the rules this month." if not len(w) else f"{len(w)} trades by the rules, {w.net.mean() / 100:+.2f}% each on average, worst open loss {w.mae.min():.0f}%. In 2025–26 it averaged about 12 a month."]
    except Exception as e: L += [f"Could not check ({type(e).__name__})."]
    L += ["", "## Your real trades against the rules", ""]; T = my_trades(os.environ.get("MY_TRADES", os.path.join(HERE, "my_trades.csv")))
    if T is None: L += ["No `my_trades.csv` yet. Send Claude your exports, or copy `my_trades_example.csv` and fill it in."]
    else:
        for n, e in (("BTC", bt), ("IBS", it), ("ORB", o)):
            z = T[T.strategy == n]
            if not len(z): L += [f"**{n}:** no trades of yours in the file.", ""]; continue
            if n == "BTC": e = btc_run(os.path.join(CACHE, "phemex_4h.csv"), z.opened.min())[1]
            q = z[(z.opened >= a) & (z.opened < b)]; L += [f"**{n}:** " + (x := compare(n, e, q, max(a, z.opened.min().normalize()), b))[0], ""] + x[1:] + [""]
    ec = [d for d in pd.date_range(asof + pd.Timedelta(days=1), periods=48) if d >= min(now.normalize(), asof + pd.Timedelta(days=32)) and early_close(d.date())]
    L += ["", "## Coming up", ""] + ([f"- **{d:%a %d %b}: US market closes early.** ORB E must be flat by 12:55 New York." for d in ec] or ["- No early US closes in the next few weeks."])
    if WARN: L[1:1] = ["", "> **Check first:** " + " ".join(WARN)]
    out = "\n".join(L) + "\n"; os.makedirs(os.path.join(HERE, "reports"), exist_ok=True); f = os.path.join(HERE, "reports", f"{month}.md"); open(f, "w").write(out); print(out); print("Saved:", f)


if __name__ == "__main__": main()
