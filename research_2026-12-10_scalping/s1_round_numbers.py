"""S1. Round-number scalps (Osler 2003/2005: take-profit orders cluster AT round numbers -> bounces;
stop orders cluster just BEYOND them -> moves speed up once crossed).

Rules fixed before running:
  Event: first touch of a level in the session, approached from the session-open side.
    NQ: levels every 100 index points, regular hours 09:30-15:30 New York, exit by 15:59.
    BTC: levels every $1,000, session = UTC day, exit after the hold limit (may cross midnight).
  Fade:     limit order AT the level (filled only if price trades 1 tick through), stop S beyond,
            target T back, max hold 60 min.
  Breakout: stop order at level + 0.02 ADR in the direction of approach, within 30 min of the touch,
            stop S back, target T on, max hold 60 min.
  S, T in {0.05, 0.10, 0.20} x ADR(14 prior days).  9 settings x 2 trade types.
  Luck control: the SAME rules on levels offset by 37 and 63 (NQ) / $370 and $630 (BTC) from the round
  numbers. A real round-number effect must beat these.
Costs: NQ 1.62 points a round trip (MNQ); BTC 0.10% round trip (taker).
Usage: python s1_round_numbers.py nq|btc
"""
import sys
import numpy as np
import pandas as pd
from numba import njit
from lib import load_ny, run_trade, stats, NQ_COST_PTS, BTC_COST, DATA

MKT = sys.argv[1] if len(sys.argv) > 1 else "nq"


@njit(cache=True)
def events(hi, lo, op, sess, can_enter, spacing, offset):
    """Return arrays (bar, level, dir) of first touches; dir +1 = approached from below."""
    n = len(hi)
    out_i = np.empty(n, np.int64); out_l = np.empty(n); out_d = np.empty(n, np.int64)
    k = 0
    s_open = op[0]; s_hi = -1e18; s_lo = 1e18; cur = -1
    for j in range(n):
        if sess[j] != cur:
            cur = sess[j]; s_open = op[j]; s_hi = op[j]; s_lo = op[j]
        if can_enter[j]:
            # levels crossed upward for the first time this session, above the session open
            L = np.ceil((max(s_hi, s_open) - offset) / spacing) * spacing + offset
            if L == max(s_hi, s_open):
                L += spacing
            if hi[j] >= L and L > s_open:
                out_i[k] = j; out_l[k] = L; out_d[k] = 1; k += 1
            L2 = np.floor((min(s_lo, s_open) - offset) / spacing) * spacing + offset
            if L2 == min(s_lo, s_open):
                L2 -= spacing
            if lo[j] <= L2 and L2 < s_open:
                out_i[k] = j; out_l[k] = L2; out_d[k] = -1; k += 1
        s_hi = max(s_hi, hi[j]); s_lo = min(s_lo, lo[j])
    return out_i[:k], out_l[:k], out_d[:k]


def main():
    if MKT == "nq":
        d = load_ny("nq_1m_2016.parquet")
        d = d[(d.index >= "2016-12-01")]
        t = d.index.hour * 60 + d.index.minute
        d = d[(t >= 570) & (t < 960)]
        t = d.index.hour * 60 + d.index.minute
        day = d.index.normalize().tz_localize(None)
        sess = pd.factorize(day)[0]
        can = np.asarray((t >= 570) & (t <= 930))
        last_bar = pd.Series(np.arange(len(d))).groupby(sess).transform("max").values
        spacing, offsets, tick = 100.0, [0.0, 37.0, 63.0], 0.25
        hold = 60
    else:
        d = pd.read_parquet(DATA + "btc_1m_binance.parquet")
        d = d[d.index >= "2017-12-01"]
        day = d.index.normalize().tz_localize(None)
        sess = pd.factorize(day)[0]
        can = np.ones(len(d), bool)
        last_bar = np.minimum(np.arange(len(d)) + 200, len(d) - 1)
        spacing, offsets, tick = 1000.0, [0.0, 370.0, 630.0], 1.0
        hold = 60
    daily = d.groupby(day).agg(h=("high", "max"), l=("low", "min"))
    adr = (daily.h - daily.l).rolling(14).mean().shift(1)
    adr_bar = adr.reindex(day).values
    hi, lo, op, cl = (d[c].values.astype(np.float64) for c in ("high", "low", "open", "close"))
    rows, trades = [], {}
    for off in offsets:
        ei, el, ed = events(hi, lo, op, sess.astype(np.int64), can, spacing, off)
        ok = ~np.isnan(adr_bar[ei])
        ei, el, ed = ei[ok], el[ok], ed[ok]
        for S in (0.05, 0.10, 0.20):
            for T in (0.05, 0.10, 0.20):
                for kind in ("fade", "break"):
                    pnl, dts = [], []
                    for i, L, dr in zip(ei, el, ed):
                        a = adr_bar[i]
                        end_cap = min(last_bar[i], i + hold)
                        if kind == "fade":
                            # need a trade-through by one tick to be filled at the level
                            if dr == 1 and hi[i] < L + tick:
                                continue
                            if dr == -1 and lo[i] > L - tick:
                                continue
                            side = -dr
                            entry = L
                            j0 = i
                        else:
                            side = dr
                            entry = L + dr * 0.02 * a
                            j0 = -1
                            for j in range(i, min(i + 30, last_bar[i]) + 1):
                                if (dr == 1 and hi[j] >= entry) or (dr == -1 and lo[j] <= entry):
                                    j0 = j
                                    break
                            if j0 < 0:
                                continue
                            if dr == 1 and op[j0] > entry:
                                entry = op[j0]
                            if dr == -1 and op[j0] < entry:
                                entry = op[j0]
                            end_cap = min(last_bar[i], j0 + hold)
                        stop = entry - side * S * a
                        tgt = entry + side * T * a
                        px, jx, why = run_trade(hi, lo, op, cl, j0, entry, side, stop, tgt, end_cap)
                        g = side * (px - entry)
                        if MKT == "nq":
                            pnl.append(g - NQ_COST_PTS)
                        else:
                            pnl.append(100 * (g / entry - BTC_COST))
                        dts.append(d.index[i])
                    r = stats(pnl, pd.DatetimeIndex(dts).tz_localize(None), f"off{off:g} {kind} S{S} T{T}")
                    r.update(offset=off, kind=kind, S=S, T=T)
                    rows.append(r)
                    trades[(off, kind, S, T)] = (np.array(pnl), pd.DatetimeIndex(dts).tz_localize(None))
    res = pd.DataFrame(rows)
    unit = "points/trade (net)" if MKT == "nq" else "%/trade (net)"
    pd.set_option("display.width", 220)
    print(f"S1 round numbers, {MKT}, {unit}; A = to 2021, B = 2022-26")
    cols = ["kind", "S", "T", "offset", "n_A", "avg_A", "t_A", "n_B", "avg_B", "t_B", "years_pos"]
    print(res[cols].sort_values(["kind", "S", "T", "offset"]).round(3).to_string(index=False))
    # round minus average of the two control level sets, per setting
    piv = res.pivot_table(index=["kind", "S", "T"], columns="offset", values=["avg_A", "avg_B"], dropna=False)
    for p in ("avg_A", "avg_B"):
        piv[(p, "edge")] = piv[(p, 0.0)] - (piv[(p, offsets[1])] + piv[(p, offsets[2])]) / 2
    print("\nRound-number edge over control levels (round - mean of controls):")
    print(piv[[("avg_A", "edge"), ("avg_B", "edge")]].round(3).to_string())
    res.to_csv(f"s1_round_{MKT}_results.csv", index=False)


if __name__ == "__main__":
    main()
