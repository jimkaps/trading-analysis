# RESULTS: deep carry search (2026-12-09)

Pre-registration: `PREREG.md` (sha256 in `PREREG_sha256.txt`, hashed before any new variant was run).
Code: `code/` (carrylib, grid, analyze, series, selftest, locked_check). Outputs: `out/`.
Data: free pysystemtrade CSVs (to 2024-03-28; update to 2025-09 for the one-shot check). Costs: the trend/T3 model
(spread + commission per side, 2 x position on roll days), net everywhere; 2x costs shown.

## Bottom line
- **11,520 variants** were searched (9 universes x 2 modes x 576 cells; 1,152 for all-commodities with the
  sector-neutral switch). Reference cells, micro runs and walk-forward picks were not searched on top of that.
- **No asset class passes the pre-registered "robust" rule.** Picking the best plateau on 1988-2006 failed out of
  sample in 8 of 9 universes. The design-pick Sharpe has almost no link to the validation Sharpe across cells
  (correlation 0.13 for all commodities, -0.12 to 0.10 for metals, grains, softs, livestock and FX). Deflated Sharpe
  did not protect: the metals pick had DSR 0.97 on design and -0.09 on validation.
- The original T3 cell (63 days, thirds, monthly, inverse vol, not sector-neutral) **keeps working**: validation
  0.48, 2012+ 0.49, 2019+ 0.84. All 9 cells around it are positive on validation (median 0.35). But the search would
  not have chosen it from design data. The edge sits in **cross-sector** carry (long backwardated sectors, short
  contango ones). Sector-neutral versions have a median validation Sharpe of 0.02, against 0.25 without neutrality.
  Inside single sectors carry is weak or absent.
- **The micro/mini version fails.** The 8 commodity markets with CME micros/minis give T3-cell Sharpe 0.02
  (2007-24), -0.14 (2012+) and -0.07 (2019+). The edge needs the markets that have no micros (softs, livestock,
  platinum/palladium, ICE contracts). In whole contracts the full 31-market T3 cell needs about **$500k**: Sharpe
  0.47 (2012+) at $500k, 0.15 at $250k, about 0 at $100k.

## 1. Best variants per asset class (LS = long-short, primary)
Design pick = highest plateau (median of the 3x3 neighbourhood in lookback x rank fraction) on 1988-2006, where the
universe has data (bonds from 1991, equity from 2000). WF = walk-forward: each January the plateau pick on the
trailing 10 years trades the next year (5-year window as a check). FX ends 2021-12 (see section 6).

| Universe | Design pick | Design Sh | Valid 2007-24 Sh (t) | Valid 2x | Neighbours + on valid | Pick fixed 2012+ / 2019+ | **WF10 2012+ Sh (t)** | WF10 2012+ 2x | **WF10 2019+ Sh (t)** | WF5 2012+ / 2019+ |
|---|---|---|---|---|---|---|---|---|---|---|
| All commodities (31) | L21 EMA vol-adj q0.2 M iv dyn, sector-neutral | 0.87 | -0.15 (-0.62) | -0.34 | 0/6 | -0.37 / -0.48 | -0.05 (-0.17) | -0.18 | -0.18 (-0.41) | -0.10 / -0.42 |
| Energy (6) | L252 EMA vol-adj q0.2 W iv dyn | 0.37 | 0.34 (1.44) | 0.31 | 4/4 | 0.10 / 0.07 | 0.33 (1.19) | 0.30 | 0.49 (1.14) | -0.24 / -0.27 |
| Metals (5) | L5 EMA vol-adj q0.2 M iv static | 0.94 | -0.09 (-0.39) | -0.13 | 0/6 | -0.19 / -0.50 | -0.27 (-0.95) | -0.30 | 0.06 (0.15) | -0.12 / 0.10 |
| Grains (10) | L1 EMA raw q0.2 M iv dyn | 0.69 | 0.23 (0.96) | 0.07 | 4/4 | 0.06 / -0.33 | 0.10 (0.35) | -0.01 | 0.15 (0.34) | 0.13 / -0.40 |
| Softs (6) | L63 SMA raw q0.5 W iv dyn | 0.36 | -0.08 (-0.32) | -0.24 | 0/6 | -0.06 / 0.49 | -0.50 (-1.79) | -0.63 | -0.12 (-0.28) | -0.14 / 0.36 |
| Livestock+milk (4) | L252 EMA vol-adj q0.2 M iv dyn | 0.61 | -0.17 (-0.73) | -0.28 | 0/4 | 0.03 / -0.44 | -0.01 (-0.02) | -0.13 | 0.02 (0.05) | 0.07 / -0.13 |
| Bonds (20) | L252 EMA raw q0.2 M equal dyn | 0.38 | 0.39 (1.65) | 0.26 | 4/4 | **0.66 (t 2.37)** / 0.49 | 0.26 (0.93) | 0.09 | 0.06 (0.13) | 0.45 / 0.50 |
| Equity index (20) | L252 EMA vol-adj q0.2 M iv static | 0.37 | -0.44 (-1.87) | -0.77 | 0/4 | -0.49 / -0.25 | -0.48 (-1.71) | -1.01 | -0.27 (-0.63) | -0.50 / -0.19 |
| FX (14, to 2021) | L1 EMA raw q0.2 M equal dyn | 0.92 | -0.31 (-1.23) | -0.44 | 0/4 | -0.29 / -0.60 | -0.13 (-0.42) | -0.28 | 0.15 (0.26), 3 yrs | 0.20 / -0.07 |

Reference cells, not selected (from `out/series_results.csv`):

| Universe | T3 cell valid / 2012+ / 2019+ | Time-series sign of carry valid / 2012+ / 2019+ |
|---|---|---|
| All commodities | **0.48 (t 2.04) / 0.49 (1.76) / 0.84 (1.95)** | -0.07 / 0.35 / 0.43 |
| Energy | 0.12 / 0.04 / 0.09 | 0.28 / 0.26 / -0.09 |
| Metals | 0.03 / 0.13 / 0.14 | -0.25 / 0.16 / 0.02 |
| Grains | 0.17 / 0.05 / -0.24 | -0.03 / 0.18 / 0.21 |
| Softs | 0.04 / 0.09 / 0.08 | -0.12 / 0.20 / 0.97 |
| Livestock | -0.05 / -0.05 / -0.14 | -0.06 / -0.03 / 0.02 |
| Bonds | -0.42 / -0.26 / -0.17 | 0.42 / 0.11 / -0.64 |
| Equity | -0.58 / -0.64 / -0.11 | 0.58 / 0.60 / 0.49 (this is mostly equity beta: futures in backwardation while rates were near zero) |
| FX | 0.01 / -0.05 / -0.40 | -0.10 / -0.20 / -0.20 |

Long-only top-carry (LO) against an equal-risk long-all benchmark of the same markets: alpha t-stats in validation
are between -1.3 and +1.2 everywhere except metals (t 2.13 valid, 2.10 for 2012+, 0.41 for 2019+). One of 9 does not
clear Bonferroni. Long-only carry is mostly the asset class's own beta.

## 2. Plateau robustness and multiple testing
- Grid medians, LS, validation / 2012+ / 2019+ (share of cells > 0 in brackets): all commodities 0.15 / 0.06 / 0.19
  (73% / 57% / 63%); energy 0.11 / -0.04 / 0.03; metals 0.02 / -0.01 / -0.05; grains 0.29 / 0.25 / -0.02
  (99% / 97% / 45%); softs -0.12 / -0.23 / 0.08; livestock -0.11 / -0.14 / -0.22; bonds -0.31 / -0.19 / 0.05;
  equity -0.52 / -0.55 / -0.21; FX -0.10 / -0.16 / -0.30.
- All-commodities, validation Sharpe by lookback x rank fraction (SMA, raw, monthly, inverse vol, static,
  not neutral):

  | L \ q | 0.20 | 0.33 | 0.50 |
  |---|---|---|---|
  | 1 | -0.07 | 0.09 | 0.15 |
  | 5 | -0.02 | 0.12 | 0.08 |
  | 21 | 0.19 | 0.35 | 0.24 |
  | 63 | 0.26 | **0.48** | 0.29 |
  | 126 | 0.38 | 0.43 | 0.40 |
  | 252 | -0.18 | -0.17 | -0.03 |

  There is a real plateau at L = 21-126 days. It holds out of sample, but only for the non-neutral, cross-sector
  version. 252 days fails, as T3 found. Weekly vs monthly, SMA vs EMA and static vs dynamic vol target barely
  matter (medians within 0.07). Equal notional beats inverse vol slightly (0.22 vs 0.06).
- Deflated Sharpe of the design picks (N = cells in the universe / N = 11,520): all commodities 0.91 / 0.82, metals
  0.99 / 0.97, FX 0.96 / 0.87, livestock 0.71 / 0.51, grains 0.48 / 0.20, softs 0.45 / 0.29, energy 0.32 / 0.17,
  bonds 0.21 / 0.08, equity 0.14 / 0.05. The three that looked "real" after deflation all failed validation, so the
  decay is structural (the market changed), not just selection noise.
- Out-of-sample Bonferroni (9 universes, one-sided 5%): t >= 2.54. No out-of-sample result reaches it. The best is
  the fixed bond pick for 2012+ at t 2.37. The T3 cell (2.04 valid) was a pre-specified single test, not a search
  result.

## 3. Verdict per asset class (pre-registered rule, LS)
| Universe | Verdict | Why |
|---|---|---|
| All commodities | **fail** (search); the known T3 cell survived | design pick -0.15 valid, WF -0.05. T3 neighbourhood 9/9 positive, but that is known, not chosen |
| Energy | **recent-only** by the letter of the rule (WF10 2012+ 0.33, 2019+ 0.49, 2x 0.30), **but fragile** | t only 1.1-1.2; 5-year WF -0.24 / -0.27; fixed design pick 0.10 for 2012+; fresh window -0.33 / -0.14. Treat as fail in practice |
| Metals | **fail** | valid -0.09, WF -0.27 |
| Grains | **fail** | WF 0.10. Broad but small: 97% of cells positive in 2012+ (median 0.25), only 45% in 2019+ |
| Softs | **fail** | WF -0.50 |
| Livestock | **fail** | about 0 everywhere |
| Bonds | **fail (borderline)** | valid 0.39 (needs 0.40), t 1.65, 2x 0.26; WF10 2012+ 0.26 (needs 0.30); WF5 0.45 / 0.50; fixed pick 2012+ 0.66 (t 2.37), 2019+ 0.49. The closest after T3; worth a dedicated check with more bond markets |
| Equity | **fail** | consistently negative (-0.4 to -0.6): low-carry US indices beat the rest after 2009 |
| FX | **fail** | valid -0.31 (to 2021) |

## 4. Final one-shot check, Apr 2024 - Sep 2025 (updated files, metals and FX excluded)
Reported only; 18 months, so no t-stat reaches 1.6.
| Universe (markets in the update) | Design pick | Last WF pick (2024) | T3 cell |
|---|---|---|---|
| Commodities ex metals (8) | 0.57 (t 0.71) | 1.23 (t 1.54) | 0.91 (t 1.13) |
| Energy (3: CL, NG, HO) | -0.33 | -0.14 | 0.51 |
| Grains (3: C, W, S) | -0.34 | 0.16 | -0.24 |
| Livestock (2) | not computable | | |
| Bonds (11) | 0.52 | 0.58 | 0.15 |
| Equity (8) | -0.19 | 0.21 | -0.57 |
2x costs lower these by 0.05-0.15. The subsets differ from the full universes (and some use micro/mini files), so
they are not the same portfolios: correlation with the repo series over 2015-24 is 0.42-0.79.

## 5. Micro / mini version (retail $25-100k)
CME USD micro/mini contracts: gold MGC, copper MHG, crude MCL, nat gas QG, RBOB micro, corn/wheat/soy minis (XC/XW/XK);
MES, MNQ, M2K, MYM; micro AUD/CAD/CHF/EUR/GBP and E-mini JPY. **No bond micros** (ZT/ZF/ZN are $105-205k notional,
$4.4-7.6k of yearly vol per contract). No micros for softs, livestock, platinum/palladium, Brent/gasoil (ICE), canola,
oats, rice or milk. Yearly $ vol per micro contract: about $1.1-3.5k (commodities), $2-6k (equity micros), $0.5-0.9k
(FX micros), $3k (E-mini JPY).

| Set | T3 cell valid / 2012+ / 2019+ | Parent WF10 2012+ / 2019+ | Whole contracts (T3 cell) |
|---|---|---|---|
| Micro commodities (8) | 0.02 / -0.14 / -0.07 | -0.15 / -0.09 | $25k: 6% of days no position, corr 0.83; $50k corr 0.95; Sharpe about -0.1 at any size |
| Micro US equity (4; all four only from about 2019) | -0.12 / -0.14 / -0.22 | -0.34 / -0.52 | tracks from $25k; negative |
| Micro FX (6, to 2021) | -0.07 / -0.07 / 0.02 | -0.24 / 0.12 | tracks from $25k (corr 0.94); about 0 |
| US bonds ZT/ZF/ZN/ZB (full size) | -0.08 / 0.08 / -0.10 | -0.17 / -0.31 | $25k corr 0.23 (too lumpy); $50k 0.83; about 0 |

**Capital:** micro sets track their continuous version from about $50k, but there is nothing to track. The edge
(31-market cross-sector T3 cell) in full-size contracts: $100k -> Sharpe about 0 (corr 0.44), $250k -> 0.15
(corr 0.79), **$500k -> 0.47 for 2012+ (corr 0.94)**, $1M -> 0.46. So it is a roughly $0.5M strategy and not
retail-tradeable with micros.

## 6. Locked windows (not opened)
- Metals and FX from Apr 2024 (user's lock): `code/locked_check.py` is prepared and **not run**. It refuses to run
  without an explicit owner-approval argument, and the loader raises an error if a metals/FX file from the update is
  requested.
- FX was also cut at **2021-12-31**. `nq-es-edge-search/HANDOFF.md` (open item 6) records FX 2022-Nov 2026 as a locked
  window, and the earlier gap study stopped FX at 2021. This is stricter than the brief (Apr 2024), so FX "2019+" means
  2019-2021 only. The prepared check also covers FX 2022-01..2024-03.
- Note: the earlier gap study's T3 "fresh" number (12 markets, Apr 2024-Sep 2025) already included gold, copper,
  platinum and palladium returns from the locked metals window. That was before this study; nothing here used it.

## 7. Disclosures and caveats
- Self-test: no look-ahead for 1,536 variants (truncation test); aggregate Sharpe equals direct Sharpe. T3 replication
  gives design 0.78 / validation 0.48, against T3's 0.75 / 0.51. The differences come from the pre-registered carry
  clip (+-300%), a minimum of 4 live markets (T3: 6) and the end date 2024-03-28.
- "q = 0.33" is implemented as exactly one third (`floor(n/3)`), matching T3's "top third".
- Fix after a run: the fresh check crashed on an empty sector group (softs absent from the update) before printing
  any result; empty groups are now dropped and the check was run once.
- Walk-forward ignores the cost of switching variants at year starts. With weekly/monthly rebalancing this is small
  next to normal turnover.
- Whole-contract runs scale leverage to 10% vol using 2007+ vol (look-ahead in leverage only, not in signals). The
  31-market capital run treats non-USD contracts (canola, London cocoa, ICE wheat) as USD for sizing.
- Costs use 2023-24 spreads for all years (flatters the early years). The pysystemtrade prices were not checked
  against a second source. Several bond/equity universes have few markets before 2000 (4 bonds until 2000; equity
  design 2000-2006 only).
- `nq-es-edge-search/ledger.csv` was not updated (instruction: do not modify other folders). These 11,520 trials
  should be recorded there if the project's rules are followed.
- Environment: private venv `.venv` (the path was too long for pip, so the folder was mapped to drive `Q:` with
  `subst`, then `pip --target .venv/Lib/site-packages`). Nothing was installed into the shared user site. The
  mapping was removed afterwards; to re-run: `subst Q: <this folder>`, then `cd Q:/code` and `../.venv/Scripts/python.exe grid.py ALLCOM` etc.
  (order: selftest, grid, analyze, series main/micro; fresh is spent).

## Locked-window check, run 2026-12-09 with the user's approval (out/locked_check_run.log)
METALS 2024-04..2025-09: design pick Sharpe -1.16 (t -1.45), last walk-forward pick 0.02, T3 cell -1.16 -> FAIL.
FX 2022-01..2024-03: 0.39 / -0.13 / 0.06; FX 2024-04..2025-09: 0.04 / 0.27 / 0.16 (all t < 0.6) -> FAIL.
The MICRO_COM / MICRO_FX rows named in the docstring were not produced by the script.
Run via `subst Q:` (path length); mapping removed afterwards.
