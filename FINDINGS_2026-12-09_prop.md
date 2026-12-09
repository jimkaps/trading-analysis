# Prop firm only, re-buying blown accounts: what makes money? (train 2018–22, unseen 2023–26, 9 Dec 2026)

*Sections 2 (MyFundedFutures vs Lucid), 3 (non-ORB strategies) and 4 (stop/target grids and a new intraday volatility breakout) were added the same day.*

**Verdict:** Yes, **ORB E** makes money at a prop firm in both periods, even after paying for every blown
account:
- **On NQ at 2 MNQ:** about $3.1k a year in 2018–22 and $5.5k in 2023–26.
- **On ES at 4 MES:** about $4.4k and $8.3k.
- **Every monthly start** of either setup made money.
- **Against random direction** (the same trades with a random side), real E won in 92–100% of the draws.

Nothing else tested works at a prop firm:
- The daily volatility breakout lost in every version.
- Gold ORB lost in training.
- Running NQ and ES together in one account at bigger size blew it too often.

**The catch:** Lucid's cheap $88 evaluation resets do part of the work. With resets at $88, even *random* trading
nets about $0.3–1.8k a year in the model. If the price is $150 or more, random trading loses while E still makes
money, so the edge is real. But it depends on the account price, and Lucid can change its terms.

Simulator: the repo's Lucid Flex 50K model (`.claude/skills/trading-research/scripts/lucidflex_sim.py`).
Several of its rules are unconfirmed ([VERIFY] in `references/prop-firms.md`). Scripts:
`split_2018_2023/prop_grid.py` and `prop_check.py`. Tables: `results/prop_grid.csv` and `prop_check*.csv`.

## Set-up

- **Policy:** start an evaluation; if it fails or the funded account is breached, buy a new one straight away.
  After 5 payouts the account moves on and a new evaluation starts.
- **Evaluation:** daily take-profit of $600 per MNQ-equivalent, to satisfy the 40% best-day rule.
- **Breaches:** each day's **worst open loss** is measured from 1-minute data, so accounts that touch the floor
  intraday are counted as blown. The older prop runs understated this.
- **Runs:** a run starts every month (every 2–3 months for the random controls). Net = payouts received − fees,
  per year.
- **Candidates:** only intraday strategies. IBS holds overnight, and the BTC bot isn't on a futures prop firm.

## Results ($88 resets, floor locks on payout request)

| Strategy, size | Net a year 2018–22 (median / worst start) | Net a year 2023–26 (median / worst start) | Evaluations bought a year | Random side, same size, 2023–26 |
|---|---|---|---|---|
| **ORB E NQ, 2 MNQ** | **$3,140 / $1,990** | **$5,550 / $4,600** | 13–18 | $1,780 (beaten 92%) |
| **ORB E ES, 4 MES** | **$4,420 / $2,810** | **$8,280 / $5,640** | 18–19 | $1,720 (beaten 100%) |
| ORB E ES, 6 MES (best in training) | $5,240 / $3,040 | $6,370 / $3,980 | 27–34 | $870 |
| ORB E NQ, 1 MNQ | $790 / $450 | $1,910 / $1,290 | 5–7 | $500 |
| ORB E NQ, 3 MNQ | $2,350 | $4,260 | 22–37 | about −$650 |
| ORB E NQ 1 MNQ + ES 2 MES, one account | $5,110 | $5,520 | 9–17 | — |
| ORB E NQ 3 MNQ + ES 6 MES, one account | $1,480 | **−$2,010** | 52–73 | — |
| ORB E gold, 1–3 MGC | **−$80 to +$100** | $250–2,890 | | (no edge in training) |
| Daily volatility breakout NQ / ES (any size) | −$270 to −$4,250 | −$330 to −$5,520 | | |

Notes on the table:
- **Size matters more than anything.** At 2 MNQ or 4 MES, E blows accounts often but earns enough in the good
  runs to pay for them. At 3 MNQ or 6 MES (or 3 MNQ + 6 MES combined), the extra blow-ups eat the gains.
- **The volatility breakout fails** because its losing days are big and come in runs, so the $2,000 drawdown goes
  quickly.

## How much the account price matters (2023–26 medians, $ a year)

| Reset price | ORB E NQ 2 MNQ | ORB E ES 4 MES | ORB E ES 6 MES | Random side (NQ 2 MNQ / ES 4 MES) |
|---|---|---|---|---|
| $88 (coupon) | 5,550 | 8,280 | 6,370 | +1,780 / +1,720 |
| $150 | 4,410 | 7,060 | 4,130 | +180 / −230 |
| $250 | 2,600 | 5,100 | 520 | −2,490 / −2,940 |

Training (2018–22) at $250: NQ 2 MNQ $1,060, ES 4 MES $1,560, ES 6 MES $470. ES 4 MES is the most robust
choice. Turning off the "floor locks at a payout request" rule (unconfirmed) changed results by less than $1k a
year.

## What this means

1. **ORB E at moderate size is a genuine prop-firm earner** in both periods, beating random direction. It holds at
   any reset price up to at least $250, but most comfortably at the coupon price.
2. **Use 2 MNQ, or 4 MES on ES. Don't go bigger.** ES E did as well as NQ E or better in prop mode. Its daily
   swings are smaller relative to the $2,000 drawdown, so it blows fewer accounts for each payout.
3. **Budget for many restarts:** about 13–19 evaluations a year (about $1.1–1.7k a year at $88). That is the
   normal cost of the method, not a sign it is failing.
4. **Stop rule (from earlier work):** pause after 5–6 evaluations in a row without a payout, or 12 losing months.
5. **ES ORB E has not been traded or forward-tested by you.** On an own account it is weaker than NQ E (unseen
   0.038% a trade, t 1.6). Paper-trade it or run it on one account before scaling.

## Caveats

- **Lucid's funded-account rules are not confirmed:** payout size, split, floor lock and real-time breach
  checking. Ask Lucid support before relying on them. If Lucid raises prices or tightens payouts, profits shrink
  quickly (see the price table).
- **The random-direction result is a warning.** At $88 the firm's terms make even coin-flip trading look
  profitable in the model. Treat any profit at that price as partly a subsidy that can disappear.
- **Data:** NQ/ES/gold intraday data are CFD index quotes, not futures. Fills assume stop orders fill at the level
  plus the stated slippage (MNQ 1 pt, MES 0.5 pt, MGC $0.3 a round trip, plus $1.24 commission).
- **ORB E itself was a hindsight pick** (ranked 37th of 630 ORB settings in training). The random-direction
  comparison shows its prop profit isn't just luck, but expect less than the 2023–26 figures.
- **Variants:** 7 strategy set-ups × 3 sizes, plus 4 set-ups × 3 prices × 2 floor rules. Random controls:
  20 draws × 3 sizes on NQ, and 6–12 draws for each of the 24 price checks.


---

# 2. MyFundedFutures vs Lucid (added 9 Dec 2026)

**Verdict:**
- **MFFU Builder 50K also makes money with ORB E in both periods**, beating random direction. It earns somewhat
  less than Lucid Flex in training and about the same unseen.
- **MFFU Rapid 50K** made good money in 2023–26 but **little or nothing in 2018–22** on NQ, so it is less reliable.
- **MFFU Pro 50K is the worst fit:** it often lost in training. Avoid it.
- **Lucid Flex is still the best firm for E.**
- **Unlike Lucid at $88, random trading does not make money at MFFU**, so MFFU's profits come from E's edge, not
  from cheap resets.

Engine: the repo's multi-firm model, `prop_firms.py`, with plan rules read from the firms' sites on 23 Nov 2026.
It covers:
- per-minute drawdown checks, including MFFU Rapid's intraday trailing drawdown in funded accounts;
- Builder's $1,000 daily loss limit;
- the Tier 1 news rule (flat around CPI, jobs and FOMC) on Rapid and Pro;
- payout buffers, gaps between payouts, splits, and the number of payouts before live.

No daily take-profit in evaluations. Lucid Flex is re-run in the same engine so the comparison is like for like.
Its numbers differ a little from section 1 because of the evaluation cap and the ATR definition. Script:
`split_2018_2023/prop_mffu.py`. Table: `results/prop_mffu.csv`.

Size is written as evaluation / funded contracts.

## ORB E on NQ (MNQ), net per year after all fees (median start; worst start in brackets)

| Plan | Best size in training | 2018–22 | 2023–26 | Random side 2018–22 / 2023–26 | Evaluations a year |
|---|---|---|---|---|---|
| **Lucid Flex 50K** | 3/3 | **$5,130** ($3,100) | **$3,740** ($2,540) | $200 / −$20 | 15–24 |
| Lucid Flex 50K | 2/1 | $2,800 ($1,680) | $3,660 ($3,060) | $170 / $440 | 10–13 |
| **MFFU Builder 50K** | 3/2 | **$2,790** ($1,770) | **$4,230** ($2,770) | $200 / $70 | 17–21 |
| MFFU Builder 50K | 2/1 | $2,300 ($1,300) | $4,410 ($3,110) | $180 / −$280 | 7–8 |
| MFFU Rapid 50K | 2/1 | $800 ($450) | $4,760 ($3,960) | −$330 / −$800 | 8–14 |
| MFFU Pro 50K | 2/2 | $1,750 ($810) | $650 (−$290) | −$960 / −$1,420 | 13–18 |

## ORB E on ES (MES)

| Plan | Best size in training | 2018–22 | 2023–26 | Random side 2018–22 / 2023–26 | Evaluations a year |
|---|---|---|---|---|---|
| **Lucid Flex 50K** | 6/6 | **$6,450** ($4,110) | **$9,660** ($5,910) | $850 / −$690 | 28 |
| Lucid Flex 50K | 4/4 | $6,440 ($4,040) | $6,440 ($4,020) | −$130 / −$530 | 16–17 |
| **MFFU Builder 50K** | 4/4 | **$4,660** ($2,900) | **$4,300** ($2,670) | $60 / −$980 | 9–17 |
| MFFU Rapid 50K | 4/4 | $1,430 ($740) | $5,430 ($3,100) | −$610 / −$750 | 19–21 |
| MFFU Pro 50K | 2/2 | $130 (−$780) | $2,390 ($1,280) | −$1,080 / −$630 | 6–7 |

Other points:
- The size picked in training for MFFU Builder (NQ 3/2, ES 4/4) made money from every monthly start in both
  periods. It beat random direction in 90–100% of draws.
- **MFFU Rapid on NQ lost money in 2018–22 at most sizes** (−$1,950 to +$800). Its intraday trailing drawdown and
  the news rule cost more in choppier years. 2023–26 flattered it.
- **MFFU Pro:** the news rule, 14-day payout wait, 80% split and $1,000 minimum payout together leave too little.
  Pro lost in training at 3/3 on NQ and at every size above 2/2 on ES.

## What this means

1. **If you use MFFU, use Builder 50K:** 2/1 or 3/2 MNQ on NQ, or 4/4 MES on ES. Expect about $2.3–4.7k a year,
   depending on size and period, after re-buying accounts.
2. **Lucid Flex remains the first choice.** It is ahead in training on both markets (NQ $5.1k vs $2.8k; ES $6.4k
   vs $4.7k) and about level or ahead unseen.
3. **Running both firms at once** (one account each, same trades) roughly adds the two incomes, because each
   firm's fees and payouts are separate. But the accounts will win and blow on the same days. Whether trading
   the same strategy at two firms is allowed hasn't been verified: check both firms' terms first.
4. **Avoid MFFU Pro.** Treat Rapid as a bet that 2023–26 conditions continue.

## Caveats (MFFU)

- **The rules are from 23 Nov 2026 and some are assumptions:**
  - Rapid: no payout cap is assumed.
  - Builder: a "qualifying day" is assumed to be any winning day.
  - MFFU's sim accounts merge into one live account when you are picked for live.

  Recheck the plan pages before buying.
- **The 2018–19 news dates** (for Rapid and Pro) were typed in from memory of the official calendars. They may
  be off by a day here and there.
- **Everything else is as in section 1:** CFD index data, E was a hindsight pick, and fills are at the stop level
  plus slippage.
- **Variants:** 4 plans × 5 sizes × 2 markets, each with 10 random-direction draws.


---

# 3. Non-ORB strategies under funded rules (added 9 Dec 2026)

**Verdict:** None of the three best non-ORB intraday candidates makes reliable money at Lucid Flex or MFFU
Builder. Each made a little in 2018–22 and lost or broke even in 2023–26. The reason is speed: they earn too
slowly relative to the $2,000 trailing drawdown. They need months to make the $3,000 target while ordinary losing
runs blow the account. **For prop accounts, ORB E remains the only strategy in the repo that works.**

The candidates are the only non-ORB intraday rules from this week's research that were positive in both periods.
Their rules were fixed earlier and were not re-tuned here. IBS and the BTC bot can't be used, because both hold
positions overnight and the firms require you to be flat at the close.

| Strategy | Own account, per contract a year: 2018–22 → 2023–26 | Best prop result 2018–22 | Same set-up 2023–26 | Random direction 2023–26 |
|---|---|---|---|---|
| **A. NQ noise-band momentum** (published intraday momentum: long/short when price leaves its usual range from the open, checked every 30 min) | $1,815 (t 1.7) → $1,665 (t 0.9) per MNQ | MFFU Builder 3 MNQ: +$990 | **−$1,580** (Lucid 3 MNQ −$850) | −$310 to +$420 |
| **B. ES pivot R1 breakout** (stop 0.25 ADR, target 0.5 ADR) | $650 (t 2.2) → $200 (t 0.5) per MES | Lucid 6 MES: +$1,650 | +$505 (Builder 6 MES +$150) | −$420 to −$515 |
| **C. NQ prior-week-high breakout** (stop 0.25 ADR) | $300 (t 0.9) → $350 (t 0.7) per MNQ, about 30 trades a year | Lucid 3 MNQ: +$320 | −$210 | −$165 |

Net per year after all fees, median monthly start; sizes 1–3 MNQ or 2–6 MES; evaluations bought again after every
failure. Full table: `results/prop_other.csv`. Script: `split_2018_2023/prop_other.py`.

## Why ORB E works at a prop firm and these don't

- **Noise-band momentum** earns about $1,700 a year per MNQ on an own account, but its worst day is −$1,000. Its
  losing runs often reach −$2,000 before it gets to +$3,000, so most evaluations fail. In 2023–26 it bought
  2–17 evaluations a year and got almost no payouts.
- **The level breakouts** trade too rarely and earn too little per trade. On ES pivot R1, an evaluation takes
  about a year to pass at 6 MES. The payout rules (5 days of $150 or more at Lucid; buffers at MFFU) are hard to
  meet at that pace.
- **ORB E** has large trend days that can pass an evaluation in a couple of weeks, and its losses are capped by
  the stop. That profit-to-drawdown shape is what the prop rules reward.

## What this means

- **Don't move prop accounts to any of these.** Keep ORB E on Lucid Flex, with MFFU Builder as the second firm.
- **For a second strategy beside E, the requirement is:** an intraday rule that makes about $3,000 before it
  loses $2,000, at a size the account allows. Nothing among the ~110,000 rules tested on this split meets it
  except ORB E.
- **Noise-band momentum is a reasonable own-account idea,** but it is weak unseen (t 0.9).

## Caveats

- **The random-direction control mirrors each day's path** (the same timing, the opposite side). It does not
  re-apply stops, so it is rough for B and C.
- **C was rebuilt long-only** (breakouts from below), whereas the levels pick also allowed shorts from above.
- **Same data and rule caveats as sections 1–2.**


---

# 4. Stop / target grids judged on prop profit, and a new method (added 9 Dec 2026)

**Verdict:**
- **New stops and targets did not rescue** noise-band momentum or the two level breakouts. Their best training
  settings were no better than what random direction achieves with the same grid, and they fell apart in 2023–26.
- **One new method passed every check: an intraday volatility breakout on NQ.**
  - At 09:30, place a buy-stop 0.3 × yesterday's RTH range above the open and a sell-stop the same distance below.
  - Take the first one hit. Stop 0.15 × ADR, target 1 × ADR (or none), flat at 15:55.
  - At 3 MNQ on Lucid Flex it netted **$4,640 a year in 2018–22 and $3,280 in 2023–26**.
  - On the unseen years it beat all 20 random-direction runs.
- **It is a cousin of ORB** (a breakout away from the New York open), and its profits come in lumps. Treat it as a
  paper-trade candidate, not a replacement for E.

Script: `split_2018_2023/prop_tpsl.py` (grids), `ana_prop_tpsl.py` (picks), `prop_tpsl_check.py` (unseen-period
luck and overlap with E). Tables: `results/prop_tpsl*.csv`, `prop_tpsl_check.txt`.

## The grids (each × size 1–3 MNQ or 2–6 MES × Lucid Flex 50K / MFFU Builder 50K)

| Strategy | Grid |
|---|---|
| A. NQ noise-band momentum | Daily stop none / $150 / $250 / $400 per MNQ × daily take-profit none / $200 / $400 / $800 |
| B. ES pivot R1 breakout | Stop 0.1–0.4 × ADR × target 0.25–1.0 × ADR or none |
| C. NQ prior-week-high breakout | Stop 0.1–0.4 × ADR × target 0.25–1.0 × ADR or none |
| D. NQ intraday volatility breakout (new) | k 0.3 / 0.5 / 0.7 × stop 0.15 / 0.25 / 0.4 ADR × target 0.5 / 1.0 ADR or none |

**Luck control:** the whole grid re-run with a random side each day, with stops and targets re-applied. That
gives the best training profit chance can produce from this many settings.

## Results (net a year after all fees, median monthly start)

| Strategy, plan | Training pick (size) | 2018–22 | 2023–26 | Best training result with random sides |
|---|---|---|---|---|
| A noise band, Lucid | day stop $150, day TP $200 (3 MNQ) | $2,870 | $1,290 | **$2,980** (random did better) |
| A noise band, MFFU Builder | day stop $150, day TP $400 (3 MNQ) | $3,350 | **−$545** | $1,690 |
| B ES pivot R1, Lucid | stop 0.25, target 1.0 ADR (6 MES) | $2,770 | **−$300** | $2,330 |
| B ES pivot R1, MFFU Builder | stop 0.25, target 1.0 ADR (6 MES) | $2,360 | $80 | $1,680 |
| C NQ week high, Lucid / Builder | stop 0.4 ADR (3 MNQ) | $510 / $150 | $60 / −$195 | $520 / $105 |
| **D intraday vol breakout, Lucid** | **k 0.3, stop 0.15, target 1.0 ADR (3 MNQ)** | **$4,640** | **$3,280** | $4,010 |
| **D intraday vol breakout, MFFU Builder** | k 0.3, stop 0.4 ADR, no target (3 MNQ) | $2,690 | $1,340 | $2,620 |
| D, MFFU Builder (plateau pick) | k 0.3, stop 0.15 ADR, no target (3 MNQ) | $2,440 | $2,440 | |

**The luck control matters here.** With random direction, the best training setting already makes $1.7–4.0k a
year at these firms. Picking the best of many settings, plus the firms' payout structure, makes even coin-flipping
look good in a backtest. A–C don't beat that.

## Why D is worth noting

- **On the unseen years, the same settings with random direction** made a median of −$555 (Lucid) and −$300 to
  −$560 (Builder). The real picks beat all 20 random runs.
- **The whole D grid did better than random in 2023–26:** 68–70% of settings made money, against 16–26% with
  random sides.
- **On its own account at 1 MNQ:** about 210–240 trades a year, 27% winners. It earned $9.80 a trade (t 2.4) in
  2018–22 and $11.90 a trade (t 1.7) in 2023–26, which is about $2,300 → $2,500 a year. The no-target version
  earned $3,200 a year unseen.

**Its weaknesses:**
- **Lumpy profits.** By year at 1 MNQ:
  - 2018 +$1.4k
  - 2019 +$0.5k
  - 2020 −$1.3k
  - 2021 +$2.9k
  - 2022 +$8.2k
  - 2023 −$0.8k
  - 2024 +$0.5k
  - 2025 +$2.7k
  - 2026 +$7.4k

  Most of the money came in two big years (2022, 2026), and some years lost.
- **It conflicts with ORB E.** Both trade on most days, and they take opposite directions 49% of the time. Firms
  treat opposite positions across accounts as hedging, so **don't run D at the same firm as E.** Their daily P&L
  correlation is only 0.05, so at a different firm, or on an own account, they would complement each other.
- **It was found in this search:** one of 4 strategies × 2 plans × 3 sizes, and its own grid of 27 settings. It
  beat the luck controls, but expect less than the backtest.

## What this means

1. **No new stop/target settings make A–C prop-worthy.** Drop them.
2. **D (intraday volatility breakout) is the first non-E rule on this split to pass the prop checks.** The next
   step is a paper trade, or one cheap evaluation at a firm where E isn't running.
3. **Keep E as the main prop strategy.** If you add D, the cleanest set-up is: E at Lucid Flex, D at MFFU Builder
   (k 0.3, stop 0.15 ADR, no target, 3 MNQ). That way the two never hold opposite positions at the same firm.
   Check that both firms allow it.

## Caveats

- **Same data and rule caveats as sections 1–3:** CFD index data, fills at the stop level plus 1 pt slippage, and
  unconfirmed payout rules.
- **Variants:** A 16, B 20, C 16, D 27 settings, × 3 sizes × 2 plans × 2 periods. Random-side grids: 3 draws.
  Unseen-period random checks: 20 draws per pick.


## P&L and correlation with ORB E and IBS (added 9 Dec 2026, `split_2018_2023/vb_pnl.py`, `results/vb_pnl.txt`)

Own-account P&L. The volatility breakout (VB) and ORB E are at 1 MNQ; IBS is at £2,000 a trade (≈ $2,500).
VB trades: `results/vb_trades_tg1.csv` and `vb_trades_notg.csv`.

| Year | VB (target 1 ADR) | VB (no target) | ORB E | IBS | VB + E + IBS |
|---|---|---|---|---|---|
| 2018 | 1,361 | 1,852 | 1,617 | 61 | 3,040 |
| 2019 | 458 | 473 | −1,773 | 233 | −1,083 |
| 2020 | −1,281 | −1,322 | 4,459 | 351 | 3,529 |
| 2021 | 2,856 | 2,666 | 610 | 38 | 3,504 |
| 2022 | 8,202 | 8,616 | 11,503 | 640 | 20,345 |
| 2023 | −838 | −434 | 5,259 | 23 | 4,444 |
| 2024 | 478 | 501 | 4,371 | 135 | 4,985 |
| 2025 | 2,657 | 2,757 | 10,460 | 454 | 13,571 |
| 2026 (to 13 Nov) | 7,431 | 9,508 | 17,557 | 117 | 25,104 |

| 2018–26 | $ a year | Worst drawdown | Sharpe | Months positive |
|---|---|---|---|---|
| VB (target 1 ADR) | 2,395 | −3,186 | 0.94 | 62% |
| VB (no target) | 2,765 | −2,768 | 0.97 | 61% |
| ORB E | 6,072 | −7,228 | 1.03 | 59% |
| IBS | 230 | −232 | 1.00 | 56% |
| ORB E + IBS | 6,302 | −7,232 | 1.07 | 59% |
| **VB + ORB E + IBS** | **8,697** | **−7,109** | **1.33** | 60% |

**Correlation (2018–26):**
- **VB vs ORB E:** 0.04 daily and 0.13 monthly. They trade opposite directions on 49% of the days both trade.
  On E's worst 5% of days, VB averaged +$152.
- **VB vs IBS:** 0.01 daily and −0.06 monthly.
- **ORB E vs IBS:** 0.10 daily and 0.25 monthly.

Adding VB to E + IBS raised profit by about $2.4k a year at the same worst drawdown, and lifted the Sharpe from 1.07
to 1.33. In 2023–26 alone the monthly correlation of VB with E was higher (0.22).


## Funded-account P&L year by year (added 9 Dec 2026, `split_2018_2023/vb_funded.py`, `results/vb_funded.txt`)

One continuous run from January 2018, buying a new evaluation after every failure or blown funded account.
Net = money received (after the split) − evaluation fees. "Own account" is the same trades with no firm.

| Year | Lucid Flex 50K, 3 MNQ, target 1 ADR: evals / payouts / net | MFFU Builder 50K, 3 MNQ, no target: evals / payouts / net | Own account, 3 MNQ (Lucid version) |
|---|---|---|---|
| 2018 | 2 / 2 / +$1,322 | 2 / 1 / +$786 | +$4,083 |
| 2019 | 1 / 2 / +$1,096 | 0 / 0 / $0 | +$1,373 |
| 2020 | 5 / 0 / −$441 | 5 / 1 / +$960 | −$3,844 |
| 2021 | 1 / 3 / +$2,846 | 2 / 1 / +$1,416 | +$8,568 |
| 2022 | 3 / 7 / +$11,629 | 1 / 4 / +$6,308 | +$24,607 |
| 2023 | 4 / 0 / −$353 | 4 / 0 / −$368 | −$2,514 |
| 2024 | 6 / 0 / −$529 | 7 / 0 / −$644 | +$1,435 |
| 2025 | 9 / 3 / +$1,672 | 8 / 0 / −$736 | +$7,970 |
| 2026 (to 13 Nov) | 7 / 4 / +$5,961 | 0 / 4 / +$6,400 | +$22,292 |
| **Total** | **38 / 21 / +$23,203** | **29 / 11 / +$14,123** | +$63,971 |

Smaller sizes, total 2018–26:

| Size | Lucid Flex 50K | MFFU Builder 50K |
|---|---|---|
| 1 MNQ | +$8,521 (7 evals) | +$8,602 (3 evals) |
| 2 MNQ | +$15,843 (19 evals) | +$13,053 (15 evals) |

Net a year across monthly start dates (median / worst), 2018–22 → 2023–26:

| Plan, size | 2018–22 | 2023–26 |
|---|---|---|
| Lucid 3 MNQ | $4,640 / $3,016 | $3,278 / $1,726 |
| Lucid 2 MNQ | $3,214 / $2,056 | $2,563 / $1,424 |
| Builder 3 MNQ | $2,435 / $1,722 | $2,438 / $1,181 |
| Builder 2 MNQ | $2,124 / $1,441 | $2,185 / $1,314 |

**Points to note:**
- **Funded accounts paid out about a third of the own-account profit.** The payout caps (at most $2,000 and 50% of
  profit at Lucid; a buffer at MFFU) and the account resets eat the big trend years.
- **There are long dry spells.** At Lucid 3 MNQ, 2023–24 meant 10 evaluations and no payouts (−$880). At MFFU,
  2023–25 cost about $1,750 with no payouts. The money then came in bursts (2022, 2026).
- **This is about as much as ORB E earns in the same engine** (Lucid 3/3: $5,130 → $3,740 a year; Builder 3/2:
  $2,790 → $4,230), and it is almost unrelated to E day to day. But it trades opposite to E on half the days, so it
  needs a different firm.

### Prop firm vs own money (`split_2018_2023/vb_prop_vs_own.py`)

The same volatility-breakout trades at 3 MNQ, run three ways. All figures are after costs and fees. In the prop columns,
blown accounts are re-bought and the totals are payouts after the split minus evaluation fees.

| Year | Own money | Lucid Flex 50K | MFFU Builder 50K |
|---|---|---|---|
| 2018 | +4,083 | +1,322 | +786 |
| 2019 | +1,373 | +1,096 | 0 |
| 2020 | −3,844 | −441 | +960 |
| 2021 | +8,568 | +2,846 | +1,416 |
| 2022 | +24,607 | +11,629 | +6,308 |
| 2023 | −2,514 | −353 | −368 |
| 2024 | +1,435 | −529 | −644 |
| 2025 | +7,970 | +1,672 | −736 |
| 2026 (to 13 Nov) | +22,292 | +5,961 | +6,400 |
| **Total** | **+63,971** | **+23,203** | **+14,123** |
| Worst fall from a peak | −9,557 | −1,499 | −1,748 |
| Cash at risk | margin plus the drawdown | evaluation fees only ($3,352, 38 evals) | fees only ($2,668, 29 evals) |

![prop vs own](split_2018_2023/results/vb_prop_vs_own.png)

- **Own money made about 2.8× Lucid and 4.5× MFFU**, but it needs about $10k you can afford to see fall from a peak.
  It also needs more than $10k in the account, and it fell for most of 2023–25.
- **The prop route keeps about a third of the profit.** In return the worst case is the fees. Its curve is flat
  rather than falling in bad years, because a blown account costs only the reset.
- **A sensible order:** prove it at a prop firm first (separate from ORB E). Move it to your own money only if
  2027 behaves like the backtest.

### Cutting the down time (`split_2018_2023/vb_downtime.py`, `vb_downtime_check.py`, `vb_downtime_chart.py`)

Down time here means the longest stretch from an equity high to the next new high. I tried a fixed list of changes,
judged on 2018–22 first and then checked on 2023–26. Each filter was also compared with 200 random skips of the same
share of trades. Figures are at 1 MNQ, own money.

| Change | 2018–22 $/yr | longest flat | 2023–26 $/yr | longest flat | vs random (unseen) |
|---|---|---|---|---|---|
| None (base) | 2,310 | 634 d | 2,504 | 521 d | — |
| **Only after a narrower-than-average day** (prior range < its 20-day avg) | 1,819 | **359 d** | **2,633** | **247 d** | better than 92–100% |
| Trade with the 200-day trend | 1,640 | 411 d | **−205** | 822 d | failed |
| Trade with the 50-day trend | 1,507 | 411 d | 1,084 | 653 d | chance |
| 14-day ADR above its 100-day average | 1,363 | 608 d | 1,018 | 682 d | chance or worse |
| Only after a wider-than-average day | 491 | 733 d | −129 | 1,029 d | worse |
| No entries after 10:30 | 2,237 | 605 d | 3,351 | 261 d | strong unseen, but no help in training |
| Break-even stop after +1R / +2R | 1,752 / 2,328 | 525 / 472 d | 2,375 / 1,701 | 365 / 1,057 d | mixed |
| Equal-risk sizing | 1,750 | 608 d | 1,464 | 518 d | smaller falls, same flat time |

- **The narrow-day filter is the one that works.** It is an old, published idea (quiet days tend to be followed by
  moves), not something dug out of this data. It had the shortest flat spell in training and kept that in the unseen
  years. Neighbouring settings (10–40 day average, 0.8–1.2 × threshold) mostly shorten the flat spells too. The
  stricter NR4/NR7 versions trade too rarely. It keeps 59% of the trades, about 11 a month.
- **Own money, 3 MNQ, 2018–26:** $58.1k vs $64.0k unfiltered. The worst fall is −$6.4k vs −$9.6k, and the longest flat
  spell is 359 days vs 634. In 2023–26 it made slightly more ($30.7k vs $29.2k).
- **Funded accounts gain less.** Lucid makes $15.4k vs $23.2k and MFFU Builder $11.9k vs $14.1k. The longest spell
  without a payout gain is still about 809 days (it was 996 and 1,152). Prop rules already cap the falls, so the
  filter mainly removes trades.
- **The 200-day trend filter shows why the random check matters.** It looked best in training on profit ÷ drawdown,
  then lost money unseen.
- **Running it next to ORB E and IBS** cuts the flat time to 365–387 days over 2018–26, and to 171–182 days in 2023–26.
  The portfolio, more than any filter, is what smooths the ride.

![down time](split_2018_2023/results/vb_downtime.png)
