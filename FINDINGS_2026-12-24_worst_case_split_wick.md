# Suggested five: worst case, money split, is the wick catcher fading? (24 Dec 2026)

**Verdict:** put about half as much in the wick catcher as in the others (of £5,000: £1,125 each in IBS, BTC SFP+VOL, ORB E and T3, £500 in the wick catcher). Be ready for a
£400 drop in a normal bad spell and £800–900 if everything goes wrong at once. The wick catcher still earns the same per trade, but gets far fewer chances.

Scripts in `research_2026-12-23_1k_each/`: `worst_case.py`, `stress.py`, `wick_fade.py` (download), `wick_report.py`.

## 1. Worst case (£1,000 in each, 10,000 random years built from 30-day blocks of 2023–26)

| If the strategies keep… | Typical year | Bad year (1 in 20) | Losing years | Typical worst drop | 1-in-20 worst drop |
|---|---|---|---|---|---|
| all of the backtest profit | £903 | £408 | 0% | −£203 | −£311 |
| **half of it (planning case)** | **£450** | **−£49** | **7%** | **−£254** | **−£420** |
| a quarter | £218 | −£273 | 25% | −£303 | −£537 |
| none | −£12 | −£506 | 52% | −£382 | −£685 |

- **With the recommended split** (section 2), planning case: typical year £400, 1-in-20 bad year −£100, losing years 10%, 1-in-20 worst drop −£404. All at once: about −£800.
- Blocks of 7 or 60 days give similar results (losing years 8% and 5% in the planning case).
- **The simulation only knows 2023–26, a good stretch.** Worst drops over longer histories: IBS −£110 (2016–26), ORB E −£251 (2017–26), T3 −£129 (2016–26), BTC −£78 (since Dec 2022),
  wick −£312 with open trades. All at once: about −£880. IBS alone lost about 21% in 2001–02.
- Not covered: an exchange failing, missed exits, a coin that never bounces.

## 2. Money split (£5,000; seen on 2023–24, checked on 2025–26)

| Split | £ a year 23–24 / 25–26 | Worst drop 23–24 / 25–26 | Smoothness (Sharpe) 23–24 / 25–26 | Profit per £ of drop beats, 25–26 |
|---|---|---|---|---|
| Equal | 936 / 901 | −203 / −298 | 3.2 / 2.3 | 75% of 1,001 splits |
| **Half in wick** | 783 / 861 | **−143 / −193** | 2.8 / 2.0 | **99%** |
| Double IBS, half wick | 724 / 782 | −152 / −191 | 2.8 / 1.9 | 97% |
| Equal weekly swing | 829 / 789 | −184 / −253 | 3.2 / 2.2 | 78% |
| Best 23–24 smoothness (£2,000 wick) | 1,222 / 927 | −373 / −632 | 3.7 / 2.9 | 19% |
| Best 23–24 profit (all wick) | 2,166 / 1,223 | −850 / −1,561 | 3.3 / 3.2 | 0% |

- Half in the wick catcher gave up about £95 a year and cut the worst drop by about a third in both halves. Tuning finer than that is not worth it.
- **Caveat:** the wick catcher's bad day (10 Oct 2025) was known when these splits were written down, and it drives much of the 2025–26 drop.
- Loading up on the wick catcher looked best in 2023–24 and then had by far the worst drops.

![P&L of the recommended split](research_2026-12-23_1k_each/split_curve.png)

## 3. Is the wick catcher fading?

Both rules rebuilt on Binance 1-minute bars with the 13 Dec simulator, 19 coins, no cap on open trades, 7 bp costs.

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to Nov) |
|---|---|---|---|---|---|---|---|
| Deep rule: trades (days with a trade) | 248 (67) | 594 (106) | 107 (38) | 173 (53) | 245 (41) | 103 (21) | 74 (28) |
| Deep rule: average a trade | 1.90% | 2.06% | 1.82% | 1.97% | 2.05% | 0.75% | 2.30% |
| Original rule (ETH, SOL): trades | 110 | 228 | 135 | 98 | 69 | 62 | 33 |
| Original rule: average a trade | 0.93% | 1.55% | −0.10% | 0.56% | 0.83% | 0.76% | 1.14% |

- **Fewer chances:** the deep rule went from 418 trades in 2023–24 to 177 in 2025–26 (−58%), the original from 167 to 95.
- **Profit per trade has not clearly changed:** deep 2.02% → 1.40%, but the 90% range of the change is −2.5 to +0.9 points. 2025 is low because of one crash (worst open loss −73%).
- It earns in bursts: the three best days made 33–69% of the deep rule's yearly profit, and in 2025 more than all of it.
- **Plan on £100–120 a year from £500, not the £170 of 2023–26 as a whole.** Trades come back when markets get wild, together with the big open losses.
- Stop looking for it to grow: raising the size to make up for fewer trades only raises the crash risk.
