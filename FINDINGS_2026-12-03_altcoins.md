# Alt coins: do the BTC trend strategies work on other coins? (3 Dec 2026)

**Verdict: no alt coin gave a reason to trade it instead of, or as well as, BTC.** Coins picked on
2020–22 results did no better than BTC on untouched 2023–26 data, and trading every coin made nothing.
One pattern stands out: the 60-min Bollinger breakout on coins listed since 2023 (PEPE, WIF, HYPE, TIA,
SEI, ARB). It looks good, but it was only seen after the fact, and the same idea **lost** on the coins
listed in 2020–22. Treat it as luck in one meme cycle unless a forward test says otherwise.

## What was tested

- **Coins (31):** BTC, ETH, BNB, SOL, XRP, ADA, DOGE, LTC, AVAX, LINK, TRX, DOT, BCH, ATOM, NEAR, FIL,
  AAVE, UNI, ETC, XLM, APT, ARB, OP, INJ, SUI, 1000PEPE, WIF, TIA, SEI, HYPE, TON.
  Binance USDT-M perpetuals, 15-min bars, Jan 2020 (or listing) – Oct 2026 (`altcoins/fetch_alts.py`).
- **Strategies (unchanged rules, nothing re-tuned per coin):**
  1. 4h SFP+VOL, the Phemex bot rules as rebuilt in `execution/strategies.py` (same rebuild gives the
     same 414 BTC trades in 2023–26 as the execution study). It is an approximation: the TradingView
     version of the real bot does better on BTC, so compare coins with each other, not with TradingView.
  2. 60-min Bollinger(20, 3) breakout, stop 1.5 × ATR trailed to the middle band, 50-hour time stop.
  3. Variant of 1: alt signals only when BTC's own 4h EMA50/200 trend agrees. (3 strategy versions in all.)
- **Costs:** 0.06% taker fee a side, slippage 0.02% a side on BTC/ETH and 0.05% on the others, plus the
  real funding paid or received while the trade was open.
- **Sizing:** as the bot, 1% equity risk a trade, max 3× leverage. "%/yr" is not compounded.
- **Checks:** 200 sets of random entries per coin with the same trend filter and exits; coins picked on
  2020–22 only, then checked on 2023 – Oct 2026; the "young coin" idea checked on the earlier cohort.

## Results, 2023 – Oct 2026 (the untouched period)

R = profit per trade in units of the risk (stop distance), after all costs.

| Coin | SFP+VOL R | t | Random R | BB60 R | t | Random R |
|---|---|---|---|---|---|---|
| BTC | 0.042 | 0.8 | −0.003 | 0.109 | 0.8 | −0.178 |
| ETH | 0.072 | 1.1 | 0.000 | 0.097 | 0.8 | −0.098 |
| ADA | 0.091 | 1.6 | 0.016 | 0.023 | 0.2 | −0.102 |
| UNI | 0.088 | 1.5 | 0.028 | 0.073 | 0.7 | −0.103 |
| SOL | −0.083 | −1.8 | −0.049 | 0.109 | 0.9 | −0.094 |
| BNB | −0.050 | −1.0 | −0.042 | 0.019 | 0.1 | −0.220 |
| XRP | −0.012 | −0.2 | −0.017 | −0.101 | −0.6 | −0.116 |
| DOGE | −0.019 | −0.4 | −0.003 | −0.015 | −0.1 | −0.101 |
| 1000PEPE (from May 2023) | −0.032 | −0.6 | 0.026 | 0.338 | 1.8 | −0.039 |
| WIF (from Jan 2024) | −0.013 | −0.2 | 0.015 | 0.200 | 1.1 | −0.058 |
| HYPE (from May 2025) | −0.058 | −0.7 | −0.048 | 0.359 | 1.1 | −0.094 |

All 31 coins: `altcoins/summary_output.txt`. Of 31 coins, 13 made money on SFP+VOL in 2023–26 and 19 on
BB60; no single coin reached t = 2 on its own.

### Picking coins on 2020–22, checking them on 2023–26

| Basket (same total risk, split across coins) | SFP+VOL R | %/yr | Worst DD | BB60 R | %/yr | Worst DD |
|---|---|---|---|---|---|---|
| BTC alone | 0.042 | 2.3 | 11.3% | 0.109 | 13.5 | 42.7% |
| Coins picked on 2020–22 (t > 1.5 and beat random) | 0.033 | 1.7 | 7.7% | 0.097 | 12.0 | 28.1% |
| All 21 coins with 2020–22 history | −0.003 | −0.2 | 4.1% | −0.022 | −2.0 | 22.6% |

- SFP+VOL picked ADA, ETC, ETH and NEAR on 2020–22. Afterwards ADA and ETH stayed positive; ETC and NEAR
  went to zero or negative. The basket made less than BTC alone.
- BB60 picked only ETH, which roughly matched BTC with a smaller drawdown. That's one coin, so not
  evidence of anything.
- Results on different coins move together only loosely (median monthly correlation with BTC 0.09 for
  SFP+VOL, 0.17 for BB60). A basket spreads the risk, but because the average coin earns about zero,
  it doesn't add profit.
- BTC trend filter on alts: it made things worse or no better on most coins (ETH 0.069, ADA 0.058 in
  2023–26). Rejected.

### The "young coin" breakout idea (BB60 in a coin's first 2 years after listing)

| Cohort | Coins | Trades | R | t | Coins positive |
|---|---|---|---|---|---|
| Listed 2023–25 (PEPE, WIF, HYPE, TIA, SEI, ARB, SUI, TON) | 8 | 1,250 | **+0.160** | 2.5 | 6/8 |
| Listed mid-2020–22 (SOL, AVAX, UNI, NEAR, DOT, DOGE, FIL, AAVE, OP, APT, INJ) | 11 | 1,874 | **−0.049** | −1.1 | 4/11 |

The idea came from looking at the 2023–25 coins, so their result doesn't count as a test. On the earlier
cohort it lost. SFP+VOL showed nothing either way (+0.019 and +0.002). **Rejected as a strategy.** If you
want to watch it, a small paper forward test on new listings is the only honest next step.

## Caveats

- 2020–22 is short (and only 1 bull and 1 bear market), so picking coins on it is noisy. The
  conclusion is the same as on 1 Dec, though, when the test used 2017–26 and 11 coins.
- Slippage on small coins can be bigger than 0.05% a side during fast moves, which would hurt the
  breakout results on PEPE/WIF/HYPE most.
- Funding mattered little: about 0.004R a trade in 2023–26, up to 0.016R in 2020–22.

## Files

`altcoins/fetch_alts.py` (data), `altcoins/alt_backtest.py` (all tests), `altcoins/summarize.py`
(tables, output in `summary_output.txt`), `altcoins/young_coins.py` (cohort check, `young_coins_output.txt`),
`altcoins/alt_results.csv` (every coin × strategy × period). Data and the trade list are git-ignored;
re-run `fetch_alts.py` then `alt_backtest.py` (about 2 minutes).

Variants tried: 3 strategy versions × 31 coins × 2 periods, plus 1 cohort hypothesis.
