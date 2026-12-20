# Trading research: untested gaps (8 Dec 2026)

Built from the trading-analysis repo README (GitHub `jimkaps/trading-analysis`), the saved research notes
and the 10 Nov digest. The individual findings files were not opened, except the two noted below.

## Why so little survives

- The bar is strict: pre-registered rules, t >= 2, and the edge must hold in both 2012-21 and 2022+.
- Known effects faded after about 2012 (turn-of-month, FOMC drift, OPEX, Halloween).
- What has held on untouched data: the IBS rules (app rule, IBS-both) and the BTC 4h trend strategy. All long-biased.
  Preset E (London breakout) failed on 2014-19.
- Coverage is close to complete for free price data, retail speed and prop-firm rules. The gaps are outside that.

## Gaps

| # | Gap | What is missing | Data | Status |
|---|---|---|---|---|
| 1 | Single stocks, done properly | Earnings drift, analyst revisions, short interest, insider buying, value/quality. Earlier stock momentum/reversal used 52 current large caps (survivorship-biased). Stock IBS is closed (N64). | Stock history including delisted names, plus fundamentals | Paid |
| 2 | Options | Only stand-ins tested (SVXY, CBOE PUT index with no costs). Untested: defined-risk spreads, 0DTE, earnings straddles, dealer gamma. | Options chains | Paid |
| 3 | NQ/ES order flow | Order flow tested on BTC only. NQ file has no volume. Leo liquidity-zone NQ screen pre-registered, never run (Databento sign-up declined). | Tick / volume data | Paid |
| 4 | Commodity futures curves | Roll yield / curve carry. Only micro-contract prices on hand. | Futures curves | Paid |
| 5 | Index rebalancing | S&P 500 / Nasdaq-100 additions and removals, Nasdaq-100 December rebalance. Index funds must trade, so there is a mechanism. Not found in the ledgers or findings. | Public announcement history + daily prices | Free |
| 6 | Crypto events | Token unlocks, BTC ETF flows (2024+), liquidations, on-chain exchange flows. (Funding carry and order flow already tested.) | Mixed; some free | Partly free |
| 7 | Strategies that profit when markets fall | Nearly every survivor is long-only. No study searched for short or hedging strategies. | Existing data | Free |
| 8 | Better NQ entries | Maker-first entries gave +0.02-0.05%/trade on the BTC bot; limit entries never tried on NQ strategies. | Existing data | Free |

Recommended first: **5, index rebalancing** (free data, clear mechanism, independent of IBS).
Most potential but need paid data: 1 and 2.

## Waiting on evidence, not research

- ORB15 forward test (from 2026-11-09).
- BTC combo paper bot (BB-B + SFP + VOL), formal review 2027-02-04.
- London breakout: next step is a paper / forward test.

## Not to re-offer

- Combined IBS/BTC/ORB portfolio test and a new indicator sweep: declined 2026-12-08.

## Already checked, so not gaps

- Gap study 2026-11-30 (G01-G09): multi-asset trend, ETF momentum/reversal, FX carry, VIX, turn-of-month, macro
  timing, ETF pairs, crypto seasonality, gradient-boosted trees. All failed.
- `FINDINGS_2026-12-06_remaining_ideas.md`: sector and stock momentum/reversal, FX trend, commodity trend, SVXY, put writing.
- `FINDINGS_2026-12-06_new_ideas.md`: FOMC drift, VIX term structure, pairs, Halloween, gold sessions.
