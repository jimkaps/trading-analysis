# Best combination, correlations, and "when A runs, B fails" (23 Dec 2026)

**Suggested mix: IBS, BTC SFP+VOL, ORB E, T3 trend and, once its paper test holds up, the crypto wick catcher.** £1,000 in each, Jan 2023 – Nov 2026: +£3,598 on £5,000,
£919 (18%) a year, worst drop −£298 (−6%) counting open wick trades. **No pattern between strategies is strong enough to trade on.**

![Correlations and mixes](research_2026-12-23_1k_each/best_mix.png)

**Update 24 Dec:** use half as much in the wick catcher as in the others: [FINDINGS_2026-12-24_worst_case_split_wick.md](FINDINGS_2026-12-24_worst_case_split_wick.md).

## 1. Correlation

The average link between two strategies is 0.04 (weekly). Only one pair is close: BTC SFP+VOL with BB-B (0.55 weekly, 0.62 monthly). Mild: IBS with T3 (0.33), SFP+VOL with the
wick catcher (0.30), IBS with ORB E (0.22; 0.26 monthly over 2017–26).

## 2. Patterns (`patterns.py`)

204 tests, only with things known before the trade: is A in a trade, did A's last trade lose, is A down over 90 days. Luck check: the condition's timing shifted at random.

- **18 tests looked real at the 5% level; 10 would by luck. 4 at 1%; 2 by luck.** None reaches the level needed after 204 tries, and with few trades per test it could hardly be shown.
- **IBS and ORB E, 2017–26:** ORB made £1.31 a trade on £1,000 while IBS was holding (347 trades) and £0.42 when flat (2,175): luck 30%, and the sign flips between halves.
- ORB longs while IBS holds: £2.88 (t 2.3, 186 trades). ORB shorts while IBS holds: −£0.49 (t −0.5), but +£1.72 in 2023–26. Not a rule.
- To watch, not to use: BB-B did worse in the 3 days after a wick fill (−£1.76 against +£4.91, 43 trades; luck 0.4%).
- In months when ORB E lost, SFP+VOL (£21) and the wick catcher (£41) made more than in ORB's winning months (£14, £19). They cushion each other; it is not a timing signal.

**A false pattern, caught:** the first run showed ORB shorts at t = 7 while IBS "held". The saved IBS file books results on the decision day, so the flag knew how the day ended.
After the fix it was gone.

## 3. Mixes (`best_mix.py`, equal money, all 511)

| Mix | % a year 2023–24 | % a year 2025–26 | All | Worst drop | Sharpe |
|---|---|---|---|---|---|
| **IBS + SFP+VOL + ORB E + T3 + wick** | 18.7 | 18.0 | **18.4** | −6.0% | 2.7 |
| Same without the wick catcher | 12.6 | 16.4 | 14.5 | −4.3% | 1.9 |
| 3 live | 13.3 | 18.2 | 15.7 | −4.6% | 1.7 |
| All 9 | 14.2 | 11.5 | 12.9 | −3.3% | 2.7 |
| The 5 plus BB-B | 19.6 | 16.3 | 18.0 | −5.0% | 2.6 |

- **Chosen by rule, not as the top score:** one strategy per separate bet, and at least £100 a year from £1,000 or already live. BB-B is out because it repeats SFP+VOL.
  The three small Nasdaq/S&P ones are out because they add only about £80 a year for £3,000. The choice was made after seeing all the data.
- On 2025–26 alone this mix beats 77% of the 511 for smoothness and 95% for profit.
- Mixes ranked well in 2023–24 also ranked well in 2025–26 (0.88), mostly because the wick catcher lifts every mix it is in. **It has not been traded with real money.**
- More strategies cut the drop: −10.7% on average for one alone, −5.5% for four, −3.3% for all nine.

## Read with care

Backtests in a good period; plan on about half. ORB E is sized as a £1,000 CFD, not how it is traded today. BTC open losses are not in the drops. No tax or currency moves.
