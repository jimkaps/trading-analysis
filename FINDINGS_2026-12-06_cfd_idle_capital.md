# Using idle capital in the Trading 212 CFD account next to IBS (6 Dec 2026)

**Verdict: none of the add-ons beats IBS on its own. The best use of the idle money is to trade IBS
bigger, sized to the drawdown you can accept.** In a CFD account a position only ties up margin
(about 5% of the position on the US Tech 100), so the cash isn't really "unused": it is the cushion
that lets you take a bigger IBS position. Adding other strategies gave the same or worse profit for
each £ of drawdown in at least one of the two test periods.

Scripts: `research_2026-12_cfd_capital/cfd_capital_sim.py` (all options),
`research_2026-12_cfd_capital/ibs_sizing.py` (IBS at different sizes). Output tables are in
`research_2026-12_cfd_capital/results/`.

## Setup

- Everything runs in one CFD account, per £10,000, not compounded. "1x" = a position worth the whole
  account (≈ 5% of it as margin).
- Yahoo daily data (QQQ, SPY, IWM, DIA, TLT, GLD), 2001 – 4 Dec 2026. Decide and fill at the 16:00 close.
  The app decides at 15:50, which ibs-trader showed costs IBS about 7% of its profit.
- Trading 212 CFD costs: 0.02% a round trip (0.03% on the small-cap index), overnight financing per
  calendar night = US 3-month T-bill + 2.5% a year (≈ 6.5% now), 0.5% FX on each holding period's P&L.
  Stress test: flat 6.5% financing in every year.
- Score = £ a year per £1,000 of worst drawdown, as in earlier findings. Because CFD size is a free
  choice, score is the fair comparison: any option can be scaled to the same drawdown.
- Check: IBS QQQ at 1x makes £1,044/yr per £10k in 2015–26, i.e. £209/yr at £2,000 a trade
  (ibs-trader: £204).
- 9 combinations tried, none tuned. Rules for T3 and T1 are the ones from the trend findings.

## Results (financing T-bill + 2.5%)

| Option (1x per sleeve) | Score 2001–14 | Score 2006–14 | Score 2015–26 | £/yr 2015–26 | Worst DD 2015–26 | In market |
|---|---|---|---|---|---|---|
| **A. IBS on QQQ only (today)** | **525** | **719** | 899 | £1,044 | −£1,161 | 15% |
| B-split. IBS on QQQ, SPY, IWM, DIA, ¼ size each | 536 | 557 | **942** | £828 | −£879 | 27% |
| B-share. Same 4 indices, the 1x shared among those that fire | 495 | 590 | 665 | £940 | −£1,413 | 27% |
| B-stack. Same 4 indices, full 1x each | 536 | 557 | 942 | £3,313 | −£3,516 | 27% |
| IBS on QQQ + IWM, shared | 485 | 697 | 791 | £1,099 | −£1,388 | 22% |
| C. T3 trend (⅓ QQQ, TLT, GLD) as CFDs, alone | – | 588 | 244 | £418 | −£1,714 | 94% |
| C+A. IBS QQQ + T3 CFDs | – | 1,019 | 792 | £1,462 | −£1,847 | 95% |
| D+A. IBS QQQ + buy & hold QQQ CFD | 168 | 299 | 584 | £2,438 | −£4,176 | 100% |
| E+A. IBS QQQ + QQQ above its 10-month average | 494 | 610 | 676 | £1,995 | −£2,952 | 85% |
| B+C. 4-index IBS (shared) + T3 CFDs | – | 871 | 547 | £1,358 | −£2,485 | 95% |

With flat 6.5% financing every option scores lower, and the long-hold ones most: C+A 837 / 708,
T3 alone 368 / 137, IBS QQQ 691 / 869.

- **Other indices (B):** they fill the gaps (any of the 4 is held on 27% of days vs 15% for QQQ; on 12%
  of days QQQ is flat but another index fires), but SPY, IWM and DIA each make less than QQQ
  (2015–26 score 652 / 587 / 635 vs 899) and are 0.58–0.78 correlated with it. Split ¼ each, the score
  was slightly better in 2015–26 and clearly worse in 2001–14 and 2006–14. Sharing the money among
  whichever fire is worse in every period. Not worth four times the manual orders.
- **T3 as CFDs (C+A):** best in 2006–14, worse than IBS alone in 2015–26, and worse still with flat
  financing. Holding positions for months pays financing every night; that is why the trend findings
  put T3 in an ISA. With it, 2016 and 2026 were losing years.
- **Buy & hold or the 10-month trend filter:** more money, but much bigger drawdowns. Worse score in
  every period.

## Sizing up IBS on QQQ (per £10,000 account, 2001–26 / 2015–26)

| Position size | Return a year | Worst drawdown | Worst single day | Margin used |
|---|---|---|---|---|
| 0.5x (£5k) | 5.3% / 5.2% | −10% / −6% | −3.7% | 2.5% |
| **1x (£10k)** | **10.7% / 10.4%** | **−21% / −12%** | **−7.4%** | 5% |
| 1.5x | 16.0% / 15.7% | −31% / −17% | −11.0% | 7.5% |
| 2x | 21.3% / 20.9% | −41% / −23% | −14.7% | 10% |
| 3x | 32.0% / 31.3% | −62% / −35% | −22.1% | 15% |

- Worst days at 1x: 3 Apr 2001 −7.4%, 7 Oct 2008 −6.4%, 4 Apr 2025 −6.3%, 20 Nov 2026 −5.7%.
- Plan on lower returns than this: the 15:50 decision costs ≈ 7%, and IBS has weakened since 2024
  (2026 so far: +2.3% at 1x).
- The 2001–14 drawdown (−21% at 1x) came in the 2001–02 crash; 2015–26 was −12%.

## Caveats

- QQQ, SPY, IWM, DIA, TLT and GLD stand in for the CFDs. Check that Trading 212 lists a US Small
  Cap 2000 and a long-bond CFD before trading them [VERIFY].
- Whether Trading 212 pays interest on free cash in a CFD account was not checked [VERIFY]; if it
  does, the cushion earns something anyway.
- One test per option, no tuning, so no luck benchmark was needed; the per-index IBS edges were
  already shown to beat random entries.

## Part 2: strategies that trade only on nights IBS is flat

The user can't size IBS up, so the question became: is there a strategy that uses the same money
only on the nights IBS is flat (about 85% of nights)? Seven rules were written down before running,
with no tuning (`research_2026-12_cfd_capital/pause_fillers.py`, output in
`results/pause_fillers.txt`). Each is 1x the account, QQQ IBS has priority, and a filler never holds
on a night IBS does. Same Trading 212 CFD costs. Luck check: 1,000 random sets of IBS-flat QQQ nights
with the same count.

**Verdict: none of them works. No filler reached t = 2 in either period, and none was positive and
convincing in both.**

| Filler (only on IBS-flat nights) | Trades/yr | Net/trade 2001–14 (t) | Net/trade 2015–26 (t) | £/yr per £10k 2015–26 | Worst DD 2015–26 | Verdict |
|---|---|---|---|---|---|---|
| F1. IBS app rule on SPY, IWM or DIA | 24–27 | +0.03% (0.4) | +0.07% (0.9) | +£185 | −£1,866 | Too weak; lost £1,517 in 2024 |
| F2. Overnight drift: buy QQQ at close, sell at next open | 160 | −0.02% (−1.0) | −0.02% (−0.9) | −£249 | −£4,421 | Loses after financing and spread |
| F3. Turn of month: last day → 3rd trading day | 13 | +0.11% (0.6) | +0.21% (1.2) | +£267 | −£1,335 | Best of the set, still not significant; −£2,341 in 2002 |
| F4. Hold QQQ while above its 200-day average | 20 | +0.03% (0.2) | +0.23% (1.3) | +£495 | −£2,272 | Trend bet; worked only after 2015, lost 2022 and 2026 |
| F5. IBS app rule on gold, then long bonds | 38–48 | +0.02% (0.3) | +0.08% (1.6) | +£374 | −£1,489 | Nothing in 2001–14 |
| F6. Short QQQ after a close at a 5-day high, IBS > 0.9 | 18–22 | +0.01% (0.1) | −0.07% (−1.0) | −£159 | −£3,318 | Loses |
| F7. Hold QQQ the night before a US holiday | 8 | −0.19% (−0.9) | −0.09% (−0.7) | −£78 | −£2,080 | Loses |

- Adding the best ones to IBS raises profit in 2015–26 but also the drawdown: IBS alone £1,044/yr,
  drawdown −£1,161; with F3 £1,311 / −£1,503; with F5 £1,418 / −£1,736; with F4 £1,539 / −£2,141.
  In 2001–14 F3 and F4 made the drawdown much worse (−£3,368 and −£2,860 vs −£2,071).
- Turn of month and the 200-day filter had also been tried earlier as add-ons to IBS and failed
  (`references/results.md`, section 2).
- **Interest on cash:** Trading 212's help centre says CFD accounts are eligible for interest on
  uninvested cash, paid into the account balance; the rate follows the central bank rate and is shown
  in the app's "Interest on cash" section. That is the only risk-free return on the idle cash.
- **Not tested here (needs intraday data):** a daytime strategy that is flat before 15:50 New York
  never competes with IBS for the money. The only candidate from earlier work is ORB E on gold
  (+$31.5k on ≈1.3 MGC 2020–26, 4 of 7 years, correlation 0.05 with NQ), never checked on older data.
