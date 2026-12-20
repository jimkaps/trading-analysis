# Wick catcher: wider search (written 2026-12-13, before any result)

Goal: more trades a year and/or a better average than the frozen rule (2.0% below the last 1m close, hold 60 min).
The running paper test (PAPER_TEST_WICK_CATCHER.md) is NOT changed by anything found here.

**Data:** Binance USD-M perpetual 1m bars, data.binance.vision, to 2026-11-30. Old coins: BTC, ETH, SOL (2023+ already seen for
the frozen rule). New coins, never tested: BNB XRP DOGE ADA AVAX LINK LTC DOT BCH ETC ATOM FIL NEAR UNI AAVE TRX MATIC.
The list is large coins as of 2022, not today's winners. MATIC ends at its 2024 rename.

**Periods:** choose on data to 2022-12-31 ("design"); test on 2023-01-01 to 2026-11-30. The test on NEW coins is the clean one.

**Step 1, no tuning:** the frozen rule on the 17 new coins, 2023+. Pass = pooled mean > 0 with day-clustered t >= 2 and >= 2/3 of coins positive.

**Step 2, grid (long side), one setting for all coins:**
- reference price: close 1, 3, 5 or 15 minutes ago (order stays below that reference, updated each minute)
- distance: fixed 1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4% or 12, 16, 24, 32 x the 24h st.dev. of 1m returns (floor 0.75%)
- hold: 5, 15, 30, 60, 120, 240 min
- exit: time only, or also a resting sell at 50% / 100% of the way back to the reference price (from the minute after the fill)
= 4 x 12 x 6 x 3 = 864 settings. One position per coin.
- Cost: 7 bp (maker in, taker out); 2 bp when the resting sell fills (it needs 1 bp trade-through).
- Choose on design only, across all 20 coins: day-clustered t averaged with one-step neighbours (plateau). Two picks:
  (A) best plateau t; (B) most trades among settings with plateau mean >= +30 bp and plateau t >= 3.
- Compare each pick with the frozen rule on 2023+, new coins and old coins separately, each year, 2x cost.

**Step 3, checks on the picks and the frozen rule:** harder fills (5 and 10 bp through the limit), random entries in the same coin and month,
a portfolio with equal money per coin (worst open drawdown, most coins open at once, best 10 days removed), Phemex's own 1m
prices for coins listed there, and the short side (sell 2% above) for information.

**Keep only if** on 2023+ new coins: mean > 0 at 2x cost, day-clustered t >= 2, still positive with 5 bp trade-through, and no
year below zero by more than noise. "Better than the frozen rule" needs a higher yearly profit AND no worse profit/drawdown ratio.

## Added 2026-12-13 after seeing the test results (post hoc, label it so)
Coins crash together, so open drawdown grows with coins. Extra check: at most K positions open at once (3, 5, 10), first fill
first, ties in random order (average of 50 orders), for the frozen rule and pick A on all 20 coins, in 2020-22 and 2023+.
Capital = K x $1,000, no leverage.
