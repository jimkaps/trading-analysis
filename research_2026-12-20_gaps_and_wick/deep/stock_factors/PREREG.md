# PREREG: deep stock-factor search (written 2026-12-09 before any return in this folder was computed)

Only structural checks were run before writing this (file schemas; the OSAP `LS` column equals top-minus-bottom
port for all 212 signals, so the long leg is always the highest-numbered port; Wikipedia citations carry S&P
press-release dates). Results already known from earlier work (gaps_check g1_4, g5) are listed in the brief and
are not re-litigated here. Each test below is run once; any later change is labelled POST-HOC in RESULTS.md.

Environment note: the private venv lives at `<scratchpad>/vsf` because Windows MAX_PATH (LongPathsEnabled=0)
made `python -m venv .venv` fail inside this deep folder (ensurepip could not write). Nothing installed into the
shared user site.

## Part A. All OSAP anomaly portfolios (Chen-Zimmermann release on disk, data to 2025-12)
Data (read-only): `gaps_check/g1_4_paid_data/data/oap/` (ex_nyse_p20_me, deciles_vw, signal_doc) and FF monthly
factors (`.../data/ff/ff5m.zip`) for the market return.

Universe: every signal in the portfolio files (212 predictors; 179 have VW deciles). No signal is dropped for
performance reasons. Trials counted N = 212 signals (x 4 versions reported; adjustment uses N = 212 per version).

Versions:
- V1 `LS_ex` (primary long-short): ex_nyse_p20_me `LS` (original quantiles, stocks below NYSE 20th pct excluded).
- V2 `LS_vw`: deciles_vw `LS` (value-weighted decile 10 minus decile 1).
- V3 `LO_vw` (primary long-only): deciles_vw top decile minus market (FF Mkt-RF + RF).
- V4 `LO_vwq`: average of VW deciles 9 and 10 (quintile proxy) minus market.

Cost model (turnover proxy; no stock-level data available). Monthly one-way turnover per leg T:
rebalance period 1 month and data category Accounting -> 0.20; period 1 and 13F -> 0.25; period 1 and any other
category (Price, Trading, Event, Analyst, Options, Other) -> 0.50; period 3 -> 0.25; 6 -> 0.12; 12 -> 0.06;
36 -> 0.02; missing -> 0.50. One-way cost c per unit traded: ex-microcap EW (V1): 0.30% before 2000, 0.20%
2000-2011, 0.15% from 2012. VW (V2-V4): 0.20% / 0.10% / 0.05%. Monthly cost = legs x 2T x c, plus short borrow
0.04%/month for long-short. Long-only cost = 2T x c. Sensitivity: all costs x2.

Eras: FULL = 1963-07..2025-12 (from each signal's first month if later); E2012 = 2012-01..2025-12 (168 months);
E2019 = 2019-01..2025-12 (84 months). Statistic: net mean %/month, iid t, annualised Sharpe. Rank by net t.

Multiple testing: Harvey-Liu-Zhu hurdle t >= 3.0; Bonferroni (212 signals, 5% two-sided) t >= 3.67. Deflated
Sharpe ratio (Bailey-Lopez de Prado) for the top signal per version and era, N = 212 trials, variance of trial
Sharpes taken from the cross-section.

Signal labels (V1 and V3; V2/V4 reported):
- ROBUST: net t >= 3.0 in E2012 AND net mean > 0 in E2019 AND net mean > 0 in FULL.
- RECENT-ONLY: net t >= 3.0 in E2019 but not ROBUST.
- FAIL: otherwise (t between 2 and 3 is reported as "suggestive", never a pass).

Walk-forward (the main out-of-sample test): each January of Y = 2012..2025, score every signal by its trailing
net Sharpe over years [Y-W, Y-1] (needs >= 48 valid months; >= 10 for W = 1), take the top K, hold them equally
weighted (rebalanced monthly) through year Y. PRIMARY config: W = 10, K = 10, on V1 and on V3. Secondary (all
reported): W in {5, 10} x K in {5, 10, 20}, plus factor momentum W = 1, K = 10. Benchmark: equal weight of all
signals available that year.
Gate (primary): E2012 OOS net t >= 2.0 AND net mean > 0 at 2x costs AND E2019 OOS net mean > 0.
Hindsight comparison: top-K by in-sample E2019 net Sharpe, their E2019 mean vs the walk-forward E2019 mean (gap
reported). Split check: top-10 chosen on 2012-2018 only, held 2019-2025.

## Part B. Retail-buyable long-only factor ETFs (yfinance adjusted close, monthly, last full month 2026-11)
US vs SPY: QUAL, MTUM, USMV, VLUE, SIZE, SPHQ, SPLV, RSP, MOAT, COWZ, AVUV. Developed ex-US vs EFA: IQLT, IMTM,
EFAV, IVLU, AVDV. Global vs ACWI: ACWV. EM vs EEM: EEMV. 18 ETFs. Fees are inside ETF returns; buy-and-hold
trading cost ignored.
Eras: E2012 = 2012-01 (or first full month after inception) .. 2026-11; E2019 = 2019-01 .. 2026-11.
Metrics: mean monthly excess return over benchmark and its t; CAPM alpha and beta vs benchmark; CAGR, Sharpe,
max drawdown. Label: ROBUST if excess t >= 2 in E2012 and excess mean > 0 in E2019; RECENT-ONLY if excess t >= 2
in E2019 only; otherwise FAIL (alpha t reported separately for low-vol funds).
Factor timing: each month-end, among {QUAL, MTUM, USMV, VLUE, SIZE, SPHQ} rank trailing 12-month total return;
hold the top 1 (and, secondary, the top 2 equally) next month if its 12-month return beats SPY's, else SPY.
Cost 0.10% per full switch. Starts when all six have 12 months of history. Also the equal-weight basket of the
six (monthly rebalanced). Same label rule vs SPY (E2012 = whole available sample).

## Part C. S&P 500 additions: buy at announcement
Events: S&P 500 additions in `gaps_check/g5_index_rebalancing/data/events.csv` (Wikipedia). Announcement date:
the date of the S&P Dow Jones Indices press release cited on the same table row (yyyymmdd in the spglobal URL,
else the citation's date field), title must contain "S&P 500". Prices: g5 `prices.pkl` (yfinance, read-only).
E = effective day as in g5 (higher-volume of listed-1 and listed). A = announcement date (press releases come
after the close, so entry is the open of the first trading day after A).
Trade: buy open(A+1), sell close(E); excess over SPY on the same window; cost 24 bp round trip. Events where
A+1 > E or no dated citation are dropped and counted. t clustered by announcement date (same-day names averaged).
Reported, not tradeable: close(A) -> open(A+1) gap.
Eras: design 2007-2016, validation 2017-2026 (same split as g5), also 2012+ and 2019+.
Gate: validation net mean > 0 with t >= 2.0 AND 2019+ net mean > 0 AND net mean > 0 at 2x cost (48 bp).

## Overall verdict per item: ROBUST / RECENT-ONLY / FAIL as defined above.
