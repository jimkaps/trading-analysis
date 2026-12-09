# Untested scalping methods + one new idea, last 10 years (10 Dec 2026)

**Verdict: none of the six untested scalping methods works after costs. The one new idea, a month-end
rebalancing trade on the Nasdaq-100, is a real-looking lead (positive in 2002–16, 2017–21 and 2022–26)
but it isn't a scalp: it holds 3–6 days, and it's not proven yet. Paper-trade it next to IBS; don't fund it.**

Scripts and outputs: [`research_2026-12-10_scalping/`](research_2026-12-10_scalping/). Rules were written into each
script's header before it was run. Data: Dukascopy Nasdaq-100 and S&P 500 1-minute, Nov 2016 – Nov 2026
(`fetch_duka_monthly.py`, resumable); Binance BTCUSDT spot 1-minute, Aug 2017 – Nov 2026
(`fetch_btc_binance_1m.py`); Yahoo daily SPY/TLT/QQQ/IEF 2002–26.
Periods: **A = Dec 2016 – 2021, B = 2022 – Nov 2026** unless stated.
Costs: MNQ 1.62 points a round trip (2 ticks a side + fees), MES 0.75 points, BTC 0.10% a round trip.

> **Compared with the 9 Dec study** ([FINDINGS_2026-12-09_new_ideas.md](FINDINGS_2026-12-09_new_ideas.md), another
> session, found after this work was done):
> - **Month-end rebalancing:** same direction and size. It's real on the S&P 500 and weaker on the Nasdaq-100, and
>   IBS is long on about 16–19% of its days. That study closed it, because most of the combined gain sits on days
>   IBS already holds (IBS + month-end Sharpe 1.05 → 1.14, 2013–26). This study keeps it only as an optional,
>   low-priority paper test on the US 500. Both agree it isn't for the live lineup.
> - **CME gap:** both reject trading it (every fade setting lost in 2022–26 in both studies). The fill-rate controls
>   differ: theirs compared a midweek window (70% vs 57%); this one a mirror level (80% vs 81%).
> - **Options expiry:** that study tested the expiry-week drift; this one tested intraday pinning. Both rejected.

## What had not been tested before

The repo had already covered Bollinger fades/breakouts (1–15 min), ORB in every form, ICT, The Strat,
Market Profile, VWAP, liquidity grabs, order flow, gap fades, intraday momentum, hour-of-day, lead-lag
and Polymarket latency (README "Already tested"). Still untested were:

| # | Method | Market |
|---|---|---|
| S1 | Round-number levels: fade the first touch, or trade the break (Osler's stop/take-profit clustering) | NQ (100-pt levels), BTC ($1,000 levels) |
| S2 | First minutes after CPI, NFP and FOMC releases: continuation or fade | NQ |
| S3 | Night-session (20:00–02:00 NY) fade back to the session average | NQ |
| S4 | BTC "CME gap fill": fade the weekend move at the Sunday CME reopen | BTC |
| S5 | Options-expiry pinning to round strikes (3rd Friday, 14:00 → 15:55) | NQ |
| S6 | NQ–ES relative-value scalp (1-minute spread z-score) | NQ + ES |
| U1 | **New idea:** month-end pension/balanced-fund rebalancing flow | NQ / QQQ |

## Results

| # | Variants | Best net result | Luck check | Verdict |
|---|---|---|---|---|
| S1 NQ | 54 (9 stop/target × fade/break × round + 2 control level sets) | Every setting loses in both periods: best −0.78 pts (A), −0.57 pts (B); fades ≈ zero gross | Round levels no different from levels offset by 37/63 points (the edge flips sign between A and B) | **No edge** |
| S1 BTC | 54 | Every setting loses after 0.10% (best −0.095%/trade) | **Round numbers are special:** breaks through $X,000 beat control levels by +0.07–0.12% (A) and +0.01–0.06% (B) in all 9 settings; fades AT round numbers are worse than at control levels by 0.14–0.19% (A) / 0.04–0.07% (B) | **Real effect, too small to trade** (see use below) |
| S2 | 68 (3 events + combined × cont/fade × 4 holds × stop/no stop, + delayed fade) | Signs flip between 2020–22 and 2023–26 in almost every row; e.g. CPI continuation 30m +33 pts (A) → −11 pts (B) | Typically beats 45–90% of random-sign draws, as expected by chance with 68 tries | **No edge**; 24–46 trades per row is too few anyway |
| S3 | 4 | −1.6 to −4.0 pts/trade, 0–1 of 9 years positive | Random side at the same times: −1.1 to −2.8 | **Loses** (night data only from 2018) |
| S4 | 36 + fill-rate test | 0/36 settings positive in 2022–26 (t ≈ −1.2 to −3.8) | Weekend-gap price touched within the week 80% of the time, **the mirror level 81%**: the "gap fill" is just volatility | **Myth; loses** |
| S5 | 8 | Expiry days −5.7 / −9.5 pts (A/B); control levels and other days similar | No pinning vs control levels or non-expiry Fridays | **No edge** |
| S6 | 9 (window 30/60/120 min × z 2/2.5/3) | Every setting loses in all 10 years: −0.02 to −0.05% of NQ notional a trade | Gross reversion is real but tiny: +0.002–0.008% a trade, vs ~0.03–0.05% costs for two legs | **Loses** |
| **U1** | 40 neighbours + 12 decision-time checks | **+0.24–0.67% per trade, t 1.6–3.0** with a signal from the previous close | Beats always-long and 96% of random-sign draws; bond leg adds information (TLT coefficient t +2.0) | **Promising lead; paper-trade** |

Total variants in this session: about 340. With that many, a single t ≈ 3 is expected by chance;
U1 is kept only because its whole neighbourhood is positive and it held in three separate periods,
including 2002–16, which was never used to design it.

### S1 BTC: a practical use for the round-number effect

The effect matches Osler's FX finding: stop orders sit just beyond round numbers, so price punches
through them more than through random levels. It's too small to trade alone at retail fees, but it
matters for orders you already place:

- **Don't rest a limit buy exactly on $X,000** (e.g. the wick catcher). Fades at round numbers did
  0.04–0.19% worse than at random levels, so price is more likely to run through it.
- **Don't put a stop just beyond a round number** (e.g. $59,950 under $60,000). That's where stops get
  run. Put it a bit further away, or before the round number.

## U1 – month-end rebalancing (the new idea)

**Why it should work:** pension and balanced funds hold fixed stock/bond weights. After a month in which
stocks beat bonds, they must sell stocks before month end; after bonds win, they must buy. That's forced,
price-insensitive flow, known in advance from public prices: the same kind of reason IBS works.
Academic work on pension rebalancing reports a pattern in the same direction.

**Rule tested (fixed before running):** R = month-to-date return of SPY minus TLT. If |R| ≥ 2%, at the
close of the 4th-from-last trading day go **short Nasdaq if stocks beat bonds, long if bonds beat
stocks**; exit at the close of the last trading day.

| Check | Result |
|---|---|
| NQ 1-min, last 10 years (MNQ costs) | +64 pts/trade, t 1.7, n 76; 2017–21 +14, 2022–26 +133 pts |
| QQQ daily 2002–16 (untouched period) | +0.26%/trade, t 1.3, n 126 |
| QQQ 2002–26, all 20 "hold to last day" neighbours (enter 3rd–6th from last, k 0–4%) | 20/20 positive; 12/20 positive in all three periods; t 0.8–3.1 |
| Same but holding into the 2nd day of next month | Mostly negative: the effect ends at the month turn, as rebalancing predicts |
| What drives it | Window return vs SPY MTD coef −0.04 (t −1.2), TLT MTD coef **+0.07 (t +2.0)**: bond moves matter, so it's not just "fade the stock month" |
| No look-ahead (signal from the previous day's close) | 12/12 positive; enter 5th-from-last, k 2%: **+0.48%/trade, t 2.5**, 2002–16 +0.54, 2017–21 +0.41, 2022–26 +0.40 |
| Year by year (base rule, QQQ) | 16/25 years positive; win rate 55%; last 10 years n 79, +0.42%/trade, t 1.7 |
| Closing-hour version (last day 15:00 → 16:00 only) | t 3.0 overall but −3.9 pts in 2017–21 and +46 pts in 2022–26: recent only, not trusted |

**Size of the prize:** about 8 trades a year × ~0.4% ≈ 3% a year on the money exposed, with
3–6-day holds. On the Trading 212 CFD, financing (~0.07% for 4 nights) plus spread and FX cost about
0.1% a trade, which leaves roughly +0.3%. It's small, but it's mostly a different time of the month from
IBS's ~26 trades a year.

**Not done / caveats:**
- About 120 months in the last 10 years, so the t-stats are modest. The 5th-from-last entry looks best,
  but it was spotted after the fact. For a paper test, blend the 4th/5th/6th-from-last entries
  (≈ +0.39%/trade with the lagged signal).
- QQQ daily closes stand in for the CFD. A 15:50 decision falls between the same-close and
  previous-close versions; both are shown.
- Overlap with IBS and SPY/IWM: checked, see the next two sections.

**Suggested paper rule (U1-P):** on each of the 6th-, 5th- and 4th-from-last trading days of the month,
at 15:50 New York, compute R = SPY month-to-date − TLT month-to-date. If |R| ≥ 2%, add one third of a
position in US Tech 100: short if R > 0, long if R < 0. Close everything at the last trading day's close.
Final version (after the SPY/IWM and US 500 overlap checks): trade it on the US 500 CFD at the same £ size as
IBS, and skip U1 shorts while IBS is long. Log it for 12
months next to IBS. Pass mark: a positive average after costs over the ~8–10 trades,
judged together with the backtest rather than alone, since 10 trades prove little either way.

## U1 and IBS together (overlap check)

Script: `research_2026-12-10_scalping/u1_ibs_overlap.py`. IBS = the app rule as ibs-trader implements it,
deciding and filling at 15:50 on Nasdaq-100 1-minute data (Dec 2016 – Nov 2026, 273 trades, 27 a year).
U1 = the paper rule U1-P (thirds on the 6th/5th/4th-from-last days, signal from the previous close, exit at
15:50 on the last day). A second run uses QQQ daily closes for 2002–26. Costs: CFD spread, 6.5%/yr on longs,
2%/yr on shorts (assumed), 0.5% FX. £2,000 a unit; score = £ a year per £1,000 of worst drawdown.

**How much they overlap**

| | Last 10 years (15:50) | QQQ 2002–26 |
|---|---|---|
| Days U1 holds a position | 451 (~45 a year) | 1,131 |
| ...of which IBS is also long | 71 (16%); IBS is long on 14% of all days | 184 (16%); 15% of all days |
| Both long (same direction) | 22 days | 79 days |
| **Conflicts** (U1 short, IBS long) | 49 days (~5 a year) | 105 days |
| Months with a U1 trade where IBS also traded | 46 of 94 | 116 of 237 |
| Daily P&L correlation | −0.07 | +0.05 |

The two are nearly independent: IBS is no more likely to be on during a month-end window than on any
other day.

**Who's right when they disagree?** IBS. On the conflict days IBS still made money (+0.54% a day, t 2.4,
last 10 years; +0.14% a day, t 1.0, since 2002). So skipping IBS buys when U1 is short loses money in
both samples. IBS buys made when U1 is also long were the best of all (+0.71–0.72% a day).

**Ways to run both** (£ a year at £2,000 a unit)

| Combination | Last 10 years: £/yr, worst DD, score | QQQ 2002–26: £/yr, worst DD, score |
|---|---|---|
| IBS alone | £221, −£220, 1,004 | £182, −£244, 743 |
| U1 alone | £39, −£251, 155 | £56, −£309, 180 |
| Stack (add positions) | £264, −£257, 1,025 | £240, −£378, 635 |
| Cap at one unit | £241, −£238, 1,015 | £209, −£438, 476 |
| U1 replaces IBS in its window | £182, −£256, 709 | £184, −£473, 390 |
| Skip IBS buys while U1 short | £172, −£209, 824 | £172, −£244, 706 |
| **Skip U1 shorts while IBS long** | £312, −£269, 1,162 | £248, −£370, 672 |
| **Same, U1 at half size** | **£267, −£225, 1,184** | **£215, −£288, 745** |

Worst drawdowns: Jan–Feb 2022 (10-year run) and Oct 2008 (QQQ run) for most combinations. U1 alone is at
its worst drawdown right now (Nov 2026) in the 10-year run.

**Verdict:** run them side by side, with IBS always taking priority:
- U1 at **half the IBS size** (one sixth of an IBS unit per tranche);
- **don't open or hold a U1 short while IBS is long**, and never skip an IBS buy because of U1.

That adds about £35–45 a year per £2,000 unit (+18–21%) for about the same score. At full size U1 adds
more profit, but in the long sample the drawdown grows faster than the profit. Because U1 never goes short
while IBS is long, the two never need opposite positions on the same CFD at once.

Caveats: 8 combinations were compared and the winner chosen after seeing them. It came first or second in
both samples, but the gain is small (one extra trade's worth a year). U1 alone is weak in the strict 15:50
version (£39 a year per £2,000), so this stays a paper trade.

## U1 on SPY and IWM

Scripts: `u1_spy_iwm.py` (Yahoo daily 2002–26), `u1_spy_1550.py` (15:50 on 1-minute index data, last 10 years).
The signal is unchanged (SPY − TLT month to date); only the traded instrument changes. Nothing was re-tuned.

| Check | QQQ | **SPY** | IWM |
|---|---|---|---|
| 20 neighbours (same-close signal): positive / positive in all 3 periods | 20 / 12 | 20 / **17** | 20 / 20 |
| Neighbour t range | 0.8 – 3.1 | **2.2 – 4.4** | 1.9 – 3.9 |
| No look-ahead, enter 4th-from-last, k 2%: %/trade (t) | +0.24 (1.6) | **+0.37 (3.0)** | +0.55 (3.3) |
| Paper rule U1-P, CFD costs, %/yr on the money used | +2.6 | **+3.7** | +4.3 |
| ...2002–16 / 2017–21 / 2022–26 | 2.7 / 2.5 / 2.4 | **4.3 / 3.2 / 2.6** | 5.3 / 3.8 / 2.1 |
| Worst drawdown | −15.5% | **−11.0%** | −13.5% |
| Years positive | 16/25 | **20/25** | 19/25 |
| Monthly t-stat | 1.9 | **3.3** | 2.9 |
| 15:50 on 1-minute data, last 10 years | +2.0%/yr, DD −£251 per £2k, month t 1.0 | **+2.6%/yr, DD −£160 per £2k, month t 1.6** | no minute data |

- **SPY is the best fit.** It has the steadiest results and the smallest drawdown, and it's what balanced
  funds actually rebalance. IWM makes the most, but it's fading: 5.3 → 3.8 → 2.1%/yr, with 2023 and 2024
  negative.
- **Splitting across all three doesn't help:** the instruments' monthly results correlate 0.84–0.92, and
  the equal split made +3.6%/yr with a −13.4% drawdown.
- **2008 was a big year** (+22% on SPY). Without it SPY still makes about +3.0%/yr.
- **It's weaker recently.** On SPY, 2023–26 made −0.2 / +3.2 / +1.5 / +0.3%. At 15:50 the S&P made about
  £7 a year per £2,000 over those 4 years. This is the main reason it stays a paper trade.

**Change to the paper rule:** trade U1-P on the **US 500 CFD** (S&P 500) instead of the US Tech 100.
The IBS overlap check redone with U1 on the US 500 is below.

### IBS (US Tech 100) + U1 (US 500): overlap re-run

Script: `u1_ibs_overlap_us500.py`. Same rules and costs as the US Tech 100 check. The P&L of the two CFDs is
added together; positions never net.

| | Last 10 years, 15:50 | Daily closes 2002–26 (QQQ + SPY) |
|---|---|---|
| IBS long on U1 days | 16% (14% on any day) | 16% (15%) |
| Conflict days (U1 short, IBS long) | 49 | 105 |
| Daily P&L correlation | −0.06 | +0.08 |
| On conflict days: Nasdaq / S&P / long Nasdaq + short S&P | +0.54 / +0.27 / **+0.27%** a day | +0.14 / +0.06 / **+0.08%** a day |

On conflict days, holding both (long Nasdaq, short S&P) still made money, because Nasdaq bounced harder
than the S&P. So on separate CFDs a conflict is no longer costly the way it was on a single CFD.

| Combination (£2,000 a unit) | Last 10 years: £/yr, worst DD, score | 2002–26: £/yr, worst DD, score |
|---|---|---|
| IBS alone | £221, −£220, 1,004 | £182, −£244, 743 |
| U1 alone (US 500) | £51, −£160, 321 | £79, −£219, 362 |
| Stack (run both independently) | £273, −£207, 1,319 | £261, −£293, 889 |
| Stack, U1 half | £247, −£194, 1,271 | £221, −£262, 845 |
| **Skip U1 shorts while IBS long, full size** | **£301, −£209, 1,438** | **£267, −£293, 911** |
| Same, U1 half | £261, −£196, 1,335 | £224, −£262, 857 |
| Skip IBS buys while U1 short, U1 half | £198, −£188, 1,054 | £212, −£262, 810 |
| Previous pick: U1 half on US Tech 100 | £266, −£225, 1,180 | £215, −£288, 745 |

- **The US 500 is better than the US Tech 100 for U1 in every combination.** Score 1,438 vs 1,180 over the
  last 10 years, and 911 vs 745 since 2002.
- **Full size now beats half size** in both samples. On a separate CFD the drawdown hardly grows: since
  2002 it's −£293 vs −£244 for IBS alone, for +47% profit. In the US Tech 100 test full size wasn't worth it.
- **Skipping U1 shorts while IBS is long is only slightly better than simply running both independently**
  (1,438 vs 1,319; 911 vs 889). Either is fine. Never filter IBS.
- The worst drawdowns are still Jan 2022 and Oct 2008. U1's weak 2023–26 is unchanged.

**Paper rule, final:**
- **U1 on the US 500 CFD at the same £ size as an IBS unit**: one third on each of the 6th-, 5th- and
  4th-from-last trading days.
- Skip a U1 short entry (and close an open U1 short) on any day IBS is long. Running both
  independently is an acceptable simpler version.
- Never skip an IBS buy because of U1.

Caveats: 7 combinations were compared and the winner chosen after seeing them, but it ranked first in both
samples. The gain over IBS alone is about £45–85 a year per £2,000 unit.

## S6 – NQ–ES spread

The 1-minute NQ/ES spread does snap back a little after a stretch (gross +0.002% to +0.008% a trade, more for
wider triggers), but each trade pays costs on two contracts. Net: −0.02% to −0.05% a trade, 0 of 10 years
positive in every setting, 200–2,400 trades a year. Only an exchange-fee, sub-tick market maker could keep it.

## Bottom line

The scalping verdict from earlier sessions stands, and is now 10-year tested on six more methods. On
1-minute to 1-hour horizons, nothing on NQ or BTC beats retail costs. Where a real effect exists (BTC
round numbers), it's a few basis points, smaller than the fees. The edges that work have a forced-flow
or behavioural reason and hold for days: IBS, BTC trend, and now possibly the month-end rebalance.
