# Deep stock-factor search: results (2026-12-09)

Rules are in `PREREG.md`, written before any return was computed. Its SHA-256 is in `PREREG_sha256.txt` and was
re-checked OK after the runs. Each test ran once. There is one POST-HOC data-quality rerun, labelled below.
Free data only: OSAP portfolios already on disk, Fama-French, yfinance, and Wikipedia HTML already on disk.
Nothing was bought, signed up for or traded.

The venv is at `<scratchpad>/vsf`, not `.venv` here. Windows MAX_PATH (LongPathsEnabled=0) made `python -m venv`
fail in this deep folder. Nothing was installed into the shared user site.

To re-run:
```
python -I code/a_scan.py <this> <g1_4>
python -I code/b_etfs.py <this> --nofetch
python -I code/c_spadds.py <this> <g5>
```

## Verdict
**FAIL overall. Nothing is both robust and buyable long-only at retail size.**
- **Part A, single anomalies.**
  - In the primary sets, 0 of 212 ex-microcap long-short signals and 0 of 179 VW long-only signals reach the
    Harvey-Liu-Zhu (HLZ) hurdle (t >= 3) in 2012+ or in 2019+.
  - Only two VW long-short signals meet the ROBUST label: FirmAgeMom and SmileSlope. Neither clears Bonferroni
    (t >= 3.67). Their deflated Sharpe in 2012+ is about 0.55, not significant.
  - Both need shorting. SmileSlope also needs OptionMetrics-type option data.
- **Part A, walk-forward.** The pre-registered primary (W 10, K 10) fails for long-short (t 1.74) and for
  long-only (t -0.29).
- **Hindsight vs out of sample.** Picking the 2019+ winners in hindsight overstates returns by 0.7-1.3%/month
  compared with walk-forward.
- **Part B, ETFs.** 18 factor ETFs: all FAIL vs their benchmark. ETF factor timing: FAIL.
- **Part C, S&P additions.** Buy at the open after the announcement, sell at the effective close: FAIL.
  The premium sits in the overnight gap after the announcement, which a daily-bar strategy cannot capture.

## Part A: all OSAP signals (to Dec 2025), net of turnover-based costs
Cost proxy, from PREREG: per-leg monthly turnover 0.06 (annual rebalance) to 0.50 (fast signals). One-way cost is
0.15% from 2012 for ex-microcap equal-weight, 0.05% for VW, plus 4 bp/month borrow on the short side.

Counts of signals with net t >= 2 / >= 3 (HLZ) / >= 3.67 (Bonferroni):

| Version | FULL 1963-2025 | 2012-2025 | 2019-2025 | Median net %/mo 2012+ | Share > 0, 2012+ |
|---|---|---|---|---|---|
| V1 long-short, ex-microcap (212) | 54 / 23 / 10 | 4 / 0 / 0 | 2 / 0 / 0 | -0.04 | 45% |
| V2 long-short, VW deciles (179) | 41 / 19 / 13 | 13 / 2 / 0 | 6 / 0 / 0 | +0.02 | 50% |
| V3 long-only VW top decile minus market (179) | 32 / 8 / 3 | 4 / 0 / 0 | 4 / 0 / 0 | -0.06 | 41% |
| V4 long-only VW top quintile minus market (179) | 34 / 6 / 3 | 4 / 0 / 0 | 3 / 0 / 0 | -0.06 | 37% |

With 179-212 tries, about 4-10 signals would show t >= 2 by chance. That is roughly what 2012+ shows.

### Top signals by era (net %/month, t)
| Era | Long-short (best) | Long-only VW minus market (best) |
|---|---|---|
| FULL | IndRetBig VW 1.59 (7.7); SmileSlope 1.17 (5.9); AnnouncementReturn 0.80 (5.7); ShareIss1Y 0.64 (5.7); FirmAgeMom 1.65 (5.5) | ShareIss5Y 0.32 (4.9); IndRetBig 0.79 (4.8); OrgCap 0.40 (3.8); ShareIss1Y 0.23 (3.6); Mom12m 0.50 (3.4) |
| 2012-25 | SmileSlope VW 0.80 (3.40); FirmAgeMom VW 1.97 (3.04); GP ex-micro 0.73 (2.99); Mom6mJunk VW 1.59 (2.76); RIO_Volatility 0.85 (2.71) | CBOperProf 0.34 (2.42); OperProfRD 0.32 (2.25); EarningsForecastDisparity 0.62 (2.04); Mom6mJunk 0.82 (2.03) |
| 2019-25 | FirmAgeMom VW 2.82 (2.89); BetaTailRisk VW 2.31 (2.64); SmileSlope VW 1.36 (2.55); Mom6mJunk 2.43 (2.41); GP 0.93 (2.23) | BetaTailRisk 1.48 (2.60); Mom6mJunk 1.61 (2.19); OperProfRD 0.51 (2.16); roaq 0.39 (2.08) |

Labels:
- **ROBUST:** only V2 FirmAgeMom (momentum among young firms) and V2 SmileSlope (option implied-vol smile).
  - Both pass at 2x costs (2012+ t 2.83 and 2.80).
  - Neither passes Bonferroni.
  - The best deflated Sharpe in 2012+ is 0.55 (SmileSlope). A value near 0.95 would be needed.
- **RECENT-ONLY:** none.
- **Everything else:** FAIL.
- **Not implementable for retail:**
  - FirmAgeMom: its VW deciles hold a median of about 50 young stocks, and the short leg is young losers that are
    expensive to borrow. Its long-only version is t 1.66 (2012+).
  - SmileSlope: needs daily option-surface data.
- **Theme that recurs in the 2019+ lists:** profitability and quality (GP, OperProfRD, CBOperProf, roaq) and
  momentum variants. This matches the known "quality" factor. Nothing new.

### Walk-forward selection vs hindsight (out of sample 2012-2025; net %/month, t)
| Version | Config | 2012-25 | 2019-25 | 2012-25 at 2x cost |
|---|---|---|---|---|
| V1 long-short ex-microcap | **PRIMARY W10/K10 (as pre-registered)** | 0.33 (1.74) | 0.52 (1.62) | 0.22 (1.10) |
| V1 | same, POST-HOC clean* | 0.09 (0.73) | 0.08 (0.42) | 0.00 (0.02) |
| V1 | factor momentum W1/K10 (clean) | 0.15 (0.96) | 0.37 (1.39) | 0.00 |
| V1 | equal weight, all signals | -0.02 (-0.27) | -0.02 | -0.20 (-3.7) |
| V2 long-short VW | W10/K10 (clean) | 0.42 (2.37) | 0.58 (1.84) | 0.24 (1.37) |
| V3 long-only VW minus market | **PRIMARY W10/K10** | -0.03 (-0.29) | 0.09 (0.42) | -0.08 |
| V3 | factor momentum W1/K10 | 0.02 (0.18) | 0.20 (0.76) | 0.00 |
| V4 long-only quintile | W10/K10 (clean) | -0.10 (-1.15) | -0.07 | -0.09 |

\*POST-HOC: a data-quality exclusion, not a performance filter. IO_ShortInterest has a median of 2 stocks per VW
decile and 122 months with moves above 40%. It was dropped together with ProbInformedTrading, RDAbility and
RDcap, which also have thin portfolios.
- The pre-registered V1 primary had picked IO_ShortInterest, which inflated it.
- The clean V2 run is the only walk-forward above t 2. It is secondary, post-hoc clean and long-short, and at
  2x costs it falls to t 1.37. Read it as suggestive, not as a pass.
- Gate (V1 and V3 primary): **FAIL** for both.

**Hindsight gap, 2019-25, top-10 (net %/month):**

| Version | Hindsight top-10 (in sample) | Walk-forward (clean) | Gap | Top-10 picked on 2012-18, held 2019-25 |
|---|---|---|---|---|
| V1 | 0.84 (t 3.46) | 0.08 | **0.77** | 0.23 (t 1.18) |
| V2 | 1.72 (t 6.01) | 0.58 | **1.14** | 0.43 (t 1.54) |
| V3 | 0.83 (t 3.93) | 0.12 | **0.71** | 0.02 (t 0.12) |
| V4 | 0.42 (t 4.15) | -0.07 | **0.49** | -0.05 |

Lists of "what works now" picked from 2019+ in hindsight look very strong (t 3.5-6), but the strength comes from
selecting on the same data. Signals chosen on 2012-18 kept 0-50% of their edge in 2019-25, and long-only kept
none of it.

## Part B: retail-buyable factor ETFs (monthly, to Nov 2026; fees included)
| ETF | vs | Start | Excess %/mo 2012+ (t) | Excess 2019+ (t) | CAPM alpha t 2012+ | Beta | CAGR / bench 2012+ | Label |
|---|---|---|---|---|---|---|---|---|
| QUAL | SPY | 2013-08 | -0.02 (-0.27) | -0.04 (-0.41) | -0.09 | 0.99 | 13.3 / 13.5 | FAIL |
| MTUM | SPY | 2013-05 | +0.05 (0.22) | -0.10 (-0.31) | 0.22 | 1.00 | 13.9 / 13.8 | FAIL |
| USMV | SPY | 2012-01 | -0.25 (-1.60) | -0.45 (-1.76) | 0.97 | 0.68 | 11.5 / 14.5 | FAIL |
| VLUE | SPY | 2013-05 | -0.04 (-0.20) | 0.00 (0.00) | -0.69 | 1.09 | 12.6 / 13.8 | FAIL |
| SIZE | SPY | 2013-05 | -0.16 (-1.40) | -0.21 (-1.15) | -1.34 | 1.00 | 11.4 / 13.8 | FAIL |
| SPHQ | SPY | 2012-01 | -0.01 (-0.11) | 0.00 (-0.01) | 1.10 | 0.90 | 14.4 / 14.5 | FAIL |
| SPLV | SPY | 2012-01 | -0.35 (-1.64) | -0.57 (-1.63) | 0.64 | 0.61 | 10.1 / 14.5 | FAIL |
| RSP | SPY | 2012-01 | -0.11 (-0.96) | -0.18 (-0.84) | -0.98 | 1.01 | 12.8 / 14.5 | FAIL |
| MOAT | SPY | 2012-05 | +0.01 (0.08) | -0.06 (-0.23) | -0.01 | 1.01 | 13.8 / 14.0 | FAIL |
| COWZ | SPY | 2017-01 | -0.05 (-0.18) | +0.01 (0.02) | -0.14 | 0.99 | 13.1 / 14.5 | FAIL |
| AVUV | SPY | 2019-10 | +0.13 (0.26) | same | -0.25 | 1.20 | 14.6 / 15.0 | FAIL |
| IQLT | EFA | 2015-02 | +0.05 (0.69) | +0.06 (0.73) | 0.86 | 0.98 | 8.0 / 7.3 | FAIL |
| IMTM | EFA | 2015-02 | +0.04 (0.29) | +0.08 (0.44) | 0.95 | 0.88 | 7.9 / 7.3 | FAIL |
| EFAV | EFA | 2012-01 | -0.08 (-0.54) | -0.24 (-1.10) | 1.26 | 0.69 | 7.4 / 8.0 | FAIL |
| IVLU | EFA | 2015-08 | +0.10 (0.74) | +0.17 (1.01) | 0.66 | 1.02 | 8.0 / 7.0 | FAIL |
| AVDV | EFA | 2019-10 | +0.39 (1.63) | same | 1.10 | 1.16 | 13.6 / 9.3 | FAIL |
| ACWV | ACWI | 2012-01 | -0.22 (-1.27) | -0.44 (-1.65) | 1.31 | 0.60 | 8.7 / 11.1 | FAIL |
| EEMV | EEM | 2012-01 | -0.09 (-0.61) | -0.25 (-1.07) | 0.87 | 0.69 | 4.8 / 5.3 | FAIL |

Factor timing among QUAL, MTUM, USMV, VLUE, SIZE and SPHQ (12-month momentum, 0.10% per switch), Sep 2014 to
Nov 2026, vs SPY:

| Strategy | Excess %/mo | t | CAGR / SPY | Max DD / SPY |
|---|---|---|---|---|
| Top 1 (else SPY) | +0.09 (2019+: +0.08) | 0.45 (0.28) | 14.0 / 13.0 | -21.0 / -23.9 |
| Top 2 | -0.03 | -0.18 | 12.6 / 13.0 | -23.5 / -23.9 |
| Equal weight of all six | -0.07 | -0.86 | 12.2 / 13.0 | -23.8 / -23.9 |

What the ETFs show:
- Low-vol funds (USMV, SPLV, EFAV, ACWV, EEMV) cut drawdowns by 5-19 points at beta 0.6-0.7, with positive but
  insignificant alpha (t 0.6-1.3). They are a risk tool, not an edge.
- The quality ETFs QUAL and SPHQ simply track SPY. This is the long-only form of the GP finding, and it delivered
  about zero net.
- The best numbers are ex-US small-cap value and value (AVDV, IVLU), both t <= 1.6.

## Part C: S&P 500 additions, buy at announcement
Announcement dates come from the S&P DJI press releases cited in Wikipedia (yyyymmdd in the URL, or the citation
date).
- **Coverage:** 303 of 373 additions (2007-2026) have a dated citation. 200 are usable after price and alignment
  filters (most losses are tickers missing from yfinance).
- **Spot checks:** COIN, PLTR, SMCI, DECK and UBER have correct dates. TSLA got the 11 Dec 2020 follow-up release
  instead of the 16 Nov original, so a few dates may be late.
- **Holding period:** median 4 trading days from the entry open to the effective close.

| Era | Events / dates | Gap close(A) to open(A+1) | **Trade open(A+1) to close(E), net 24 bp** | t | Net at 2x cost | Close(A) to close(E), not tradeable |
|---|---|---|---|---|---|---|
| Design 2007-16 | 59 / 56 | +212 bp | **-135** | -4.44 | -159 | +102 |
| Validation 2017-26 | 141 / 95 | +226 | **+21** | 0.45 | -3 | +275 |
| 2012+ | 189 / 142 | +217 | -30 | -0.87 | -54 | +215 |
| 2019+ | 110 / 73 | +296 | +87 | 1.53 | +63 | +413 |

**Gate: FAIL** (validation net +21 bp, t 0.45; negative at 2x costs).
- In 2019+ the mean is +87 bp, but the median is -13 bp and the hit rate 49%. The mean comes from a few big names
  (COIN +1315 bp gross, TSLA +1170).
- About +2-3% of the premium arrives in the overnight gap after the 5:15 pm ET release. A next-open entry misses it.
- Only after-hours trading right after the release could reach that gap. Daily bars cannot test it. Expect most
  of the move to happen within minutes in thin after-hours books.

## Multiple testing
- Part A tried 212 signals x 4 versions x 3 eras, plus 7 walk-forward configs x 4 versions x 2 cost levels.
  Part B: 18 ETFs and 3 timing rules. Part C: 1 trade rule.
- HLZ hurdle t 3.0; Bonferroni (212 signals) t 3.67. No result in 2012+ or 2019+ clears Bonferroni. Two VW
  long-short signals clear HLZ.
- Deflated Sharpe of the best signal in 2012+: V1 0.16, V2 0.55, V3 0.10, V4 0.13. None is significant.

## Caveats
- The turnover proxy is coarse: it comes from rebalance frequency and data type, not stock-level turnover.
- OSAP portfolios hold 50-300 stocks, are rebalanced monthly and pay no borrow fee beyond 4 bp/month. Retail would
  do worse on the short side.
- ETF results have no survivorship issue because all of these ETFs still exist. They are pure index tracking with
  fees included.
- Note on the earlier g1 test: OSAP's `LS` column is always the highest port minus the lowest port. The g1 long-only
  column therefore used the wrong leg for signals with Sign = -1 (ShortInterest in that table).
