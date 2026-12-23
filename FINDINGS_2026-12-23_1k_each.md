# £1,000 in each profitable strategy, combined (23 Dec 2026)

**Backtest, Jan 2023 – Nov 2026: £9,000 in 9 strategies made +£4,533, about £1,160 (13%) a year. The 3 live ones made +£1,846 on £3,000, about £470 (16%) a year.**
Lucid is kept apart: it is the same ORB trades, and its result is far less certain. New simulation of results already saved in the repo; no rules were changed.

| £1,000 in | Status | Profit | Per year | Worst drop | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Crypto wick catcher mix | paper test | £1,335 | £341 | −£69 (−£312 with open trades) | 408 | 459 | 236 | 232 |
| BTC SFP+VOL | live | £793 | £203 | −£78 | 239 | 190 | 82 | 282 |
| ORB E | live | £742 | £190 | −£182 | 138 | 78 | 204 | 322 |
| BTC BB-B | candidate | £624 | £159 | −£56 | 396 | 79 | −6 | 155 |
| T3 trend (ISA) | candidate | £417 | £107 | −£120 | 79 | 128 | 210 | −1 |
| IBS | live | £310 | £79 | −£83 | 112 | 42 | 181 | −24 |
| NQ event fade | paper test | £135 | £35 | −£21 | 47 | 31 | 48 | 9 |
| NQ volatility breakout | paper | £129 | £33 | −£66 | −13 | 98 | 14 | 30 |
| Month-end rebalancing | paper, optional | £47 | £12 | −£41 | 17 | 19 | 13 | −3 |
| **3 live (£3,000)** | | **£1,846** | **£471** | **−£137** | 489 | 310 | 467 | 579 |
| **All 9 (£9,000)** | | **£4,533** | **£1,158** | **−£205** | 1,423 | 1,125 | 983 | 1,002 |

![P&L curves](research_2026-12-23_1k_each/pnl_curves.png)

*Corrected later the same day: IBS and month-end results were booked one trading day early. Totals are unchanged; some years and drops moved by a few £.*

Best combination, correlations and patterns: [FINDINGS_2026-12-23_best_mix.md](FINDINGS_2026-12-23_best_mix.md).

## Lucid, £1,000 kept for evaluations (ORB E prop mode, `lucid.py`)

$115 an evaluation, 2/2 MNQ, worst open loss counts. Started Jan 2023 it nets £12,209 (72 evaluations, 22 payouts), £7,383 of it in 2026. Any 12 months:

| Started in | Median | Worst | Best | Lost money | £1,000 used up |
|---|---|---|---|---|---|
| 2023–Nov 2025 | £1,517 | −£992 | £9,625 | 29% | 23% |
| 2018–21 | £311 | −£992 | £5,187 | 38% | 0% |
| Jun 2013–Jan 2018 | −£180 | −£361 | £322 | 96% | 0% |

## How each £1,000 was sized (fixed size, profits not reinvested)

- **IBS, ORB E, volatility breakout, event fade:** a £1,000 US Tech 100 CFD position. One MNQ contract is far too big for £1,000 (ORB E has fallen $7,164 on 1 MNQ).
  The intraday ones are charged 0.02% a round trip plus 0.5% FX on the P&L. **This CFD version of ORB E is not how it is traded today.**
- **BTC SFP+VOL:** the TradingView $10k test scaled to a tenth. **BB-B:** 0.5% (£5) at risk a trade. **Wick mix:** £250 a trade, 4 slots. **T3:** a third each QQQ, TLT, GLD, ISA costs.

## Read with care

- 2023–26 was a good stretch and several candidates were picked or tuned on part of it. ORB E lost in 2019 and over 2013–19 as a whole.
- BB-B: 3 of 139 trades made about 78% of its profit. It moves with SFP+VOL (monthly correlation 0.62).
- Worst drops use closed trades for BTC and the wick mix, so the combined drop would have been worse with open losses.
- Not included: currency moves, tax, BTC minimum order size (0.001 BTC). ORB E's last two weeks use an approximate entry price.
- Not checked against live fills.
