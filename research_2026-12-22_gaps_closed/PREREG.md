# Written 22 Dec 2026, before running any of these tests

## A. Dead-coin rule for the deep wick catcher
Base rule unchanged (buy 4% below the last 1-minute close, sell at that close, else after 120 min). $1,000 a trade, Binance USD-M
1-minute bars, one position per coin. Already seen: the base rule on LUNA, FTT, SRM and 30 random coins. No filter has been tried.

Eight filters, each using only what is known when the order is placed:
- `D24-30`, `D24-50`: no buy while the last close is 30% / 50% or more below the highest close of the past 24 hours.
- `D7-50`, `D7-70`: the same with 50% / 70% and the past 7 days.
- `P10-7`, `P10-30`: after a trade closes at -10% or worse, no buys on that coin for 7 / 30 days.
- `P20-X`: after a trade closes at -20% or worse, never buy that coin again.
- `N3`: at most 3 buys per coin in any 24 hours.

**Design set** (choose one filter): crash months of LUNA, FTT, SRM plus the 30 random coins 2023 to Nov 2026.
Pick the filter with the smallest crash-month loss among those keeping at least 80% of the random coins' total profit.

**Test set** (looked at once, chosen filter against no filter):
1. Collapses: every other Binance USDT perp whose daily close fell 70% or more below its highest close of the previous 7 days
   (all listed and delisted symbols, 2020 to Nov 2026), from 7 days before to 30 days after the first such day.
2. Normal coins: the other 100 coins trading in Dec 2022, 2023 to Nov 2026. 3. The study's own 16 deep coins, same dates.

**Pass:** total P&L over the collapse windows improves by at least half of the no-filter loss (if there is no loss, say so), and the
normal coins keep at least 80% of their total profit. The max-2-open portfolio is reported but does not decide.

## B. Shared risk limit for BTC SFP, VOL, BB-B
Live rules, Binance perp 4h from Sep 2020, fees included, marked to market at each 4h close. Compare: SFP+VOL at 0.5% each (today); all three
at 0.5%; all three at 0.33%; all three at 0.5% with total open initial risk limited to 1.0%. Not an optimisation: recommend the simplest
version whose worst drawdown is no more than 10% (relative) deeper than today's in both halves (to Nov 2022, from Dec 2022).

## C. T3 with other funds
Ten funds (QQQ SPY IWM EFA EEM TLT IEF GLD DBC VNQ), all 120 sets of three, same rule (12-month return > 0, a third each, trade at the next close,
0.17% a side, cash earns nothing). Question: where does QQQ/TLT/GLD rank among the 120, before 2016 and after? Top 10% only in one half = lucky pick.

## D. IBS with Friday trades
QQQ daily bars from 1999 (signal and fill at the close, so optimistic for both versions). Compare allowed vs not allowed by period. The idea
came from 2023-26, so earlier years are the check.

## Choice after the design set, before the test set
`P10-7`. It ties exactly with `P10-30` on crash-month loss (-$279 against -$6,159 without a filter); this file had no tie rule, so the one that
keeps more of the random coins' profit was taken (97% against 91%). Output: `dead_coin_design_output.txt`.
