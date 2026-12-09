# ORB preset E: when to stop (10 Dec 2026)

Script: `research_2026-12-10_scalping/orb_e_stop_rule.py`. Output: `orb_e_stop_rule_output.txt`, `orb_e_stop_rule_mc.csv`.

## Verdict

**A stop rule is insurance, not a way to make more money.** On the real 2013–26 history, every rule would have
cost money: the bad years were mild (−$3.2k on 1 MNQ over 2013–19), and every rule missed part of the good
years that followed. A rule only pays if the edge goes away for good. Even then, the gain is mostly a smaller
worst case.

**Adopt one rule, checked once a month, for both the own account and Lucid prop mode:**

> **Stop** when ORB E (1 MNQ, paper ledger) is further below its peak than one "normal yearly swing".
> **Restart** when the paper ledger has won back half of that drop.

- The "normal yearly swing" is the standard deviation of daily P&L over the last 250 trading days × √250.
  It uses only past data and grows with NQ's price and volatility.
- Today it is about **$9,300 per MNQ**. Peak-to-now is $539 (30 Nov 2026), so the rule says **keep trading**.
- **Drop the old "5–6 evaluations in a row without a payout" rule.** Even when the edge is real, ORB E normally
  has a streak of about 16 evaluations without a payout somewhere in 10 years. The real 2020–26 run had 12 in a
  row. The old rule would have stopped you in June 2020 and again in November 2021, just before the best years.

## What was tested

All rules were fixed before any result was seen. There were 4 own-account rules, 4 evaluation-streak lengths and
2 prop gates. Each rule is checked at month end. While stopped, the strategy is paper-tracked and the same
measure decides the restart.

| Rule | Stop when | Restart when |
|---|---|---|
| A | last 12 months negative | paper 12 months positive |
| B | last 6 months negative | paper 6 months positive |
| **C** | **drawdown from peak > 1 normal yearly swing** | **paper ledger recovers half the drawdown** |
| D | A and C both true | as A |
| Prop | N evaluations in a row without a payout (N = 4, 5, 6, 8) | – |

The data is the Dukascopy Nasdaq-100 index at 1-minute resolution, Jul 2013 – Nov 2026 (2013–16 downloaded for
this test). Results are ORB E net daily P&L for 1 MNQ after costs (1.62 pts a round trip).

## 1. Real history (1 MNQ, $; stopped days count as zero)

| Rule | 2013–19 | 2020–26 | Total | Stops |
|---|---:|---:|---:|---:|
| Always on | −3,160 | 60,886 | 57,726 | 0 |
| A (12 months) | −2,369 | 51,872 | 49,503 | 10 |
| B (6 months) | −2,959 | 52,030 | 49,071 | 17 |
| **C (drawdown)** | **−1,044** | **52,968** | **51,924** | **2** |
| D (A and C) | −3,894 | 54,215 | 50,321 | 4 |

- Rule C stopped at the end of Dec 2013 and stayed off until Jul 2020, so it avoided almost all of the bad
  stretch. It then missed the first half of 2020 and February 2022, which cost about $7.9k of the good years.
- B (6 months) flips on and off 17 times and is the worst rule.

## 2. Ten-year Monte Carlo (1,000 paths per world, 1 MNQ)

The paths are block-bootstrapped from the 2020–26 daily P&L. The "2013–19 replay" world uses the bad years,
rescaled to today's volatility, and loses about $2k a year.

| World | 10-yr P&L, always on | Rule C: false alarm or stop in first 2 yrs | C vs always on | Worst 10%: always → C |
|---|---:|---:|---:|---:|
| Edge real (as 2020–26) | $83.6k | 24% | −$5.9k | $58.2k → $48.5k |
| Half the edge | $41.0k | 50% | −$10.5k | $14.9k → $4.0k |
| No edge | −$1.4k | 80% | +$0.7k | −$26.4k → −$14.4k |
| 2013–19 replay | −$18.0k | 87% | +$13.2k | −$41.8k → −$15.5k |

Other rules, edge real vs 2013–19 replay:

| Rule | False alarm in 2 yrs (edge real) | Cost if edge real | Saving in 2013–19 replay | Replay worst 10% |
|---|---:|---:|---:|---:|
| A | 33% | −$6.8k | +$10.1k | −$21.3k |
| B | 78% | −$14.0k | +$10.1k | −$22.0k |
| C | 24% | −$5.9k | +$13.2k | −$15.5k |
| D | 15% | −$3.5k | +$7.9k | −$25.0k |

- C gives the most protection: it cuts the bad-case loss by almost two thirds. It costs about 7% of ten years'
  profit if the edge is real.
- D is the cheapest rule but protects much less. If you would rather risk the bad case than give up profit, use D.
- If the edge has only halved, every rule costs money. A stop rule cannot tell "weaker" from "gone".

## 3. Lucid Flex 50K prop mode (2 MNQ, $1,200 daily cap in the evaluation)

| World | Longest no-payout streak in 10 yrs (median) | Net 10 yrs, always | Gated by rule C | Worst 10%: always → gated C |
|---|---:|---:|---:|---:|
| Edge real | 16 | $48.7k | $44.8k | $34.3k → $29.6k |
| Half the edge | 23 | $29.6k | $22.4k | $19.5k → $8.8k |
| No edge | 32 | $16.7k | $4.9k | $6.6k → −$1.2k |
| 2013–19 replay | 50 | $1.3k | −$0.8k | −$7.3k → −$2.9k |

On real history, prop mode made −$338 over 2013–19 and +$40.1k over 2020–26. Gated by C, it made −$176 and
+$36.6k.

- An evaluation-streak rule cannot work: long streaks are normal even with the full edge.
- In prop mode the downside is small, because a loss is mostly the $88 evaluation fee. The model even makes money
  with no edge, but that depends on Lucid keeping today's terms. Gating with rule C costs about $4k over 10 years
  if the edge is real, and it limits the bad case to about −$3k.
- So: follow rule C for prop mode too. If C says stop, stop buying evaluations and stop trading any funded
  account until it says restart. The real reason to keep paying for evaluations is that the edge is still there,
  and the paper ledger is the best measure of that.

## Monthly check (last trading day of each month)

1. Update the **paper ledger**: ORB E at 1 MNQ, every signal, whether you traded it or not. TradingView's strategy
   tester list of trades for preset E on MNQ is enough.
2. Note the ledger's highest-ever total and how far below it you are now.
3. If you are below the peak by more than the **normal yearly swing** (about $9,300 per MNQ today; recalculate it
   each January or after a big change in NQ volatility), **stop**: no new trades and no new Lucid evaluations.
4. While stopped, keep the paper ledger going. Note the drop on the day you stopped. **Restart** when the ledger
   has won back half of it.

## Caveats

- The data is the cash index, not futures, and the 2013–16 part is new. The earlier ORB work reported about
  −$2.1k over 2014–19. This run gives −$3.2k over Jul 2013 – 2019, from the same strategy code.
- The Lucid model takes each day's worst point as min(day's P&L, 0), which understates intraday drawdowns. The
  prop numbers are therefore optimistic.
- The bootstrap keeps month-long clusters but not regime changes, and real edges usually fade gradually.
  "Half the edge" is the most likely bad case, and no rule helps much there.
- The swing threshold rises with NQ's price, so recheck the dollar figure. Don't hard-code $9,300 for years.
