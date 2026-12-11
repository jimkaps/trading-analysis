# Every strategy re-tested on one split: train 2018–22, unseen 2023–26 (9 Dec 2026)

**Verdict:** The BTC trend breakouts (VOL and BB-B) and IBS held up best on unseen 2023–26 data. ORB E
looks strongest on 2023–26 only because it was chosen using those years. A researcher who saw only 2018–22
would have picked a different ORB, and that one lost money in 2023–26. Every short-term idea the repo
rejected failed again, mostly in both periods.

Scripts and raw output: [`split_2018_2023/`](split_2018_2023/) (run order and data sources at the end).

## How the test works

- **Training period:** 1 Jan 2018 – 31 Dec 2022 (5 years). Settings may be chosen here.
- **Unseen period:** 1 Jan 2023 – 8 Dec 2026 (3.9 years; the index and gold data end on 13 Nov 2026). It was
  never used to choose anything.
- Each strategy is run three ways:
  1. **As written in the repo** (live and candidate settings), on both periods.
  2. **Re-chosen on 2018–22 only.** A grid of nearby settings is run. The best training t-stat is the pick,
     and the table shows where that pick lands in 2023–26. "Rank corr" measures whether settings that did well
     in training also did well later (0 = no link).
  3. **Against luck:** random entries with the same filters, stops and holding times (or a random side on
     the same entries).
- Costs follow `references/backtest-standards.md`:
  - MNQ: 1 point of slippage a round trip, plus $1.24 commission.
  - US Tech 100 CFD: 2-point spread, 0.01% slippage a side, 6.5%/yr financing, 0.5% FX on P&L.
  - Phemex BTC: 0.06% taker, 0.01% maker, plus funding.
  - ISA UCITS ETFs: 0.17% a side.
- **Same-bar rule:** when a stop and a target fall in the same bar, the stop counts first. A bar that
  triggers both ORB sides is decided by the open (index), or counted as a loss (BTC ORB).
- **Important caveat (were the settings chosen before 2023?):**

| Strategy | Were its live settings chosen without 2023–26? | So the 2023–26 test is… |
|---|---|---|
| BB-B 4h | Yes (picked on 2018–21) | Genuinely unseen |
| T3 trend sleeve | Yes (picked on 2006–14) | Genuinely unseen |
| IBS app rule | Mostly (standard thresholds, studied 2001–26) | Nearly unseen |
| ORB E | No (picked on 2020–26) | **Not unseen**: part 2 is the honest test |
| SFP+VOL live rules | No (TradingView backtest Dec 2022 – 2026) | **Not unseen** for SFP/VOL as set; the grid is the honest test |
| Wick catcher | No (found on 2023–24) | Not unseen |

## 1. Headline table: settings as written in the repo

| Strategy | Unit | Train 2018–22: avg / t / per yr | Unseen 2023–26: avg / t / per yr | Years positive (train / unseen) | Luck benchmark (unseen) |
|---|---|---|---|---|---|
| **VOL** (BTC 4h, live-like rules) | R a trade | +0.61 / 2.4 / 13.5R | **+0.60 / 2.5 / 18.4R** | 4/5, 4/4 | random +0.27R (95th pct 0.38) → **beats luck** |
| **BB-B 4h** (BTC, candidate) | R a trade | +0.97 / 3.1 / 31R | **+0.86 / 1.95 / 31R** | 5/5, 3/4 | random +0.24R (95th 0.50) → **beats luck** |
| **SFP** (BTC 4h, live-like rules) | R a trade | +0.34 / 2.4 / 13.6R | +0.27 / 1.6 / 11.9R | 5/5, 4/4 | random +0.21R (95th 0.38) → **not distinguishable** |
| BB60 (BTC 1h) | R a trade | +0.25 / 2.5 / 31R | +0.15 / 1.35 / 19R | 5/5, 2/4 (2025–26 lost) | random −0.13R → beats luck, but fading |
| **IBS app rule @15:50** (Nasdaq-100 → CFD) | % a trade | +0.38% / 2.5 | **+0.38% / 1.8** | 5/5, 4/4 | random +0.04% (95th 0.35%) → just above luck |
| IBS at £2,000 a trade | £ a year | £212, worst DD −£186 | £148, worst DD −£107 | | |
| **ORB E** (NQ, 1 MNQ) | $ a trade | +$12.8 / 1.6 / $3,283 | +$37.8 / 2.7 / $9,569 | 4/5 (2019 −$1.8k), 4/4 | random side −$0.8 (95th pct $16.7) → beats luck |
| T3 trend sleeve (QQQ/TLT/GLD) | CAGR / Sharpe / DD | 7.3% / 0.80 / −12.3% | **10.5% / 0.98 / −11.4%** | | buy & hold QQQ: 12.1% / 0.57 / −35% → 26.3% / 1.21 / −23% |
| Wick catcher 1.5% / 15 min (BTC) | % a trade | +0.36% / 3.7, 108 fills/yr | +0.25% / 1.2, **15 fills/yr** | 4/5, 3/4 | — |

ORB E by year ($, 1 MNQ): 2018 +1.6k, 2019 −1.8k, 2020 +4.5k, 2021 +0.6k, 2022 +11.5k, 2023 +5.3k, 2024 +4.4k,
2025 +10.5k, 2026 +17.6k (to 13 Nov). The total for 2020–26 is $54k, close to the repo's $58.5k from Dukascopy data.

## 2. The honest test: choose on 2018–22, then look at 2023–26

| Family | Settings tried | Training pick | Pick in 2023–26 | Pick's percentile in 2023–26 | Top-10 median t (2023–26) | Settings positive in 2023–26 | Rank corr |
|---|---|---|---|---|---|---|---|
| **NQ ORB** (start, length, stop, TP, exit) | 630 | NY 10:00–11:00, 0.5 ADR stop, 2R TP | **−0.015% a trade, t −0.8** | 7th | −0.64 | 58% | 0.26 |
| IBS thresholds (single, double, RSI, Friday) | 360 | IBS<0.05, double<0.3, RSI(2)<15, no Friday | +0.48% a trade, t 2.2 | 57th | 2.2 | **100%** | −0.03 |
| BTC Bollinger breakout (TF, length, σ, stop, trend, time) | 324 | 2h, 50, 2.5σ, 2 ATR, no trend | +0.29R, t 1.6 | 58th | 1.35 | **99%** | 0.11 |
| BTC VOL (volume ×, body, trail, trend) | 108 | 1.5×, 1.0 ATR, 3 ATR, no trend | +0.28R, t 1.95 | 21st | 2.0 | **100%** | 0.05 |
| BTC SFP (lookback, trail, trend, time) | 144 | 10 bars, 3 ATR, live trend, 30 bars | +0.06R, t 0.7 | 60th | 0.75 | 63% | 0.33 |
| BTC wick catcher (depth, hold) | 20 | 1.5%, 15 min (= live) | +0.25%, t 1.2 | 20th | 1.7 | 100% | 0.06 |
| BTC ORB at every UTC hour | 192 | 01:00, 30 min, range stop, 4 h | −0.07%, t −3.7 | — | −4.7 | **0%** (0% in training too) | 0.35 |

What this shows:

- **ORB:** E ranked 37th of 630 in 2018–22 (t 1.6). It ranked 1st of 630 in 2023–26. A trader in January
  2023 had no reason to pick E. The top 10 training settings had a median t of −0.6 in 2023–26. Near E,
  80% of settings made money in training and 100% in 2023–26. So the London breakout area did work out of
  sample, but its best settings are only visible with hindsight.
- **BTC breakouts and VOL:** almost every setting made money in both periods. The edge belongs to the whole
  family, not to one tuned setting. That is why choosing the "best" setting doesn't help (rank corr ≈ 0) but
  doesn't hurt either.
  - The 4h + EMA200 corner (BB-B's area) had the best median t in 2023–26 (2.05 vs 1.1–1.7 elsewhere).
- **SFP:** it works only with the live script's `close > EMA200` condition. Median result in 2023–26 by trend
  rule: live +0.21R, EMA50/200 only +0.03R, none −0.02R. This matches the 4 Dec correction.
  - Even with that condition, SFP doesn't beat random entries with the same filter. Its profit is the trend
    filter plus the trailing stop.
- **IBS:** every one of the 360 threshold combinations made money in 2023–26, but training rank told you
  nothing about later rank (−0.03). Keep the app rule; tuning thresholds doesn't help.
  - Allowing Friday entries and holds did better in 2023–26: +0.59% a trade, t 3.9, £253/yr vs £148. In
    training the gap was small (+0.41% vs +0.38%). It's worth considering, because the median Friday-allowed
    setting also did better in 2023–26 (t 2.95 vs 1.56). It is a post-hoc finding, so forward-test it first.

## 3. Other versions of the live strategies

| Strategy | Train avg / t | Unseen avg / t | Note |
|---|---|---|---|
| SFP rebuild (chandelier from extreme, no close>EMA200) | +0.10R / 1.4 | −0.07R / −1.1 | The 4 Dec rebuild artefact, reproduced |
| VOL rebuild | +0.19R / 1.9 | +0.21R / 2.1 | Weaker than live-like but still positive |
| ORB D (1% stop) | +$2.5 / 0.4 | +$26.8 / 2.2 | 1 of 5 training years positive |
| ORB C (15:00–15:30 London) | +$0.3 / 0.1 | +$8.0 / 1.2 | Nothing in training |
| ORB A (user's original 205/211) | −$2.6 / −0.5 | +$19.1 / 2.2 | Lost in training |
| User's London ORB (5-min close, 411/205) | +$10.0 / 1.4 | +$18.2 / 1.6 | About half of E in 2023–26 |
| NY preset (10:00–10:30, 0.5/0.2 ADR) | +$7.5 / 2.0 | +$7.7 / 1.2 | Small, steady, not significant |
| ES ORB E | +0.042% / 1.4 | +0.029% / 1.2 | Weak |
| Gold ORB E | +0.009% / 0.4 | +0.028% / 1.0 | Not significant; 2 of 4 unseen years positive |
| Textbook IBS (<0.2 → exit IBS>0.8 / > prior high) | +0.30% / 1.8 | +0.34% / 1.5 | Worse than the app rule, with twice the drawdown |
| IBS<0.2, exit next day | +0.02% / 0.1 | +0.37% / 2.3 | Worked only in 2023–26 |
| RSI(2)<10 alone | +0.45% / 2.1 | +0.43% / 1.1 | Too few trades |
| IBS app rule @16:00 on QQQ / SPY / IWM / DIA (overstated ~25%) | +0.48 / +0.40 / +0.20 / +0.29% | +0.35 / +0.28 / +0.34 / +0.12% | Positive on all four in both periods; DIA weakest |
| T3 with 6 / 9-month lookback | 7.4% / 6.8% CAGR | 8.8% / 12.0% | 12 months (live) in the middle; no reason to change |
| T1 (QQQ > 10-month average) | 12.4%, DD −29% | 15.3%, DD −20% | More return, double T3's drawdown |
| T2 dual momentum | 10.5%, DD −38% | 20.4%, DD −23% | No drawdown protection |

## 4. Ideas the repo rejected: re-run on this split

None passes. Everything with a positive training t lost its edge in 2023–26.

| Idea | Train avg / t | Unseen avg / t |
|---|---|---|
| NQ gap fade > 0.3% | −0.015% / −0.5 | +0.031% / 0.9 |
| NQ intraday momentum 15:30→15:50 | −0.025% / −3.6 | −0.007% / −1.1 |
| NQ noise-band momentum | +0.022% / 1.3 | +0.019% / 1.0 |
| NQ afternoon washout | −0.117% / −2.8 | −0.060% / −1.3 |
| NQ PDH/PDL raid fade | −0.035% / −1.7 | +0.017% / 0.9 |
| NQ opening-range fake-breakout fade (QQQ candidate, NQ proxy, rules reconstructed) | −0.012% / −1.5 | −0.016% / −2.0 |
| ICT Silver Bullet (simplified FVG 10–11) | +0.014% / 0.9 | −0.004% / −0.3 |
| 80% rule (simplified Market Profile) | −0.040% / −1.0 | −0.047% / −1.5 |
| FOMC pre-drift (NQ 14:00 day before → 13:55) | **+0.51% / 3.1** (39 trades) | +0.20% / 1.2 (27 trades) |
| Turn of month (QQQ CFD) | 3.4%/yr, Sharpe 0.38 | 2.9%/yr, 0.41 |
| Halloween | 1.1%/yr | 6.6%/yr (vs 18.3% always long) |
| VIX/VIX3M < 0.95 timing | 0.4%/yr | 9.2%/yr (worse than the 200-day filter: 6.7% / 12.5%) |
| Pairs QQQ/SPY, SPY/IWM, GLD/SLV | all lose | all lose |
| Sector momentum (top 3 of 9) | 12.0%, Sharpe 0.63 | 15.7%, 1.04 (SPY 19.1%, 1.22) |
| Sector reversal | 3.4% | 7.5% |
| 12 cross-market predictors → QQQ next day | none t > 1 after costs | 0 of 12 with t > 2; side chosen in training was wrong for TLT, XLE |
| BTC ORB every hour (192 settings) | 0% positive | 0% positive |
| BTC IBS app rule / IBS<0.2 | +0.31% / 1.3; −0.04% | −0.04% / −0.2; −0.01% |
| BTC Bollinger fade 15-min (2, 2.5, 3σ) | −0.12 to −0.18%, t −8 to −12 | same |
| BTC best 3 UTC hours (picked in training) | gross +0.04%/h | gross +0.003%/h; −0.12% net |
| The Strat 2-1-2 on BTC 4h | −0.46% / −5.6 | −0.17% / −3.0 |
| Monday range deviation (BTC) | −0.20% / −1.3 | −0.17% / −1.7 |

The FOMC pre-drift was the only rejected idea with t > 3 in training (2018–22), and it fell to t 1.2 in
2023–26. This is the pattern the repo warns about.

## 5. Lucid prop mode and the whole lineup

**Lucid Flex 50K prop mode on ORB E** (2 MNQ, $1,200 evaluation cap; the repo's simulator, a start every 2 months):

| Period | Net per year: median / worst / best start | Plain E at 2 MNQ on an own account |
|---|---|---|
| Train 2018–22 | $4,292 / $2,641 / $7,935 | $6,567 |
| Unseen 2023–26 | $7,959 / $6,558 / $13,468 | $19,159 |

The day's worst running P&L isn't modelled (low = min(day P&L, 0)), so breaches are understated. Prop mode
made money in both periods, but it earned less than half of what the same trades earn on an own account. Lucid's
$88 resets and 90% split are what keep it positive in weak years (as found before).

**The lineup together** (fixed size, not compounded: ORB E 1 MNQ; IBS £2k ≈ $2.5k a trade; SFP, VOL and
BB-B at 0.5% risk on $10k = $50 a R, BB-B shorts at half size):

| | ORB E | IBS | SFP | VOL | BB-B | Total | Worst DD (total) |
|---|---|---|---|---|---|---|---|
| Train, $/yr | 3,283 | 265 | 679 | 676 | 1,155 | **6,058** | −5,801 |
| Unseen, $/yr | 9,579 | 186 | 593 | 923 | 1,585 | **12,866** | −7,210 |

Monthly correlations were low in both periods: ORB vs the BTC legs −0.06 to +0.10, and IBS vs the BTC legs
−0.18 to +0.09. Two pairs moved together more:
- BB-B and VOL: 0.66 in training, 0.81 in 2023–26. They are close to the same bet.
- ORB E and IBS: 0.17, then 0.38.

## What this means for the lineup

1. **BTC VOL and BB-B are the most trustworthy edges here.** They were positive in both periods. They beat
   random entries with the same filter, and almost every nearby setting worked.
   - BB-B is the cleanest test, because its settings came from 2018–21.
   - They overlap heavily (correlation 0.81 in 2023–26), so size them as one trend bet, as the repo suggests.
2. **SFP adds little on its own merits.** Live-like rules made +0.34R and then +0.27R, but random entries
   inside the same trend filter made +0.30R and +0.21R. Its value is diversification (correlation with BB-B
   ≈ 0). That agrees with the correction note's "leave it as it is".
3. **IBS holds:** +0.38% a trade in both periods, and every threshold variant was positive. The 2023–26 t
   (1.8) is lower because there are only 76 trades. Friday holds look worth a forward test.
4. **ORB E is a hindsight pick.** Its 2023–26 result is excellent ($9.6k/yr on 1 MNQ), but those years helped
   choose it. A training-only choice lost in 2023–26. Treat E as a regime bet that is working now, keep the
   stop rules, and expect it can fade the way 2014–19 did.
5. **T3 did its job** (Sharpe 0.80 → 0.98, drawdown about a third of QQQ's). It made less than holding QQQ in a
   strong bull market, which is expected.
6. **Wick catcher:** still positive, but fills fell from about 108 a year to 15 a year, too few to judge.
7. **Nothing rejected earlier deserves another look.**

## Caveats

- **Data:** HistData Nasdaq-100 / S&P 500 / gold index 1-minute prices stand in for MNQ, MES, MGC and the
  CFD; the repo used Dukascopy. Dukascopy was rate-limiting this session. HistData time stamps are New York
  local time, which was checked with the 09:30 volume spike and fixed in `fix_tz.py`. Index data ends 13 Nov 2026.
- **BTC data:** Binance spot 1-minute is the proxy for the Phemex perp. BTC strategies are simulated on 4h
  and 1h bars, with stops updated at bar closes. BB-B's limit entry is checked on 1-minute data.
- **SFP and VOL live-like** follow the correction note: close − k×ATR trail ratcheted at 4h closes, and
  close > EMA200. The real bot's code isn't in any repo. These versions made 40 + 22 trades a year in training
  and 44 + 30 in 2023–26, against about 75 a year for both in the TradingView export.
- **Simplified rules:** the reconstructed rules (QQQ fade, Silver Bullet, 80% rule, Monday range) are simple
  versions, not the full methods. They are enough to say nothing obvious is there.
- **Variants tried:** about 1,800 settings in total (630 ORB, 360 IBS, 324 BB, 144 SFP, 108 VOL, 192 BTC ORB,
  20 wick catcher, plus about 60 fixed rules). At that count, a t of about 3 in one period happens by chance.
- **Per-year figures** are not compounded. The BTC R figures are per trade at a fixed risk.

## Re-running

```
cd split_2018_2023
python fetch_btc.py                        # Binance spot 1-min 2017-12 -> now (data.binance.vision)
python fetch_histdata.py NSXUSD data/nq_1m.parquet 2017 && python fix_tz.py data/nq_1m.parquet
python fetch_histdata.py SPXUSD data/es_1m.parquet 2017 && python fix_tz.py data/es_1m.parquet
python fetch_histdata.py XAUUSD data/xau_1m.parquet 2017 && python fix_tz.py data/xau_1m.parquet
python fetch_daily.py                      # Yahoo daily ETFs, VIX
python btc_trend.py; python btc_other.py; python nq_orb.py; python nq_ibs.py; python nq_day.py
python daily.py; python prop_and_portfolio.py
```
Outputs go to `split_2018_2023/results/` (`*_out.txt` for the printed summaries, `*_grid.csv` for every setting).
