# Market Profile / TPO day trading: 80% rule, value-area rotation, acceptance outside value (3 Dec 2026)

**Verdict: none of the four rules makes money after costs on Nasdaq-100 or S&P 500, and the "80%" in
the 80% rule isn't true.** Once price opens outside yesterday's value area and comes back in, it reaches
the other side 46–59% of the time, not 80%. Random entries on the same days and side did better than the
80% rule's own entry signal.

## Rules (written down before running; no tuning)

- **Profile:** the previous day's regular session (09:30–16:00 New York), 30-minute TPO periods, price
  bins 0.05% of price. POC = the most-visited bin; value area = 70% of TPOs grown out from the POC.
- **S1, 80% rule (Dalton):** open outside yesterday's value area, then two 30-min periods close back inside
  → trade toward the far edge. Target = far edge, stop = today's extreme outside value, flat 15:55.
- **S1b:** same, with one 30-min period inside (the popular short version).
- **S2, inside-value rotation:** open inside value; first touch of VAL/VAH after 10:00 → limit order at the
  edge, target POC, stop half a value-area width beyond.
- **S3, acceptance outside value:** open outside value and the first 30 min closes outside too → trade
  away from value at 10:00, stop at the value-area edge, flat 15:55.
- **Costs:** MNQ 2 ticks slippage a side + $1.24 a round trip (1.62 pts); MES 1.25 pts. Limit entries pay
  slippage on the exit only. Stop and target in the same minute → stop.
- **Data:** Dukascopy 1-min, Nasdaq-100 and S&P 500, Jun 2013 – Nov 2026. Two periods: 2013–19 and 2020–26.
- **Luck check:** the same days and side, entering at a random minute 10:00–15:00, with the same stop
  and target levels (100 draws per day).

## Results ($ a year on 1 micro contract)

| Rule | Market | Far side reached | Points/trade 2013–19 | 2020–26 | Random entries 2020–26 | $/yr 2020–26 | Years positive (13) |
|---|---|---|---|---|---|---|---|
| S1 80% rule, 2 periods | NQ | 46% / 50% | −2.6 | −1.2 | +18.7 | −$113 | 4 |
| S1b 80% rule, 1 period | NQ | 57% / 55% | −1.8 | +3.3 (t 0.8) | +15.6 | +$467 | 6 |
| S2 inside-value rotation | NQ | — | −4.2 | −12.7 | −4.4 | −$1,717 | 1 |
| S3 acceptance outside value | NQ | — | −1.5 | +0.7 (t 0.2) | −4.7 | +$233 | 6 |
| S1 80% rule, 2 periods | ES | 50% / 56% | −1.1 | +1.0 | +4.0 | +$222 | 6 |
| S1b 80% rule, 1 period | ES | 54% / 59% | −0.7 | +1.3 | +3.3 | +$433 | 6 |
| S2 inside-value rotation | ES | — | −2.0 | −4.1 | −2.9 | −$1,350 | 0 |
| S3 acceptance outside value | ES | — | −1.1 | −0.6 | −1.9 | −$579 | 3 |

- **80% rule:** it lost in 6 of 7 years in 2013–19 on both markets. The small 2020–26 profit is
  t ≈ 1, and random entries in the same direction made more, so the re-entry trigger adds nothing.
  2025 was a big year (+$4k on NQ) and 2026 gave almost all of it back (−$3.9k).
- **Inside-value rotation:** fading the value-area edges back to the POC loses in every year but one.
- **Acceptance outside value:** about break-even before 2020, small and insignificant after; it's a
  weaker cousin of the opening range breakout (preset E).
- **Bin size:** re-run on NQ with bins of 0.025% and 0.1%. Same answer (`market_profile/mp_bin_check.txt`).

Variants tried: 4 rules × 2 markets × 3 bin sizes (NQ). Nothing worth a paper test.

## Files

`market_profile/mp_test.py` (all rules; `MP_BIN` env var sets the bin size), `mp_output.txt`,
`mp_results.csv`, `mp_bin_check.txt`. Data: `python fetch_data.py 2013-06-01 2019-12-31 data/mp/NQ_a.parquet`,
`... 2020-01-01 2026-11-30 data/mp/NQ_b.parquet`, `DUKA_INSTR=USA500IDXUSD python fetch_data.py 2013-06-01 2026-11-30 data/mp/ES.parquet`.
