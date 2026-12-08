"""The remaining suggestions: individual stocks, FX, other commodities, selling options/volatility (6 Dec 2026).

Rules fixed before running, no tuning. Daily Yahoo data, decide at the close, trade at the same close
(monthly/weekly rules, so the one-bar timing matters little). Weights are exposure per GBP 1 of account,
held from close t to close t+1. Costs per round trip of turnover: index/sector ETF CFDs 0.02%, single-stock
CFDs 0.10%, FX majors 0.01%, commodity CFDs 0.05%, SVXY 0.05%. Financing per calendar night: longs T-bill
+ 2.5%, shorts 2.5% (FX: 2.5% either way; the interest-rate carry is NOT included, no rate data).
0.5% FX on each asset's monthly P&L. Per GBP 10k, 1x total exposure, not compounded.

  S1 sector momentum: 9 SPDR sector ETFs, hold the 3 with the best 12-1 month return, monthly.
  S2 sector reversal: buy the 2 sectors with the worst 5-day return, hold a week (rebalance Fridays).
  S3 stock momentum: ~50 large US stocks with data since 2005, top 5 by 12-1 month return, monthly.
  S4 stock reversal: the 5 worst 5-day performers, hold a week.
     S3/S4 have survivorship bias (today's list), so they are judged against the equal-weight list.
  F1 FX trend: 7 majors vs USD, long/short each by the sign of its 12-month return, monthly.
  F2 FX reversal: long the 2 weakest and short the 2 strongest over 5 days, hold a week.
  C1 commodity trend: USO, UNG, DBA, DBB, SLV, GLD, long/short by the sign of 12-month return, monthly.
     Benchmark: all six held long.
  V1 short volatility: hold SVXY (ProShares short VIX futures) always; V2 only while VIX/VIX3M < 0.95.
  V3 put writing: CBOE PUT index (cash-secured S&P 500 put selling) vs SPY total return, no costs.

Usage: python remaining_ideas.py DATA_DIR
"""
import sys
import numpy as np
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "data"
ACC = 10_000.0


def adj(t):
    f = t.replace("^", "").replace("=X", "_X")
    d = pd.read_csv(f"{D}/{f}.csv", index_col=0, parse_dates=True)
    return d["Adj Close"].where(d["Adj Close"] > 0)


idx = adj("SPY").index
idx = idx[idx >= "1999-01-01"]
irx = (pd.read_csv(f"{D}/IRX.csv", index_col=0, parse_dates=True)["Close"] / 100).reindex(idx).ffill().fillna(0)
FIN_L = irx + 0.025
gapd = pd.Series(idx, index=idx).diff().dt.days.shift(-1).fillna(1)


def run(W, P, cost_rt, short_fin=0.025, long_fin=None):
    """W: weights (index x assets), P: prices. Returns daily net P&L per GBP 1 of account."""
    W = W.reindex(idx).fillna(0.0); P = P.reindex(idx).ffill()
    r = (P.shift(-1) / P - 1).fillna(0.0).clip(-0.5, 0.5)
    gross = W * r
    lf = FIN_L if long_fin is None else pd.Series(long_fin, index=idx)
    fin = W.clip(lower=0).mul(lf * gapd / 365, axis=0) + (-W.clip(upper=0)).mul(short_fin * gapd / 365, axis=0)
    turn = W.diff().abs().fillna(W.abs())
    cost = turn * (cost_rt / 2)
    fx = gross.groupby(idx.to_period("M")).transform("sum").abs()
    first = ~pd.Series(idx.to_period("M"), index=idx).duplicated(keep="last")
    fxfee = fx.mul(first.astype(float), axis=0) * 0.005
    pnl = (gross - fin - cost).shift(1).fillna(0.0) - fxfee
    return pnl.sum(axis=1)


def month_end_mask():
    s = pd.Series(idx, index=idx)
    return s.groupby(idx.to_period("M")).transform("max") == s


def friday_mask():
    s = pd.Series(idx, index=idx)
    return s.groupby(idx.to_period("W-FRI")).transform("max") == s


ME, FR = month_end_mask(), friday_mask()


def hold_from(mask, Wsig):
    """Set weights on rebalance days, carry them forward."""
    return Wsig.where(mask, np.nan).ffill().fillna(0.0)


def topk(score, k, mask, sign=1.0):
    rk = score.rank(axis=1, ascending=False, method="first")
    valid = score.notna().sum(axis=1) >= k
    W = (rk <= k).astype(float).div(k).mul(sign).where(valid, 0.0)
    return hold_from(mask, W.where(score.notna().any(axis=1), 0.0))


def mom_12_1(P):
    return P.shift(21) / P.shift(252) - 1


def stats(pnl, lo, hi):
    p = pnl.loc[lo:hi] * ACC
    p = p[p.index >= p.ne(0).idxmax()] if p.ne(0).any() else p
    yrs = (p.index[-1] - p.index[0]).days / 365.25
    eq = p.cumsum(); dd = (eq - eq.cummax()).min()
    y = p.groupby(p.index.year).sum()
    return dict(gbp_yr=round(p.sum() / yrs), worst_dd=round(dd), score=round(p.sum() / yrs / -dd * 1000) if dd < 0 else np.nan,
                sharpe=round(p.mean() / p.std() * np.sqrt(252), 2), years_up=f"{(y > 0).sum()}/{len(y)}",
                worst_year=round(y.min()))


def table(items, periods):
    rows = []
    for name, pnl in items:
        for lo, hi, lab in periods:
            rows.append(dict(strategy=name, period=lab, **stats(pnl, lo, hi)))
    return pd.DataFrame(rows).to_string(index=False)


# ---- sectors ---------------------------------------------------------------------------
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
PS = pd.DataFrame({t: adj(t) for t in SECT}).reindex(idx)
S1 = run(topk(mom_12_1(PS), 3, ME), PS, 0.0002)
S2 = run(topk(-(PS / PS.shift(5) - 1), 2, FR), PS, 0.0002)
SEW = run(hold_from(ME, pd.DataFrame(1 / 9, index=idx, columns=SECT)), PS, 0.0002)

# ---- single stocks ----------------------------------------------------------------------
STK = ["AAPL", "MSFT", "AMZN", "GOOGL", "NVDA", "INTC", "CSCO", "ORCL", "QCOM", "ADBE", "AMGN", "COST", "PEP",
       "TXN", "CMCSA", "SBUX", "GILD", "AMAT", "MU", "BKNG", "ISRG", "INTU", "ADP", "MDLZ", "KLAC", "LRCX", "ADI",
       "EBAY", "JPM", "XOM", "JNJ", "PG", "WMT", "KO", "PFE", "MRK", "CVX", "BAC", "WFC", "T", "VZ", "HD", "DIS",
       "MCD", "IBM", "GE", "C", "BA", "MMM", "CAT", "HON", "UNH"]
PK = pd.DataFrame({t: adj(t) for t in STK}).reindex(idx)
PK = PK.loc[:, PK.loc["2005-01-03":"2005-01-31"].notna().any()]
S3 = run(topk(mom_12_1(PK), 5, ME), PK, 0.0010)
S4 = run(topk(-(PK / PK.shift(5) - 1), 5, FR), PK, 0.0010)
KEW = run(hold_from(ME, PK.notna().astype(float).div(PK.notna().sum(axis=1), axis=0)), PK, 0.0010)

# ---- FX ---------------------------------------------------------------------------------
FXP = pd.DataFrame({"EUR": adj("EURUSD=X"), "GBP": adj("GBPUSD=X"), "AUD": adj("AUDUSD=X"), "NZD": adj("NZDUSD=X"),
                    "JPY": 1 / adj("JPY=X"), "CAD": 1 / adj("CAD=X"), "CHF": 1 / adj("CHF=X")}).reindex(idx).ffill()
sig = np.sign(FXP / FXP.shift(252) - 1)
F1 = run(hold_from(ME, sig.div(7)), FXP, 0.0001, short_fin=0.025, long_fin=0.025)
r5 = FXP / FXP.shift(5) - 1
F2W = topk(-r5, 2, FR) * 0.5 + topk(r5, 2, FR, sign=-1.0) * 0.5
F2 = run(F2W, FXP, 0.0001, short_fin=0.025, long_fin=0.025)

# ---- commodities ------------------------------------------------------------------------
COM = ["USO", "UNG", "DBA", "DBB", "SLV", "GLD"]
PC = pd.DataFrame({t: adj(t) for t in COM}).reindex(idx)
csig = np.sign(PC / PC.shift(252) - 1)
C1 = run(hold_from(ME, csig.div(6)), PC, 0.0005)
CEW = run(hold_from(ME, PC.notna().astype(float).div(6)), PC, 0.0005)

# ---- volatility -------------------------------------------------------------------------
SV = pd.DataFrame({"SVXY": adj("SVXY")}).reindex(idx)
vix = pd.read_csv(f"{D}/VIX.csv", index_col=0, parse_dates=True)["Close"].reindex(idx)
vix3 = pd.read_csv(f"{D}/VIX3M.csv", index_col=0, parse_dates=True)["Close"].reindex(idx)
V1 = run(pd.DataFrame({"SVXY": SV.SVXY.notna().astype(float)}), SV, 0.0005)
V2 = run(pd.DataFrame({"SVXY": ((vix / vix3 < 0.95) & SV.SVXY.notna()).astype(float)}), SV, 0.0005)
putd = pd.read_csv(f"{D}/PUT.csv", index_col=0, parse_dates=True)["Close"]
PP = pd.DataFrame({"PUT": putd, "SPY": adj("SPY")}).reindex(idx)
V3 = run(pd.DataFrame({"PUT": PP.PUT.notna().astype(float)}), PP[["PUT"]], 0.0, long_fin=0.0)
V3s = run(pd.DataFrame({"SPY": 1.0}, index=idx), PP[["SPY"]], 0.0, long_fin=0.0)

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    P1 = [("2000-01-01", "2012-12-31", "2000-12"), ("2013-01-01", "2026-12-31", "2013-26")]
    print("# Per GBP 10k, 1x exposure, Trading 212 CFD costs. score = GBP a year per GBP 1,000 of worst drawdown\n")
    print("## Sectors (no survivorship bias)")
    print(table([("S1 sector momentum top 3", S1), ("S2 sector reversal worst 2, weekly", S2),
                 ("   all 9 sectors equal weight", SEW)], P1))
    P2 = [("2006-01-01", "2015-12-31", "2006-15"), ("2016-01-01", "2026-12-31", "2016-26")]
    print(f"\n## Single stocks ({PK.shape[1]} names alive since 2005; survivorship-biased, compare with equal weight)")
    print(table([("S3 stock momentum top 5", S3), ("S4 stock reversal worst 5, weekly", S4),
                 ("   equal weight all names", KEW)], P2))
    P3 = [("2005-01-01", "2014-12-31", "2005-14"), ("2015-01-01", "2026-12-31", "2015-26")]
    print("\n## FX majors vs USD (carry not included)")
    print(table([("F1 FX trend 12-month", F1), ("F2 FX reversal weekly", F2)], P3))
    P4 = [("2008-01-01", "2016-12-31", "2008-16"), ("2017-01-01", "2026-12-31", "2017-26")]
    print("\n## Commodities (ETFs, so roll costs are included)")
    print(table([("C1 commodity trend 12-month", C1), ("   all six long", CEW)], P4))
    P5 = [("2012-01-01", "2018-12-31", "2012-18"), ("2019-01-01", "2026-12-31", "2019-26")]
    print("\n## Volatility selling")
    print(table([("V1 SVXY always", V1), ("V2 SVXY while VIX/VIX3M < 0.95", V2)], P5))
    print("V1 worst day GBP per 10k:", round(V1.min() * ACC), "on", V1.idxmin().date(),
          "| V2 worst day:", round(V2.min() * ACC), "on", V2.idxmin().date())
    P6 = [("1999-01-01", "2012-12-31", "1999-12"), ("2013-01-01", "2026-12-31", "2013-26")]
    print(table([("V3 put writing (CBOE PUT index)", V3), ("   SPY buy & hold", V3s)], P6))
