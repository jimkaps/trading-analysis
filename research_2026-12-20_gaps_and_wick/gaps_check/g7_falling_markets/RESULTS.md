# G7 results: strategies that make money when markets fall (2026-12-08)

**Verdict: FAIL.** 0 of 5 pre-registered short/hedge rules passed. The best one (S1, short NDX after high closes in
a downtrend) made money in every crisis but made the combined curve with IBS-both worse.

Rules, windows and gates: `PREREG.md` (written before any result). Code: `fetch.py`, `g7.py` (`design`, then
`validation`, run once each). Logs and tables: `out/design_log.txt`, `out/validation_log.txt`, `out/counts_log.txt`,
`out/*.csv`. Data: Yahoo daily via yfinance in `data/`. The partial 2026-12-08 bar was dropped, so validation ends
2026-12-07.

## Prior coverage (checked first)
These were already tested and are not repeated here: unconditional NQ IBS>0.8 short (`STRATEGY_RESEARCH.md` l.638,
hurt the ORB15 combo), the IBS short side in the adaptive study and `PREREG_IMPROVE.md` ("the short side failed"),
daily Bollinger short fades (N49), diversified long-short trend (G01/N53, N65), VIX/SKEW timing (G04) and macro
risk-off (G06). Nothing had tested regime-conditional shorts, drawdown-triggered bond or gold hedges, or long-vol ETFs
as diversifiers for IBS-both. That is what this study tests.

## Baseline check
My IBS-both rebuild (cash NDX/SPX, 0.75 pt round trip) gives design 2001-11 Sharpe 0.67 (t 2.2) and validation
2012-26 +17.0%/yr, Sharpe 1.29, maxDD -12.1%. That is close to the project's numbers. In the crisis windows it made
-2.9% in 2018Q4, +21.9% in 2020 and +7.1% in 2022, so the long book already holds up well in sell-offs.

## Design (to 2011), net of costs, 1x notional
| | Rule | Entries | Net/yr | Sharpe | 2000-02 | 2008 | Normal-time/yr | D1 |
|---|---|---|---|---|---|---|---|---|
| S1 | Short NDX when NDX<200d SMA and NDX and SPX IBS>0.8; exit IBS<0.2 or 5 d (2001-11) | ~162 | +4.2% | 0.25 | +35.0% | +35.4% | -3.1% | pass |
| S2 | Short NDX while NDX<200d and 50d<200d (1990-11) | 39 | -1.2% | -0.06 | +105% | +28.7% | -8.8% | FAIL |
| S3 | Long VUSTX while S&P >10% below its 252-day high (1990-11) | 97 | +2.8% | 0.45 | +24.1% | +10.0% | +1.6% | pass |
| S4 | Long gold, same trigger (2000-11) | 37 | +4.0% | 0.29 | +17.9% | -1.6% | +3.7% | FAIL |

References (design): always-long bonds +9.0%/yr, Sharpe 0.88; always-long gold +16.9%/yr, 0.88. Both beat their
conditional versions.

## Validation 2012-01-01 .. 2026-12-07 (one shot), net of costs
| | Net/yr | Sharpe | 3x cost/yr | 2018Q4 | 2020 | 2022 | Normal/yr | Corr IBS | Combined Sharpe / maxDD (IBS alone 1.29 / -12.1%) | V1-V4 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | +2.0% | 0.24 | +1.9% | -2.7% | +18.6% | +31.7% | -1.2% | 0.00 | 1.18 / -19.2% | Y Y Y n | FAIL |
| S2 | -1.9% | -0.21 | -1.9% | +17.7% | 0.0% | +21.1% | -4.9% | -0.30 | 1.21 / -15.6% | n Y n n | FAIL (also D1) |
| S3 | -1.2% | -0.18 | -1.4% | +1.9% | +4.1% | -24.2% | 0.0% | -0.06 | 0.72 / -58.7% | n n Y n | FAIL |
| S4 | +1.1% | 0.18 | +0.8% | +2.1% | -10.1% | -19.1% | +3.1% | +0.10 | 1.13 / -25.7% | Y n Y n | FAIL (also D1) |
| S5 | -12.3% | -0.34 | -12.7% | +2.2% | +76.6% | -5.8% | -18.6% | -0.35 | 1.01 / -16.4% | n Y n n | FAIL (validation only) |

Validation sample sizes: S1 ~88 entries (291 days in the market), S2 15 switches, S3 34, S4 21, S5 36. The combined
weight k (frozen on design) was 1.18, 0.76, 2.33, 1.40 and 0.28 (S5 from 2011).

## What the numbers say
- **S1 is the only rule with a crisis payoff that held up.** It made +35% in 2000-02, +35% in 2008, +19% in 2020 and
  +32% in 2022, and cost about 1-3%/yr in normal times. But it lost 2018Q4, almost all of its validation profit
  came from 2022 (without 2022: -1.1%/yr), and t is under 1 in both windows. At the pre-registered weight it lowered
  the IBS-both Sharpe from 1.29 to 1.18 and deepened the max drawdown from -12% to -19%. One reason is that IBS-both
  already makes money in 2020 and 2022, so it has little crash risk left to hedge. A post-hoc check at a quarter of
  that weight gave Sharpe 1.32 and maxDD -12.0%. That is exploratory, within noise, and not a pass.
- **S2 (trend short)** pays in slow bear markets (2000-02, 2018Q4, 2022) but bleeds through whipsaws in every
  recovery. It missed the 2020 crash entirely because the 50/200 cross came too late.
- **S3 (bonds on drawdown)** worked until 2022. That year bonds fell with stocks (-24%), which wiped out the hedge.
  The TLT version gives the same result (-1.25%/yr). Always-long bonds also beat the conditional rule in design.
- **S4 (gold on drawdown)** lost in 2008, 2020 and 2022, so it is not a crisis hedge on this trigger.
- **S5 (VIXY in bear regime)** made +77% in the 2020 crash but lost -12%/yr overall from contango, -45% in 2022 and
  -41% in 2023.

## Caveats
- The NDX price index is used for shorts, so dividend and financing carry on futures are ignored. That is roughly
  neutral to slightly favourable for shorts in high-rate years.
- Yahoo ^GSPC has fake opens before about 2007, which stretch H/L and affect SPX IBS in S1's design window (the same
  flaw IBS-both accepted).
- Gold is GC=F spliced with GLD from Nov 2004. VUSTX is a mutual fund (daily NAV).
- 5 candidates, with crisis windows defined by S&P peak-to-trough, which is hindsight about when crises happened,
  though not in the rules.
- Only IBS-both was used for the combined curve. BTC trend and London breakout were not combined, because the
  combined-portfolio test was declined on 2026-12-08.
- No locked window was opened. Only daily Yahoo series were used, no HistData or NQ 5m files. NQ daily 2020+ was
  already spent by IBS-both, and gold/Treasury daily through 2026 was already used by G01 and the smooth-portfolio
  study.
- Not covered: options-based tails (puts, VIX calls) and VIX futures curves. These need paid data (gap 2).
