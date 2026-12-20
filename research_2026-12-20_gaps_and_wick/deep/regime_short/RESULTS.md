# Deep follow-up on G7/S1: regime-conditional index shorts (2026-12-09)

**Verdict: FAIL.** This is not robust and not recent-only. The walk-forward pooled short stream was flat to negative
in 2012+ (-0.4%/yr, t -0.76) and in 2019+ (-1.2%/yr, t -1.29). The best design variant is a rare-event short that
held up out of sample (7 of 9 indices positive), but its edge is tiny (+0.4%/yr pooled, t 1.3), mostly comes from 2022,
and the walk-forward stopped choosing it after 2015.

Rules: `PREREG.md`, written before any performance number. Code: `fetch.py`, `dq.py`, `rs.py` (`build`, then
`analyse`), `supp.py` (extra cuts; the post-hoc ones are labelled). Logs: `out/analysis_log.txt`, `out/supp_log.txt`,
`out/data_quality.csv`, `out/wf_*_chosen.json`. Data: Yahoo daily for the 9 cash indices (NDX/GSPC copied from G7) and
Binance spot daily for BTC/ETH, through 2026-12-07. Python: private venv in `.venv` (created with
`--system-site-packages`, nothing installed, because pip hits the Windows path-length limit in this folder).

Sanity check: my engine reproduces G7's S1 exactly (NDX design +4.2%/yr, validation +2.0%/yr).

## What was tried
- **Grid per market: 1,183 variants** (7 regimes x 12 triggers x 2 confirmations x 7 exits, plus 7 regime-only
  shorts). Over 11 markets that is about 13,000 variant-market backtests.
  - Regimes: none, below the SMA50/100/200, 5% or 10% drawdown, high realised vol.
  - Triggers: IBS > 0.7/0.8/0.9, 3/5/10-day high close, RSI2 > 80/90/95, gap up > 0.3/0.6/1.0%.
  - Exits: IBS < 0.2 or 5 days, first down close, hold 1/3/5 days, 1 or 2 ATR trailing stop.
- Valid variants: N225 has 595 (no partner index that closes earlier, so no "both" variants). FTSE and crypto have no
  gap variants (fake opens; crypto trades 24/7).
- **Multiple testing:** Bonferroni for 1,183 tests needs |t| > 4.09. No single variant reaches it, even in design (the
  best pooled design t is 2.7). The walk-forward streams are out of sample by construction, so an ordinary t > 2 applies
  to them. They show t < 0.

## A. Design to 2011, then validation 2012+ (frozen, one shot)
The winner by cross-market neighbourhood score was **sma200 | RSI2 > 95 on both indices | exit IBS < 0.2 or 5 days**
(score 0.50). S1 ranks 509th of 1,074 (score -0.01). The top 15 are all either "RSI2 > 95 below the SMA200" or
"10-day high close in a drawdown", every one with both-index confirmation.

The frozen variant: short only when both indices are below their 200-day SMA and RSI2 > 95. Net, 1x notional per index:

| | Design pooled (9 idx) | Val 2012+ pooled | Val 2019+ pooled | Val 2012+ ex-2022 | NDX val 2012+ |
|---|---|---|---|---|---|
| Net/yr | +0.7% | +0.4% | +0.4% | +0.1% | +0.9% |
| t | 2.68 | 1.31 | 0.87 | 0.50 | 1.41 |
| Indices > 0 | 7/8 | 7/9 | 5/9 | 5/9 | - |
| Entries | ~100 | 111 (all 9) | 72 | | 12 |

- **Exposure:** about 1-2% of days in the market. Results at 3x costs are almost the same.
- **Crises (pooled):** 2000-02 +3.5%, 2008 +7.7%, 2018Q4 +1.0%, 2020 0.0% (it never fired), 2022 +5.8%, 2025 0.0%.
- **NDX by year:** 2018 +3.8%, 2019 +1.2%, 2022 +11.2%, 2025 -2.7%, other years about 0.
- **NDX split at the locked-window boundary:** to 2024-03, +1.3%/yr (10 entries); from 2024-04, -1.0%/yr (2 entries).
- **Plateau:** the variant's 4 one-step neighbours have validation 2012+ of -0.0% to +0.5%/yr (t 0.0-1.4), and 3 of 4
  are positive in 2019+. The neighbourhood is mildly positive but tiny.
- **Crypto:** the same rule loses (BTC 2019+ -6.6%/yr, t -1.99; ETH -2.8%/yr).

**S1 on other markets** (validation 2012+): US positive (NDX +2.0%, GSPC +0.7%, RUT +2.4%, DJI +0.4%/yr). Europe loses:
DAX -5.1%, FTSE -3.9%, Euro Stoxx -4.1%/yr, with t -2 to -2.6. HSI is +0.3%/yr. Pooled -0.9%/yr. S1's NDX result
does not generalise.

**Regime-only shorts** (short whenever the regime is on) lose in every regime: -4.8% to -10.5%/yr pooled in
validation, t -2.1 to -3.1. Across all variants, 84% have a negative median-across-markets Sharpe in validation. Only
the RSI trigger family inside sma200/dd10 regimes comes out about flat (median Sharpe +0.02 / +0.08).

**Per-market design-best** (each index picks its own variant): 2012+ results run from -3.6% to +2.3%/yr, 5 of 9
positive, and none has t > 2.

## B/C. Walk-forward, universal equity variant (parameters chosen on past data only)
| Scheme | 2012+ pooled net/yr (t) | 2019+ pooled net/yr (t) | Indices > 0 (2012+ / 2019+) | 2018Q4 / 2020 / 2022 |
|---|---|---|---|---|
| Expanding (primary) | -0.4% (-0.76) | -1.2% (-1.29) | 2/9 / 1/9 | +1.5 / 0.0 / +2.9% |
| Rolling 7y | -0.9% (-1.57) | -0.7% (-0.75) | 1/9 / 2/9 | +1.3 / 0.0 / +3.0% |
| Expanding, per-market picks | -0.4% (-0.84) | +0.0% (0.01) | 3/9 / 5/9 | +2.7 / +0.8 / +4.1% |
| Rolling 7y, per-market picks | -1.2% (-2.36) | -0.9% (-1.13) | 1/9 / 2/9 | +0.6 / +4.2 / +1.8% |

The choice drifted:
- 2012-14: the RSI95 rule.
- 2016-20: "10-day high in a 10% drawdown".
- 2021-25: "gap up > 1% below the SMA50". This lost 5.6% pooled in 2025.

The pooled calendar years are positive only in 2016, 2018 and 2022. NDX walk-forward: to 2024-03 +0.2%/yr; from
2024-04 -5.3%/yr. N225 is flat in the universal walk-forward because every chosen variant needs a partner index, and
those zero days count in the pooled stream.

## D. Crypto (BTC, ETH; walk-forward expanding 2019+)
BTC -6.5%/yr (t -0.62), ETH -9.6%/yr (t -0.63), with drawdowns of 75% to 158% of 1x notional. Every rule fails here,
including S1 (BTC -0.7%/yr, ETH -8.0%/yr). Perp funding is not modelled.

## E. Next to IBS-both on NQ (half-size overlay primary, k frozen on 2001-11)
| Short stream | 2012+ Sharpe / maxDD | 2019+ | 2012-2024Q1 | 2024Q2+ |
|---|---|---|---|---|
| IBS-both alone | 1.29 / -12.1% | 1.52 / -12.1% | 1.41 / -11.3% | 0.86 / -12.1% |
| + frozen RSI95 variant (half, k 2.56) | 1.33 / -12.1% | 1.56 / -12.1% | 1.49 / -11.3% | 0.68 / -12.1% |
| + walk-forward stream (half, PREREG k) | 0.96 / -36.1% | 0.99 / -36.1% | 1.24 / -22.8% | -0.03 / -36.1% |
| + walk-forward, k re-estimated yearly (POST-HOC) | 1.08 / -30.9% | 1.18 / -30.9% | 1.38 / -16.4% | -0.02 / -30.9% |
| + S1 (half, k 0.59) | 1.30 / -13.4% | 1.62 / -13.4% | 1.41 / -13.4% | 0.85 / -10.1% |

- **By the pre-registered test, the overlay does not help.** That test uses the walk-forward stream, and it cuts the
  Sharpe and triples the drawdown.
- **The frozen RSI95 variant does nudge the Sharpe up (+0.04)** with no extra drawdown. But that comes from about 12
  NDX trades in 15 years, mainly 2018 and 2022, and it hurt from 2024-04 (0.86 to 0.68).
- **Why there is little to gain:** IBS-both already makes money in 2008 (+5%), 2020 (+22%) and 2022 (+7%), so there is
  little crash risk left to hedge. Its worst crisis, 2025 (-11.9%), is one where no short variant fired.

## Verdict against the pre-registered rules
1. Frozen variant validation > 0 on 7 of 9 indices: **met.**
2. Walk-forward expanding pooled t over 2012+: -0.76. **Not met** (needs t >= 2).
3. Same stream over 2019+: -1.2%/yr. **Not met.**
4. Crises: positive in 2 of 3, but 2020 was 0.0%. Met on a technicality.

Recent-only check: 2019+ t -1.29 (expanding) and -0.75 (rolling), with 1-2 of 9 indices positive. **Not met.**
Result: **FAIL.**

**Takeaway:** a both-index RSI2 > 95 short inside a 200-day downtrend is the only shape with consistent, if tiny,
out-of-sample behaviour across indices: rare, short, and catching relief rallies in bear markets. It is too small and
too infrequent to stand alone (t 1.3, about 7 trades a year across 9 indices). Picking the "best" variant from history
was not stable: the walk-forward chose rules that lost. Every unconditional or regime-only short loses heavily.

## Deviations and caveats
- PREREG first said "8 regimes"; it was corrected to 7 (the levels listed) before any result.
- Crypto training needed a minimum of 1 year rather than 3, because PREREG fixes 2017-08..2018-12 as the first crypto
  training window.
- The PREREG overlay scaled the walk-forward stream with the frozen variant's k. That k is too large for the more
  active variants chosen later, so a yearly re-estimated k is shown as post-hoc. Both versions fail.
- Shorts use price-index returns: dividends and financing are ignored. GDAXI is a total-return index. The carry on a
  futures short is about +/-0.2%/yr at these exposures.
- Costs: max(NQ-equivalent 0.75 pt, 2 local ticks) per round trip; crypto 13 bp. 3x costs barely change the rare
  variants.
- The crisis windows are S&P peak-to-trough dates, used for every market.
- Yahoo has fake opens for GSPC/RUT before 2007 and FTSE throughout, so gap triggers are disabled there. GSPC H/L
  before 2007 may be stretched (as G7 noted).
- Locked window: no intraday NQ data was read. Daily NDX results are also shown split at 2024-03/04.
