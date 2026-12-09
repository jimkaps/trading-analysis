# Stop rules for IBS and BTC SFP+VOL (10 Dec 2026)

Script: `research_2026-12-10_scalping/stop_rules_ibs_btc.py`. Output: `stop_rules_ibs_btc_output.txt`, `stop_rules_ibs_btc_mc.csv`.
This test uses the same four rules as the ORB E study (`FINDINGS_2026-12-10_orb_stop_rule.md`), fixed before any
result was seen.

## Verdict

**For IBS and BTC, use the gentler rule D: stop only when both of these are true at a month end:**

> the last 12 months are negative **and** the strategy is further below its peak than one normal yearly swing.
> **Restart** when the paper ledger's last 12 months turn positive.

- **Why this differs from ORB E.** Both strategies have long, steady records, and neither has a losing stretch
  like ORB E's 2014–19. On the honest 15:50 data, IBS made money in 13 of 14 years. BTC SFP+VOL made money in every
  year from 2017 to 2026.
- **The cost of a stop rule.** Every rule costs money if the edge is still there. D costs the least: about 3–5% of
  ten years' profit. It also gives the fewest false alarms: a 1-in-10 chance of stopping IBS by mistake in the
  first two years, and about 1-in-5 for BTC.
- **What the rules buy.** No rule makes money on average, even when the edge is gone. All they do is make the worst
  outcomes less bad. So pick the rule that is least likely to stop you wrongly.
- **ORB E keeps rule C** (drawdown only). It has already failed for six years once, so it needs a quicker trigger.

## Where each stands now (30 Nov 2026)

| Strategy | Below peak | Normal yearly swing (stop level) | Last 12 months | Rule D says |
|---|---:|---:|---:|---|
| **IBS** (per £2,000 trade size) | £131 | £197 (≈ 10% of trade size) | **−£17** | **On, but on watch.** 12 months is already negative; a further ~£66 drop per £2,000 would trigger a stop |
| BTC SFP+VOL | 0 R (at a new high) | 26.6 R | +31.1 R | On |
| ORB E (rule C, 1 MNQ) | $539 | $9,300 | +$25,066 | On |

**IBS is in its weakest stretch since 2016.** 2026 is its first losing calendar year in the 15:50 data (−£42 per
£2,000). The last 6 months are −£92. A losing 12 months is uncommon but not rare: about 9% of 12-month stretches in
the simulations with the full edge, and 5% in the real 2013–26 record. That makes it a warning, not proof, and it
is the one to watch. The stricter 12-month-only rule (A) would
already say stop. Rule D waits for a deeper drop.

## IBS

The honest version uses the app rule, decided and filled at 15:50 NY, with Trading 212 costs, at £2,000 a trade,
from Jul 2013 to Nov 2026. It made £2,517 in total. 2026 is the only losing year.

| Rule | 2013–19 | 2020–26 | Total | Stops |
|---|---:|---:|---:|---:|
| Always on | 902 | 1,614 | 2,517 | 0 |
| A (12 months) | 875 | 1,439 | 2,314 | 5 (incl. 30 Nov 2026) |
| B (6 months) | 654 | 1,208 | 1,862 | 10 |
| C (drawdown) | 902 | 1,614 | 2,517 | never fired |
| **D (A and C)** | **902** | **1,614** | **2,517** | **never fired** |

There is also a long history from 1986 to Jun 2013, run on Yahoo ^NDX daily data and decided at the close. It is
**optimistic** (the close is known too late), and the pre-1993 high/low data is rough. The rule lost every year
from 1986 to 1992 except one, then made money from 1993 on.

| Rule | 1986–99 | 2000–13 | Total | Stops |
|---|---:|---:|---:|---:|
| Always on | 914 | 3,817 | 4,730 | 0 |
| A | 1,306 | 3,466 | 4,772 | 17 |
| B | 1,367 | 3,086 | 4,452 | 28 |
| C | 670 | 3,817 | 4,486 | 2 (off 1988 → mid-1998: missed the 1993–98 gains) |
| **D** | **1,522** | **3,817** | **5,339** | **3 (off Nov 1988 – Apr 1993: skipped the bad years)** |

**Ten-year Monte Carlo** (1,000 paths per world, £ at £2,000 a trade):

| World | 10-yr P&L, always | D: stopped in first 2 yrs | D vs always | Worst 10%: always → D | C vs always | Worst 10%: always → C |
|---|---:|---:|---:|---:|---:|---:|
| Edge real (2013–26) | £1,926 | 10% | −£64 | £1,332 → £1,229 | −£89 | → £1,193 |
| Half the edge | £980 | 32% | −£133 | £410 → £225 | −£190 | → £128 |
| No edge | £53 | 61% | −£22 | −£555 → −£486 | −£29 | → −£363 |
| 1986–2012 replay | £1,175 | 32% | −£146 | £513 → £300 | −£249 | → £165 |

## BTC SFP+VOL

The test uses the live rules (both legs) on Binance spot 4h data, Sep 2017 – Nov 2026: 612 trades, fees 0.06% a
side. The total is 227.7 R, an average of +0.37 R a trade. 1 R is one full risk amount, so it's 1% of the account
at 1% risk. Funding costs are not included.

| Rule | 2017–19 | 2020–26 | Total (R) | Stops |
|---|---:|---:|---:|---:|
| Always on | 57 | 171 | 228 | 0 |
| A | 27 | 171 | 198 | 1 (Sep–Nov 2018) |
| B | 46 | 132 | 178 | 4 |
| C | 16 | 171 | 187 | 2 (2018) |
| **D** | **27** | **171** | **198** | **1 (Sep–Nov 2018)** |

Every rule cost money on real history: the single stop in autumn 2018 missed the November 2018 crash, which SFP+VOL
traded short.

| World | 10-yr R, always | D: stopped in first 2 yrs | D vs always | Worst 10%: always → D | C vs always | Worst 10%: always → C |
|---|---:|---:|---:|---:|---:|---:|
| Edge real | 250 | 18% | −13 | 170 → 151 | −18 | → 143 |
| Half the edge | 123 | 48% | −24 | 47 → 22 | −35 | → 8 |
| No edge | −1 | 75% | −1 | −77 → −61 | 0 | → −44 |

## One monthly check for all three (last trading day of the month)

Keep a paper ledger for each strategy at a fixed size: ORB E at 1 MNQ, IBS at £2,000 a trade, and BTC in R. Count
every signal, whether you traded it or not.

| Strategy | Stop when | Restart when |
|---|---|---|
| ORB E | below peak by more than one yearly swing (≈ $9,300 per MNQ) | the ledger wins back half the drop |
| IBS | last 12 months negative **and** below peak by more than one yearly swing (≈ £197 per £2,000, ~10% of trade size) | the ledger's last 12 months turn positive |
| BTC SFP+VOL | last 12 months negative **and** below peak by more than one yearly swing (≈ 27 R) | the ledger's last 12 months turn positive |

The yearly swing is the standard deviation of daily P&L over the last year × √(days in a year). It moves with
volatility, so recheck it each January.

## Caveats

- The real data has no stretch where IBS or BTC lost for years, so the "edge gone" cases are simulated: the mean is
  halved or removed. In those cases stop rules only trim the worst outcomes.
- The IBS long history is optimistic: it decides at the close, uses rough early Yahoo data, and assumes today's
  Trading 212 costs back to 1986. Use it only to see when the rules would have fired.
- BTC uses spot prices with no funding. The live bot trades Phemex perpetuals with maker-first entries.
- Results are reported for all five choices (always on and four rules). Choosing D for IBS and BTC and C for ORB E
  is a judgement on how much each record can be trusted, not a result tuned to the data.
