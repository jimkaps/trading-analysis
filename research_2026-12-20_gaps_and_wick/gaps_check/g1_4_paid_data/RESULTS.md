# Paid-data gaps 1-4: what it would take, free-proxy tests, pay / don't pay (2026-12-08)

Rules for these tests are in `PREREG.md` (SHA-256 in `PREREG_sha256.txt`, checked OK after the runs). Each test was
run once. Code is in `code/`, outputs in `out/` (`*_log.txt` is the console output of each run). Nothing was bought,
signed up for or traded. Prices come from public pricing pages, checked 2026-12-08. Where a vendor shows no price
without an account, this file says so.

## Ranking by expected value

| Rank | Gap | Free-proxy result | Pay? |
|---|---|---|---|
| 1 | 4 Commodity curve carry | **PASS** 5/5 gates (cross-sectional carry, net of costs). Fragile: other variants fail | **No.** The free data was enough to test it. The obstacles are capital and fragility, not data. Optional: Norgate Futures **$270/yr** as a second source and for data after Sep 2025 |
| 2 | 1 Single stocks | FAIL: PEAD, analyst revisions and short interest are gone after 2012 net of costs (CRSP-grade, survivorship-free) | **No.** If you want it anyway: Sharadar Bundle **$499/yr** (personal licence, full history, delisted names, insiders) |
| 3 | 2 Options | FAIL: 8 Cboe strategy indices show no alpha after 2012. Dealer-gamma momentum FAIL | **No** for monthly SPX. 0DTE and earnings straddles cannot be tested for free, and the published evidence is poor after costs. Cheapest serious option: ORATS (EOD history from 2007) |
| 4 | 3 NQ/ES order flow | Not testable for free | **No.** Databento Standard **$179/mo**, or pay-as-you-go plus $125 free credit (needs the sign-up you declined). Sierra Chart **$36-56/mo** has CME tick data with bid/ask from 2011, but it cannot be exported |

---------------------------------------------------------------------------------------------------
## Gap 1: single stocks done properly

### Data options
| Source | Cost | Delisted names | Fundamentals / events | Notes |
|---|---|---|---|---|
| Sharadar (direct, sharadar.com/subscribe) | Bundle $29/mo (5 yr) to $69/mo or **$499/yr (full history)**. Prices only $9-39/mo; Fundamentals $19-39/mo; Investors (insiders + 13F) $19-39/mo | Yes (QuantRocket: "includes active and delisted tickers") | Point-in-time fundamentals, insiders, institutional holdings, corporate events. **No** analyst estimates and **no** short interest | Personal-use licence. Best value for PEAD from reported EPS, value/quality and insiders |
| Norgate US stocks | Platinum $630/yr (from 1990), Diamond $787.50/yr (from 1950) | Yes (Platinum and Diamond) | Current fundamentals only; historical index membership | Clean prices with survivorship handled; not enough for fundamentals or PEAD |
| EODHD | £59.99/mo (fundamentals + insider) to £99.99/mo all-in | Not stated on the pricing page | Fundamentals from 1985 for major US companies | Survivorship handling unclear: check before buying |
| Polygon/Massive | Stocks $29-199/mo | Unclear | Limited | Better for intraday than for factor research |
| Free: SEC EDGAR Form 4 data sets (2006+), FINRA short interest, Yahoo prices | $0 | **No** for prices | Insider and short-interest raw data are free | Free prices carry survivorship bias, so a single-stock test on them is not honest. **Free CRSP-grade proxy used below** |

Analyst-revision data (I/B/E/S, Zacks) is institutional-priced and not available at retail prices.

### Evidence
McLean-Pontiff (2016): anomaly returns are 26% lower out of sample and 58% lower after publication. Chen-Velikov
(JFQA 2023): net of trading costs and after publication, the average anomaly earns about **4 bp/month**. Martineau
(2022, Critical Finance Review): PEAD has disappeared, first in large caps. Value had a lost decade after 2010.

### Free-proxy test T1: Open Source Asset Pricing (Chen-Zimmermann, release 2026.10, CRSP/Compustat/IBES, to Dec 2025)
Primary set: original long-short construction, excluding stocks below the NYSE 20th size percentile. Costs:
0.30%/month for fast signals, 0.10%/month for slow ones. Design = up to 2011; validation = 2012-2025 (168 months).

| Signal | Design gross %/mo | Validation gross | **Validation net** | t net | 2018-25 net | Long leg minus market, t |
|---|---|---|---|---|---|---|
| EarningsSurprise (SUE) | 0.48 | 0.03 | **-0.27** | -1.89 | -0.20 | -1.66 |
| EarnSupBig | 0.15 | 0.18 | -0.12 | -0.52 | 0.19 | -1.87 |
| AnnouncementReturn (PEAD) | 0.83 | 0.20 | -0.10 | -0.82 | -0.09 | -1.80 |
| AnalystRevision | 0.72 | 0.16 | -0.14 | -1.24 | -0.21 | -1.51 |
| REV6 | 0.51 | 0.49 | 0.19 | 0.90 | 0.30 | -0.44 |
| ShortInterest | 0.59 | 0.24 | -0.06 | -0.19 | -0.26 | -1.65 |
| Mom12m (reference) | 1.03 | 0.74 | 0.44 | 1.07 | 0.59 | -0.24 |
| BM (value) | 0.66 | 0.17 | 0.07 | 0.21 | 0.32 | -0.15 |
| EP (value) | 0.38 | 0.18 | 0.08 | 0.33 | 0.13 | -0.41 |
| **GP (gross profitability)** | 0.34 | 0.80 | **0.70** | **2.89** | 0.91 | **0.95** |
| OperProf | 0.36 | 0.23 | 0.13 | 0.52 | 0.04 | -1.19 |

**Verdict: NOT PROMISING.** No PEAD, analyst or short-interest signal survives. Their gross validation returns are
0.03-0.24%/month, below any realistic cost. Only GP passes (t 2.89, also above the Bonferroni level of 2.8). Its
long-only version is not significant (t 0.95), so the gain sits in the short leg (unprofitable firms), which a
retail account cannot short cheaply. Value-weighted deciles (in `out/t1_results.csv`) tell the same story.
Insider buying is not in the dataset, so it is untested.

**Recommendation: don't pay.** The survivorship-free evidence already exists for free and is negative. Sharadar
would let you rebuild the same portfolios with a retail-sized, long-only twist, but the free data suggests the
payoff is near zero. The only survivor (quality/GP) is available long-only through a quality ETF without any data
purchase. The one untested idea worth $499/yr of Sharadar is insider buying in liquid stocks, and the prior for it
after costs is weak.

---------------------------------------------------------------------------------------------------
## Gap 2: options

### Data options
| Source | Cost | Coverage |
|---|---|---|
| ORATS | Delayed API $199/mo (individual). An older page lists a one-time EOD history from 2007 for $399 plus $399/yr (may be outdated) | EOD snapshots 14 minutes before the close for about 6,000 symbols from 2007; 1-minute data from Aug 2020 (needed for 0DTE) |
| Cboe DataShop | Quote-based, per dataset. SPX bid/ask needs a Cboe index licence from $1,000/month | EOD with calculations from 2012; 15:45 snapshot |
| OptionsDX | Prices not shown on the landing page (store only) | SPX full chains; intraday SPX/SPY/VIX |
| historicaloptiondata.com, iVolatility | Pay per use (free account needed) | SPX from 1990 (HOD); EOD from 2005 (iVol) |
| EODHD options add-on | £29.99/mo | 6,000 US stocks; history depth not stated |
| **Free** | Cboe strategy index CSVs (cdn.cboe.com), SqueezeMetrics DIX/GEX CSV | Used below |

### Evidence
The variance risk premium is real but mostly pays as equity beta. Put-write and buy-write indices have trailed the
S&P 500 since 2012. 0DTE: retail traders lost money on average in 2022-23 (Beckmeyer-Branger-Gayda 2023).
Dim-Eraker-Vilkov (2024) find no evidence that 0DTE dealer gamma destabilises the index. Earnings straddles
(Gao-Xing-Zhang, JFQA 2018) earn positive returns before costs when implied vol is cheap, but single-stock option
spreads around earnings are wide. Dealer gamma and intraday momentum: Baltussen et al. (JFE 2021).

### Free-proxy test T2: Cboe strategy indices (monthly; equity = Fama-French market; cost haircut per leg 0.01% of SPX notional, about 1%/yr for 4-leg condors)
| Index | Design alpha/yr (t) | **Validation 2012-Sep 2026 alpha/yr (t)** | Beta | Validation Sharpe | Gate |
|---|---|---|---|---|---|
| PUT (from 2007 in the free file) | +9.8% (1.30) | -0.4% (-0.32) | 0.52 | 0.75 | FAIL |
| BXM (from 2002) | +0.6% (0.32) | -1.3% (-1.02) | 0.55 | 0.65 | FAIL |
| BXMD | +2.5% (2.81) | -0.9% (-0.91) | 0.72 | 0.79 | FAIL |
| PPUT | -1.5% (-1.30) | -0.2% (-0.13) | 0.74 | 0.84 | FAIL |
| CLL (from 2008) | -8.6% (-1.19) | +0.1% (0.03) | 0.63 | 0.80 | FAIL |
| WPUT (weekly) | +2.2% (0.79) | **-4.0% (-3.11)** | 0.51 | 0.31 | FAIL |
| BFLY (iron butterfly) | +2.5% (1.21) | -4.9% (-1.70) | -0.02 | -0.48 | FAIL |
| CNDR (iron condor) | +2.3% (1.75) | -2.2% (-1.35) | 0.03 | -0.29 | FAIL |
| Market (FF) | | | 1.00 | 0.93 | |

Without costs the picture is the same: BFLY and CNDR lose before costs after 2012. The defined-risk premium-selling
structures (condor, butterfly) went from small positive to negative. Put writing became low-beta equity with zero
alpha.

### Free-proxy test T2b: dealer gamma (SqueezeMetrics GEX) and last-half-hour momentum (HistData SPXUSD 1-min)
Trade the sign of the day's return (previous 16:00 to 15:30) from 15:30 to 16:00, only when the previous day's GEX is
in the bottom 20% of its past year. Cost 1 bp per round trip.

| | Design 2012-18 | Validation 2019-25 |
|---|---|---|
| Low-gamma days, net | +3.3 bp (t 1.75, n 337) | **-1.95 bp (t -0.65, n 247)** |
| Other days, net | -0.6 bp | -0.6 bp |
| Mean absolute last-30-min move, low / other | 23.6 / 11.4 bp | 32.9 / 16.4 bp |

**FAIL.** Low gamma reliably **doubles** last-half-hour volatility (useful for risk) but gives **no direction** after
2018.

**Recommendation: don't pay** for monthly index-option backtests: the free benchmarks already answer the question.
0DTE and earnings straddles remain untested. If the user insists on one paid test, the cheapest credible route is
ORATS EOD history from 2007 (earnings straddles), or 1-minute data from 2020 (0DTE, only 6 years). The expected
payoff is low.

---------------------------------------------------------------------------------------------------
## Gap 3: NQ/ES real order flow (priced only; Databento sign-up was declined)

| Source | Cost | What you get | Catch |
|---|---|---|---|
| Databento GLBX.MDP3 | Standard plan **$179/mo** (blog, 16 Apr 2025). Historical pay-as-you-go "from $0.50/GB"; the per-schema rate (MBO/MBP-10/trades) shows only in the portal. **$125 free credit** for new users | Trades, MBP-1, MBP-10, MBO (MBO from 2017); exportable | Needs an account (declined). A third-party estimate puts ES MBP-10 at about 25 GB/month, so years of book data are expensive. Trades/TBBO for NQ (enough for delta and footprint) is much smaller |
| Sierra Chart + Denali | Package 10/11/12 **$36/$46/$56 per month** | CME tick-by-tick with bid/ask volume for NQ/ES from 2011 (Sierra support) | Data **cannot be exported**; backtests only inside Sierra Chart (ACSIL) |
| FirstRate Data | Price not shown without the cart; updates $99.95/yr | NQ 1-min bars from Jan 2008 (would fix the "no volume" file) | Bars, not order flow; no delta |
| TickData.com, AlgoSeek | Quote-based (institutional) | Level-1 tick from 2011 | Expensive |

**Evidence:** order-flow imbalance explains price changes over the same interval (Cont-Kukanov-Stoikov 2014). Its
predictive power is small and lasts seconds to minutes, where co-located traders compete. Your own tests: BTC order
flow failed, and with enough data costs bind on holds under about 4h (NQ round trip is about 1 tick plus fees).
**Not testable for free.**

**Recommendation: don't pay.** Lowest expected value of the four. If curiosity wins, one month of Sierra Chart
Package 12 ($56) is the cheapest look at NQ footprint and delta history, with no export.

---------------------------------------------------------------------------------------------------
## Gap 4: commodity curve carry

### Data options
| Source | Cost | Notes |
|---|---|---|
| **pysystemtrade CSVs (free, already on disk)** | $0 | Multiple prices (current, carry and forward contracts) plus adjusted prices for about 250 instruments to Mar 2024. Updated copy for 40 instruments to Sep 2025 |
| Norgate Futures | **$148.50 / 6 mo, $270 / yr** | About 100 markets from about 1980, individual contracts plus back-adjusted continuous series. Cheapest independent second source |
| Nasdaq Data Link CHRIS | Discontinued | |
| Databento / CSI / Barchart | Account or quote needed | |

### Evidence
Koijen-Moskowitz-Pedersen-Vrugt (JFE 2018): commodity carry Sharpe of about 0.5-0.6 up to 2012. Related:
basis/term-structure premium (Szymanowska et al. 2014; Gorton-Hayashi-Rouwenhorst 2013). This is one of the few
published effects with a clear economic source (hedging pressure and storage), so there was reason to expect it to
outlast 2012.

### Free-proxy test T3: 31 commodities (Ags 20, Metals 5, Energy 6), the trend study's cost model and roll costs
Primary rule: each month, long the top third and short the bottom third by 63-day mean annualised roll yield, inverse
vol, scaled to 10% vol on design.

| Primary (XS) | Sharpe | t | Ann. return | Max DD |
|---|---|---|---|---|
| Design 1988-2006 | 0.75 | 3.33 | 7.5% | 22% |
| **Validation 2007-Mar 2024** | **0.51** | **2.15** | 4.6% | 21% |
| 2013-Mar 2024 | 0.52 | 1.78 | 4.9% | 21% |
| Validation, costs doubled | 0.33 | 1.41 | | |
| Validation, no costs | 0.68 | 2.88 | | |
| Fresh Apr 2024-Sep 2025 (12 markets, reported only) | 0.68 | 0.85 | 6.6% | 7% |

Gates: Sharpe 0.51 >= 0.40 ✓; t 2.15 >= 2 ✓; >= half design ✓; doubled-cost 0.33 >= 0.30 ✓; 2013-24 0.52 >= 0.30 ✓
→ **PASS (narrowly on t and on doubled costs).**

Reported (not gated):
- Correlation with long-only commodities 0.15 and with 12-month trend 0.19, so it diversifies.
- Contribution by group after 2007: metals 0.59, ags 0.19, energy 0.27 (energy only 0.05 after 2013).
- Losing years: 2007 -11.9%, 2016 -3.6%, 2018 -11.0%, 2020 -5.8%. 2021-2024 were all positive.
- **Fragility:** the same rule with a 252-day carry average has validation Sharpe **-0.12**. The time-series
  version (sign of carry, not ranked) has -0.03 on 2007-24 and -0.21 on the fresh window. The edge is specific to
  ranking on recent carry, so part of it may be seasonal curve shape rather than a persistent premium.
- Capital: a non-lumpy 31-market long-short needs roughly $0.5-1M in full-size contracts. For example, one live
  cattle contract carries about $13k of annual vol against a 1.25% risk slot at 10% target vol. Micros exist only
  for gold, crude, copper, gas and a few others.

**Recommendation: don't pay for data to research it. The free data already gave a (narrow) pass.** Next honest
steps, in order: (1) read the result as "carry survived", not as a new edge, because the literature saw 2007-2024;
(2) wait for, or download for free, pysystemtrade-format data after Sep 2025 for a true forward check; (3) only if it
is going toward real money, buy Norgate Futures ($270/yr) to check prices against a second source. The real
obstacle is capital and contract size, not data. A micro-only version (about 8-10 markets) would be the
retail-feasible design, and it needs its own pre-registration.

---------------------------------------------------------------------------------------------------
## Disclosures and limits
- T2: the free PUT CSV has only 7 points before 2007, so PUT starts in 2007. The validation end was set to Sep 2026
  because Fama-French daily data ends there. Both choices were made before any result was seen and are disclosed in
  the code.
- T2 costs are a haircut, not modelled bid/ask. Cboe prices BFLY/CNDR at the bid-ask midpoint and PUT/BXM at VWAP.
- T2b uses a CFD index proxy (HistData SPXUSD), not ES. GEX is SqueezeMetrics' own estimate; how often it is revised
  is unknown.
- T1 uses academic portfolios (monthly, equal- or value-weighted, no borrow costs on the short leg beyond the
  haircut). Retail would face worse costs on short legs (high-short-interest stocks are expensive to borrow).
- T3: pysystemtrade prices were not compared with a second source. Costs use recent spreads for all years. The
  12-market fresh window uses some micro and mini contracts with costs carried over from the full-size contracts.
- No code review by a second person. The T3 self-test (random data) found no look-ahead.

Sources: sharadar.com/subscribe; quantrocket.com/pricing/data/sharadar; norgatedata.com/stockmarketpackages.php and
/futurespackage.php; eodhd.com/pricing; orats.com (data pages, flashalpha comparison); datashop.cboe.com;
databento.com/blog/introducing-new-cme-pricing-plans and /datasets/GLBX.MDP3; sierrachart.com Packages page and
support board; firstratedata.com/i/futures/NQ; cdn.cboe.com BFLY methodology; openassetpricing.com (Chen-Zimmermann);
Fama-French data library; squeezemetrics.com DIX.csv; Chen-Velikov JFQA 2023 abstract (cambridge.org).
