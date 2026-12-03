"""Weekly 80% rule: last week's regular-session TPO value area; the week opens outside it, then k daily
closes back inside -> trade toward the far edge from the next day's open. Exit at target / stop / Friday close.
Variants: VA 70/80%, k = 1/2, target far edge / POC / none, stop week extreme / 0.5 x VA width / none
(2 x 2 x 3 x 3 = 36 per market). Same costs and periods as mp80_grid.py.
"""
import itertools
import numpy as np
import pandas as pd
from pathlib import Path
import mp80_grid as g

OUT = Path(__file__).resolve().parent


def run(name):
    c = g.MKT[name]
    m = g.load(c["files"])
    mins = m.index.hour * 60 + m.index.minute
    rth = m[(mins >= c["s"]) & (mins < c["e"])]
    day = rth.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    p30 = rth.resample("30min").agg({"high": "max", "low": "min"}).dropna()
    wk = lambda idx: idx.tz_localize(None).to_period("W-FRI")
    day["wk"] = wk(day.index)
    p30["wk"] = wk(p30.index)
    weeks = sorted(day.wk.unique())
    rows = []
    for va, k, tg, st in itertools.product((.7, .8), (1, 2), ("far", "poc", "none"), ("extreme", "0.5w", "none")):
        for w0, w1 in zip(weeks[:-1], weeks[1:]):
            pp = p30[p30.wk == w0]
            dd = day[day.wk == w1]
            if len(pp) < 20 or len(dd) < 3:
                continue
            poc, val, vah = g.tpo(pp.high.to_numpy(), pp.low.to_numpy(), pp.high.iloc[-1] * g.BIN * 2, va)
            o = dd.open.iloc[0]
            if val < o < vah:
                continue
            side = 1 if o > vah else -1
            d = -side
            inside = ((dd.close > val) & (dd.close < vah)).to_numpy()
            e = next((i + 1 for i in range(k - 1, len(dd) - 1) if inside[i - k + 1:i + 1].all()), None)
            if e is None:
                continue
            entry = dd.open.iloc[e]
            ext = dd.high.iloc[:e].max() if side > 0 else dd.low.iloc[:e].min()
            stop = {"extreme": ext + side * c["tick"], "0.5w": (vah if side > 0 else val) + side * 0.5 * (vah - val),
                    "none": np.nan}[st]
            far = val if d < 0 else vah
            target = {"far": far, "poc": poc, "none": np.nan}[tg]
            if (st != "none" and (stop - entry) * d >= 0) or (tg != "none" and (target - entry) * d <= 0):
                continue
            xp = dd.close.iloc[-1]
            for i in range(e, len(dd)):                       # daily bars: stop first if both
                hi, lo = dd.high.iloc[i], dd.low.iloc[i]
                if st != "none" and ((d > 0 and lo <= stop) or (d < 0 and hi >= stop)):
                    xp = stop if not (i > e and ((d > 0 and dd.open.iloc[i] < stop) or (d < 0 and dd.open.iloc[i] > stop))) else dd.open.iloc[i]
                    break
                if tg != "none" and ((d > 0 and hi >= target) or (d < 0 and lo <= target)):
                    xp = target
                    break
            rows.append(dict(mkt=name, va=va, k=k, tgt=tg, stop=st, year=w1.start_time.year,
                             pts=d * (xp - entry) - c["cost"]))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    t = pd.concat([run(k) for k in g.MKT if all((g.D / f).exists() for f in g.MKT[k]["files"])])
    t["per"] = np.where(t.year < 2020, "A", np.where(t.year < 2023, "B", "C"))
    s = t.groupby(["mkt", "va", "k", "tgt", "stop", "per"]).pts.agg(["count", "mean", "std"]).reset_index()
    s["t"] = s["mean"] / s["std"] * np.sqrt(s["count"])
    w = s.pivot_table(index=["mkt", "va", "k", "tgt", "stop"], columns="per", values=["count", "mean", "t"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w.to_csv(OUT / "mp80_weekly_results.csv", float_format="%.3f")
    pd.set_option("display.width", 250)
    print(w.sort_values("t_A", ascending=False).round(2).head(15).to_string())
    print("\nvariants with t > 2 in A:", (w.t_A > 2).sum(), "of", len(w), "; of those positive in C:",
          ((w.t_A > 2) & (w.mean_C > 0)).sum())
