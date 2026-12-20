# Deep follow-up on G7/S1: regime-conditional index shorts. Pre-registration
Written 2026-12-09 before any performance number was computed. Only the data download (`fetch.py`) and a
data-quality scan with no returns (`dq.py`, `out/data_quality.csv`) had been run.

## Question
G7's S1 (short NDX when NDX < 200d SMA and NDX and SPX IBS > 0.8; exit IBS < 0.2 or 5 days) passed 4 of 5 gates but had
t < 1, most validation profit came from 2022, and it worsened the curve with IBS-both. Is there a regime-conditional
short that (a) works on several markets with the same parameters, (b) holds up out of sample in 2012+ and in 2019+
with walk-forward selection, and (c) improves IBS-both long on NQ?

## Markets and data (free)
Yahoo daily OHLC: ^NDX, ^GSPC (both copied from G7's download), ^RUT, ^DJI, ^GDAXI, ^FTSE, ^N225, ^STOXX50E, ^HSI.
Binance spot daily (UTC) BTCUSDT and ETHUSDT from 2017-08-17. Last bar used: 2026-12-07 for every market (later bars may
be partial).
The 9 equity indices form the **equity pool**. BTC and ETH form a separate **crypto pool**: they are too short for the
design window and too different to be averaged in with the indices.
Evaluation start (indicators warm up on earlier data): NDX 2001-01-01, as in G7, because opens before 2000 are fake.
STOXX50E starts 2007-04-02, because Yahoo has nothing earlier. Every other index starts 1993-01-01, which is after the
synthetic-H/L years seen in DAX before 1994, N225 before 1989 and HSI before 1990. Crypto starts 2017-08-17.
Gap trigger: a market-year counts as having real opens only if fewer than 20% of its days have open = previous close.
In other years the gap trigger never fires. That rules it out for FTSE (fake opens 2000+), GSPC and RUT before 2007, and
crypto (24/7 trading, so open = previous close by construction).
Locked window: no intraday NQ data is read. Daily Yahoo NDX is used through 2026, as earlier studies did, and NDX
results are also shown split at 2024-03-31 / 2024-04-01.

## Variant grid (fixed)
Signals use day t's close. A short is entered at t's close and earns -(close t -> close t+1). One position at a time per
market. Re-entry is allowed at the exit day's close.
- **Regime R (on the traded market's own closes)**: none; close < SMA50 / SMA100 / SMA200; close at least 5% / 10%
  below its 252-day high close; realised-vol regime (20-day close-to-close vol > its own trailing 252-day median).
  7 levels in 4 families: {none}, {SMA50, SMA100, SMA200}, {DD5, DD10}, {VOL}.
- **Entry trigger E**: IBS > 0.7 / 0.8 / 0.9; close = highest close of last 3 / 5 / 10 days; RSI(2, Wilder) > 80 / 90
  / 95; gap up (open / previous close - 1) > 0.3% / 0.6% / 1.0%. 12 levels in 4 families.
- **Confirmation C**: single (own market only) or both (the partner market shows the same trigger on the same date).
  Partners close at the same time or earlier: NDX-GSPC, GSPC-NDX, RUT-GSPC, DJI-GSPC, GDAXI-STOXX50E, STOXX50E-GDAXI,
  FTSE-STOXX50E, HSI-N225, BTC-ETH, ETH-BTC. N225 has no partner that closes earlier, so it gets no "both" variant.
  The regime is checked on the own market only.
- **Exit X**: (x1) IBS < 0.2 or 5 days; (x2) first down close or 5 days; (x3) hold 1 day; (x4) hold 3; (x5) hold 5;
  (x6) trailing: close > lowest close since entry + 1 x ATR20, or 10 days; (x7) trailing 2 x ATR20, or 20 days.
  Families: reversal {x2, x1}, hold {x3, x4, x5}, trail {x6, x7}.
- **Reference family** (also in the selection pool): short every day the regime is on, flat when it is off, one variant
  per regime (7). Confirmation does not apply.
Grid: 7 x 12 x 2 x 7 = 1,176 trigger variants plus 7 regime-only variants = 1,183 per market (fewer for N225, and
gap variants never fire on FTSE or crypto). S1 itself is R=SMA200, E=IBS>0.8, C=both, X=x1.

## Costs and accounting
Round-trip cost, charged at exit as a fraction of the entry price:
- Equity index futures: max(NQ-equivalent, 2 ticks of the local future / price). NQ-equivalent = 0.75 / NDX close on
  that date (the project's NQ convention, in bp). Ticks: ES 0.25, RTY 0.1, YM 1, FDAX 1, Z 0.5, Nikkei mini 5,
  FESX 1, HSI 1. For NDX this is 0.75 pt / price as in G7.
- Crypto perpetuals: 6.5 bp per side = 13 bp round trip.
- Also reported at 3x cost.
Daily returns per 1x notional, additive (no compounding). Flat days count as 0. Sharpe = mean / sd x sqrt(252)
(crypto: sqrt(365)). t = t-stat of the daily mean.
Shorts earn the negative of the price-index return, so dividends and financing are ignored. GDAXI is a total-return
index, so its short already pays the dividends. A futures short also earns about the cash rate minus the dividend yield
while it is held. With roughly 10% time in market this is about +/-0.2%/yr, which is disclosed, not modelled. Perp
funding is not modelled either: in bull markets shorts usually receive it.

## Scoring (fixed)
- Base metric: Sharpe of the daily net stream over the scoring window. A variant with fewer than 10 entries in the
  window on a market (or undefined there) has no score on that market and is left out of medians.
- **Neighbourhood score** of a variant on a market: the median Sharpe of the variant and all its one-step neighbours.
  A one-step neighbour changes exactly one axis by one step: an adjacent level within the same family for R, E or X,
  or flipping C (if defined). Regime-only references: neighbours are adjacent regime levels.
- **Cross-market score**: the median across equity-pool markets of the neighbourhood score. Markets with under 3 years
  of data in the window are excluded. A variant must be scoreable on at least 5 equity markets to be eligible.
  For the crypto pool, it is the mean of BTC and ETH.
- Selection always picks the highest cross-market score. Ties go to the earlier variant in grid order.

## Analyses
A. **Design -> validation (one shot).** Choose the universal equity variant on design data (each market's start to
   2011-12-31). Report validation 2012-01-01..2026-12-07 for that frozen variant on all 9 indices and on BTC/ETH (as a
   cross-asset check, 2018+). Also report the top 10 design variants, the per-market design-best (own neighbourhood
   score), S1 itself and the regime-only references.
B. **Walk-forward, expanding (primary).** For each year Y = 2012..2026, choose the universal variant on all data up to
   the end of Y-1 and trade it in year Y on every market. Years are stitched from each chosen variant's continuous
   stream, so a trade spanning New Year is split. Per-market walk-forward (each market picks on its own neighbourhood
   score) is also reported. Report 2012+ and 2019+ (the 2019+ years of the same run).
C. **Walk-forward, rolling 7-year (secondary, "markets change").** Same, but trained on Y-7..Y-1 only.
D. **Crypto.** Walk-forward on the crypto pool, expanding, Y = 2019..2026 (first training 2017-08..2018-12). The
   equity-chosen universal variant applied to crypto is also shown.
E. **IBS-both combination (NQ only).** IBS-both long as in G7 (NDX IBS < 0.2 and SPX IBS < 0.2, exit NDX IBS > 0.8 or
   5 days, 0.75 pt). Combined = IBS + k x short stream on NDX, with k = 0.5 x (IBS daily sd / short daily sd) over
   design 2001-11 (primary, a half-size overlay). k at full vol-match is also shown. Short streams: (i) the
   design-frozen universal variant, (ii) the expanding walk-forward universal stream on NDX (k from the frozen
   variant). Report Sharpe and maxDD of IBS alone vs combined for 2012+, 2019+, and to 2024-03 / from 2024-04.
Crisis windows (S&P peak to trough) as in G7: 2000-02, 2008, 2018Q4, 2020, 2022. A 2025 window (2025-02-19..
2025-04-08) is shown for information only and is not used in any gate.

## Multiple testing
Variants tried (1,183 per market x 11 markets) are reported. Bonferroni for 1,183 tests, two-sided 5%, needs |t| > 4.3.
For a single pooled selection the honest check is the walk-forward stream: it is out of sample by construction, so
an ordinary |t| > 2 test applies to it.

## Verdict rules (fixed)
Pooled stream = equal-weight average across the 9 equity indices of their daily streams on a common calendar (missing
days = 0).
- **ROBUST** if all of these hold: (1) the frozen design variant's validation 2012+ net is > 0 on at least 6 of 9
  indices; (2) the expanding walk-forward pooled stream has t >= 2 over 2012+; (3) the same stream is > 0 over 2019+;
  (4) it is positive in at least 2 of 3 validation crises (pooled).
- **RECENT-ONLY** if not robust, but the 2019+ walk-forward pooled stream (expanding or rolling) has t >= 2 and is > 0
  on at least 6 of 9 indices over 2019+.
- **FAIL** otherwise.
- **IBS-both effect** is reported separately: "helps" if the half-size overlay with the walk-forward stream raises the
  2012+ Sharpe and does not deepen the 2012+ maxDD, and the same holds in 2019+.
