# Gap checks and deep searches: summary (8-9 Dec 2026)

Excludes IBS, NQ ORB / London breakout and BTC 4h SFP+VOL (as asked). All tests pre-registered, net of costs,
free data. Detail in each folder's RESULTS.md.

## Best results

| Rank | Strategy | Evidence | Catch |
|---|---|---|---|
| 1 | Crypto wick catcher: buy 2% below last 1m close, exit after 60 min | 2023+ test: SOL +80bp/trade t 3.85, ETH +68bp t 3.0, BTC +69bp (3-4 fills/yr); beats random p 0.000; last 12 months +111bp | Only SOL survives the multiple-testing correction; worst trade -3 to -8%; 1m bars may overstate fills (needs 1-second check) |
| 2 | Commodity carry, original rule (63-day roll yield, long top third / short bottom third, monthly, 31 markets) | Validation 2007-24 Sharpe 0.48, 2012+ 0.49, 2019+ 0.84; all neighbouring settings positive | Needs ~$500k (full-size contracts); micro subset has no edge; deeper search found nothing better |
| 3 | Crypto 4h Bollinger breakout BB(40, 2.0), EMA200, ATR trail | 2023+: 9 of 10 coins positive, +84bp/trade t 1.99 | Fading (last 12 months +22bp); close to the BB-B already in paper test |
| 4 | NQ event-bar fade (>=3x slot-average bar) | 2023-Mar 2024: +0.23R t 2.0, 38 trades | Waiting for the locked Apr 2024+ check |

## Failed (closed)

Index rebalancing, short/hedge rules (13,000 backtests, 11 markets), NQ limit entries, crypto events (unlocks, ETF
flows, liquidations, exchange flows), ~200 stock anomalies 2012+/2019+ and 18 factor ETFs, options strategy
indices, Asia-range breakouts (gold, silver, Brent, FX), turn-of-month, VIX spike, dealer gamma, 12-month futures
momentum, carry in single sectors / bonds / equity indices / FX.

## Era analysis

- 2012+: almost everything published before 2012 decayed (stock anomalies 54 -> 4 with t >= 2).
- 2019+: picking the 2019+ winners in hindsight overstates returns by ~0.7-1.1%/month vs choosing on past data
  (stock study); walk-forward re-selection failed in every family except the wick catcher.

## Locked checks (run 9 Dec with the user's approval; that window is now spent)

- NQ event fade (frozen pick): PASS, Apr 2024+ n 64, +13.6bp/trade (+0.2R), t 2.44.
- Gold Asia-range breakout: PASS (t 2.65), but it had no edge 2019-Mar 2024: gold bull-run regime.
- Gold 60m Bollinger: borderline PASS (t 1.66, p 0.050). Silver Asia: weak PASS (t 1.72).
- NQ 60m Bollinger, FX Asia breakouts, metals carry, FX carry: FAIL.
- 18 tests in the strategy check: none passes a Holm correction across them.

## Paper tests (both start 14 Dec 2026)

- [PAPER_TEST_WICK_CATCHER.md](PAPER_TEST_WICK_CATCHER.md): ETH + SOL; 1-second fill check first.
- [PAPER_TEST_EVENT_FADE.md](PAPER_TEST_EVENT_FADE.md): 1 MNQ on real futures bars.

Loggers built 13 Dec: [paper_tests/README.md](paper_tests/README.md). Both tests were started on 13 Dec for 14 Dec.
Event fade re-checked on real NQ futures (2023 to Oct 2025): +0.23R a trade, t 2.6, 82 trades (CFD: +0.25R).

Wick catcher wider search, 13 Dec: [deep/wick_search/RESULTS.md](deep/wick_search/RESULTS.md). A 4% version on 17 new coins passed on Phemex prices (+1.76% a trade, t 4.2), with large open losses.

Second wick paper test written 13 Dec, NOT started: [PAPER_TEST_WICK_DEEP.md](PAPER_TEST_WICK_DEEP.md), logger `paper_tests/wick_deep_logger.py`.

## Open items
- Research ledger (nq-es-edge-search ledger.csv) not updated with these trials.
- User Python pandas is 2.2.3 (was 3.0.5), changed by an agent on 8 Dec.
