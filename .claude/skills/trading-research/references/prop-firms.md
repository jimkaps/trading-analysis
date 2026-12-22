# Prop firms: Lucid Trading and MyFundedFutures

Lucid's own rule pages could not be reached from cloud sessions. The rules below come from
third-party summaries (Nov 2026) and the user's own dashboard screenshots (15 Nov 2026).
Items marked [VERIFY] conflict between sources, so treat every number as a parameter. Before
giving the user advice that depends on a [VERIFY] item, say it is unconfirmed and suggest
asking Lucid support.

## Lucid Flex 50K

### Evaluation
- Start balance $50,000. Target $3,000 profit.
- Consistency: best day ≤ 40% of total profit. Usually at least 3 trading days.
- Drawdown: $2,000, trailing the highest end-of-day balance.
- Fail → reset (≈ $88 with a coupon) and carry on.
- No optional daily loss limit (leave it off).

### Funded (sim) account
| Parameter | Value | Confidence |
|---|---|---|
| start_balance | 50,000 | high |
| initial_mll (max loss limit) | 2,000 | high |
| lock_level (floor ceiling) | start + 100 = 50,100 | high (matches the dashboard "Minimum Balance") |
| min_profit_day | $150 | dashboard shows it (sources say 100–250 by size) |
| qualifying_days_needed | 5 per payout cycle | medium |
| payout_min | $500 | medium [VERIFY] |
| payout_max | min(50% of cycle profit, $2,000) | medium [VERIFY] |
| profit_split | 90% to the trader | medium [VERIFY] (one outlier says 80%) |
| max_payouts_per_account | 5, then moves toward live | medium |
| consistency rule / daily loss limit / payout buffer | none on funded Flex | medium [VERIFY] |

### Drawdown floor
- End-of-day trailing. Initial floor = 48,000.
- At each session close: `peak = max(peak, closing_balance)`, then
  `floor = max(floor, min(peak − 2000, 50100))`.
- The floor never moves down and stops at 50,100 (reached when the peak is ≥ 52,100).
  Intraday swings don't move it.
- A breach is assumed to be checked in real time: if the balance including open-trade P&L
  touches the floor, the account closes. [VERIFY]
- **A payout request locks the floor at 50,100 immediately**, even if the trailing floor was
  lower. The user's account showed the floor at exactly 50,100 after the first request, when
  the trailing floor would have been about 49,800. Sources disagree on whether this happens
  at request or at approval. [VERIFY]
- Cushion = balance − floor. A payout lowers the balance but not the floor, so it **shrinks
  the cushion**: cushion after = balance − payout − 50,100.

### Payout eligibility
1. At least 5 days in the cycle with net P&L ≥ $150.
2. The cycle's net P&L is above 0.
3. The amount is between the minimum and the maximum.
4. The account is not breached, and the amount leaves the balance above the floor.

After an approved payout the cycle counters reset and payouts_taken goes up by one.

### Payout timing advice
- Don't request while the cushion is thin. Wait until it covers several losing days of the
  strategy's typical size.
- Request after a strong run, not at the minimum. Fewer, larger payouts leave more room.
- The user's account on 15 Nov 2026: balance $50,418, floor $50,100, cushion $318. The last
  losing days were about −$415 on 1 MNQ, so one more would breach it. Ask for current figures.

### Simulating it
Use `scripts/lucidflex_sim.py`:
- Feed it daily net P&L (and optionally each day's worst intraday P&L).
- It runs evaluations, funded accounts, payouts and breaches with the parameters above.
- It reports evaluations bought, passes, payouts, fees and net cash.

## Preset E in Lucid prop mode (the user's current plan)

- **Evaluation:** 2 MNQ, with a $1,200 daily take-profit. No day can exceed 40% of the
  $3,000 target, so one big trend day can't push the pass out to $6,000+.
- **Funded:** 2 MNQ, no cap, because E's profit comes from its big days.
- **Results, net per year after fees** (starts every 2 months): 2020–26 $7,270 typical,
  $6,075 worst; 2014–19 +$2,728 (prices scaled ×4.5). It needed 96 evaluations over 2020–26.
  Quote a range instead (22 Dec 2026): other runs gave $4,292 (2018–22), $7,959 (2023–26) and about $5,800 for one
  continuous account in 2020–26; at actual prices 2013–19 lost $338 in total. Roughly $4–8k in years when E works.
- **With random direction** the plan still nets about +$2.2k/yr in the model. That is
  Lucid's cheap resets and 90% payouts at work, and it lasts only while Lucid keeps these terms.
- **When to stop (10 Dec 2026):** Stop when ORB E's 1-MNQ paper ledger is further below its peak than one normal yearly swing (stdev of daily P&L over 250 days × √250; ≈ $9,300 per MNQ in Dec 2026); restart when the ledger wins back half the drop. Checked monthly; covers own account and Lucid (stop buying evaluations too). The old "5–6 evaluations without a payout" rule is dropped: a 16-evaluation streak is normal with a real edge (`FINDINGS_2026-12-10_orb_stop_rule.md`). The rule costs ~$4k per 10 years in prop mode if the edge is real
  and caps the bad case at about −$3k.

## Cross-account rules

- Running opposite positions on two accounts is usually banned as hedging. The user's London
  ORB and E are opposite on 13% of days, so keep both Lucid accounts on the same strategy.
- Copying the same strategy across firms: check each firm's terms; this hasn't been verified.

## MyFundedFutures (MFFU)

- When selected for live, the trader's sim funded accounts merge into one live account. The
  other sims go dormant; you can't trade sim and live at the same time or decline the move.
- More than one live account is only by request to the risk manager, for high performers
  with a long live record. The Builder plan caps it at one.
- MFFU Pro fits preset E worst of the plans modelled, because of its news rule.

## Crypto prop firms (10 Dec 2026, `FINDINGS_2026-12-10_crypto_prop.md`)

- Rules from 2026 third-party reviews only (firm sites blocked from cloud sessions; UNVERIFIED): Breakout
  Classic 1-step 10% target / 3% daily / 6% static, $60–110; HyroTrader 1-step 10% / 4% / 6%, 2-step 10%+5% /
  5% / 10%, $119–159, 70–80% split; Crypto Fund Trader 1-phase 10% / 4% / 6% trailing. Weekend holds and bots
  reported allowed.
- Simulated SFP+VOL and BB-B + VOL (`crypto_prop_sim.py`): 30 of 40 setups lose, median 12-month result negative
  in all 24. Their drawdowns (20–38 risk units with open P&L) need ≤ 0.3% risk to survive 6%, and then the 10%
  target takes ~1.5 years. **Verdict: keep the BTC strategies on the user's own Phemex account.**
- Train 2018–22 / unseen 2023–26 with blown accounts re-bought (`FINDINGS_2026-12-09_prop.md` section 2,
  `split_2018_2023/prop_mffu.py`): Builder 50K profits in both periods (second to Lucid Flex), Rapid only in
  2023–26, Pro loses in training. Random direction nets about $0 at MFFU, unlike Lucid at $88.
