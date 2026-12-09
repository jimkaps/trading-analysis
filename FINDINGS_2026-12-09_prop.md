# Prop firm only, re-buying blown accounts: what makes money? (train 2018–22, unseen 2023–26, 9 Dec 2026)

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
