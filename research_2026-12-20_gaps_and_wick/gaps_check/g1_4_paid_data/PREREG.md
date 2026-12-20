# Pre-registration: free-proxy tests for paid-data gaps 1, 2 and 4 (2026-12-08)

Written before any return was computed. At this point only file formats and column names had been looked at.
Prior knowledge (disclosed): the published papers behind every test below are known to the author (Koijen et al.
2018 "Carry"; McLean-Pontiff 2016; Chen-Zimmermann 2022; Baltussen et al. 2021; Cboe benchmark-index studies).
So the "validation" windows are unseen by this code but not unseen by the literature. Treat a pass as "survived",
not as a discovery. Gap 3 (NQ/ES order flow) has no free test: the NQ file has no volume and free tick data does not
exist. It is priced only.

Common rules: one run per test; no parameter changes after seeing results; any code fix after the run is disclosed.
Sharpe annualised; t = mean / (sd / sqrt(n)) on the native return frequency.

## T1. Single-stock anomalies (gap 1) — Open Source Asset Pricing (Chen-Zimmermann), release 2026.10
Data: free CRSP/Compustat/IBES-based long-short portfolio returns (survivorship-free, includes delisted names),
monthly to 2025-12. Downloaded with the `openassetpricing` package (no account).

- Signals (fixed list): PEAD = EarningsSurprise, EarnSupBig, AnnouncementReturn; analyst = AnalystRevision, REV6;
  ShortInterest; value = BM, EP; quality = GP, OperProf; reference = Mom12m. Insider buying is not in the dataset:
  "not testable for free here".
- Portfolios: primary = `ex_nyse_p20_me` (original construction, stocks above the NYSE 20th size percentile, i.e.
  no microcaps). Reported: `deciles_vw` (value-weighted deciles).
- Windows: design = start .. 2011-12; validation = 2012-01 .. 2025-12. Reported: 2018-01 .. 2025-12.
- Costs (monthly haircut on the long-short return): fast signals (PEAD, analyst, ShortInterest, Mom12m) 0.30%/month;
  slow (BM, EP, GP, OperProf) 0.10%/month. Sensitivity: double. Long-only version = long leg minus the market
  (Fama-French Mkt), haircut half of the above.
- Gate per signal (long-short, primary portfolios, base cost, validation): mean > 0, t >= 2.0 and validation mean
  >= 50% of design mean. 11 signals are tested, so a Bonferroni t of about 2.8 is also reported.
- Gap-1 verdict "paid stock data is promising" if at least one PEAD/analyst/short-interest signal passes the gate AND
  its long-only version has validation t >= 2.0 net. Otherwise "the free CRSP-grade evidence says the effects are
  gone or too small after costs; paying for Sharadar/Norgate is unlikely to change that".

## T2. Option strategy benchmarks (gap 2) — Cboe strategy indices (free CSVs)
Indices: PUT, BXM, CNDR, BFLY, WPUT (2006+), PPUT, CLL (2008+), BXMD. Equity benchmark and T-bill: Fama-French daily
Mkt and RF. Monthly (month-end) returns.

- Cost haircut per option leg per trade = h x SPX notional, h = 0.01% base (about $0.60 at SPX 6000), 0.02% double.
  Annual drag: PUT, BXM, BXMD, PPUT 12h; CLL 24h; WPUT 52h; BFLY and CNDR 4 legs x 12 / 0.5 = 96h (the index holds
  T-bills worth about ten times the max loss, about half the SPX notional).
- Measures: excess return over RF, Sharpe, CAPM alpha and beta on Mkt-RF (monthly OLS).
- Windows: design = index start .. 2011-12; validation = 2012-01 .. 2026-11.
- Gate per index: validation net alpha t >= 2.0 and >= 50% of design alpha. Also reported: Sharpe vs Mkt Sharpe.
- These are monthly SPX strategies held to expiry. 0DTE and earnings straddles are not testable for free.

## T2b. Dealer gamma (gap 2) — SqueezeMetrics GEX (free CSV) + intraday momentum
Claim tested (Baltussen et al. 2021): when dealers are short gamma, the last half hour follows the day's move.
Data: SqueezeMetrics `DIX.csv` (daily GEX from 2011-05), HistData SPXUSD 1-minute bars 2012-2025 (CFD proxy).

- Day d: r_day = SPX from previous day 16:00 ET to 15:30 ET; r_last = 15:30 to 16:00 ET. Trade sign(r_day) for the
  last 30 minutes.
- Low gamma day: GEX of day d-1 is below the 20th percentile of the previous 252 GEX values (known before the open).
- Cost: 1.0 bp per round trip (ES: 1 tick + fees), double 2.0 bp.
- Windows: design 2012-2018, validation 2019-2025.
- Gate: on low-gamma validation days the net mean > 0 with t >= 2.0, >= 50% of design, and low-gamma mean minus
  other-day mean > 0.

## T3. Commodity curve carry (gap 4) — pysystemtrade free futures data (already on disk)
Data: `pst_data/repo` (pysystemtrade commit bbf5cf8, to 2024-03-28) multiple prices (PRICE and CARRY contract) and
back-adjusted prices; the 31 commodities of the trend study (Ags 20, Metals 5, Energy 6); same cost model, roll
costs, vol estimate (60-day) and timing as `trend_futures.py`. Fresh window: `pst_data/updated` (to 2025-09) for the
12 commodities present there.

- Carry per day: (P_carry - P_price) / P_price / (T_price - T_carry), T = contract year + month/12. Positive =
  backwardation (a long position earns roll yield). Signal = 63-day mean (at least 40 values).
- Primary (XS): at each month end rank markets that are live (>= 250 days) and have a signal; long the top third,
  short the bottom third, weights inverse 60-day vol, each leg scaled to equal total risk weight. Decided at the
  month-end close, traded next close, earns from the day after (as in the trend code).
- Secondary (TS, reported): sign(signal) x group-equal share / vol, monthly.
- Portfolio scaled to 10% vol on design.
- Windows: design 1988-01 .. 2006-12; validation 2007-01 .. 2024-03; post-2012 part 2013-01 .. 2024-03;
  fresh 2024-04 .. 2025-09 (reported only, 18 months, 12 markets).
- Gates (primary, all needed): validation Sharpe >= 0.40; t >= 2.0; >= half design Sharpe; double-cost validation
  Sharpe >= 0.30; 2013-2024 Sharpe >= 0.30.
- Reported: correlation with long-only commodities and with 12-month momentum; per-group Sharpe; 252-day signal.
