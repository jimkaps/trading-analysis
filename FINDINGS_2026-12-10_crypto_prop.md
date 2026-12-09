# BTC strategies on crypto prop-firm accounts (10 Dec 2026)

**Verdict: don't. Over Sep 2020 – Oct 2026, both BTC strategies lost money on crypto prop accounts in 30 of 40
setups. In 12-month windows, the median result is negative in all 24 setups tested. The few profitable setups
are tiny (≤ $180 a year) and rest on 1–4 challenges. Trade them on your own Phemex account instead.**

Scripts: `research_2026-12-10_scalping/crypto_prop_paths.py`, `crypto_prop_sim.py` (output
`crypto_prop_sim_output.txt`, `crypto_prop_sim_results.csv`).

## Why they don't fit

Prop accounts stop you at 3–6% total loss and 3–5% in a day, measured on open equity in real time. The BTC
strategies are trend bets: they win rarely but big, and in between they sit through long drawdowns.

| Strategy (Sep 2020 – Oct 2026) | Worst drawdown incl. open trades | Worst day | Units a year |
|---|---|---|---|
| SFP+VOL (live rules) | 20 risk units | 4 units | 23 |
| BB-B + VOL | 38 risk units (the trail to the middle band gives back a lot inside a bar) | 9 units | 33 |

To keep a 20-unit drawdown under a 6% limit, the risk has to be ≤ 0.3% a trade. At that size the 10% target
takes about 1.5 years (SFP+VOL makes ~23 units, ≈ 6–7% a year at 0.25% risk). At bigger sizes the accounts
breach before they pay.

## Rules used (UNVERIFIED)

The firms' own sites are blocked from this session. These come from 2026 reviews found by web search, which
disagree. Treat them as ranges.

| Name in the sim | Based on | Target | Daily loss | Max loss | Fee ($10k) | Split |
|---|---|---|---|---|---|---|
| breakout_1s | Breakout Classic 1-step | 10% | 3% (reset 00:30 UTC) | 6% static | $85 (reviews: $60–110) | 80% |
| hyro_1s | HyroTrader 1-step | 10% | 4% (00:00 UTC equity) | 6% static | $159 (reviews: $119–159) | 80% (70–80%) |
| hyro_2s | HyroTrader 2-step | 10% then 5% | 5% | 10% static | $159 | 80% |
| trail_1s | Crypto Fund Trader 1-phase style | 10% | 4% | 6% trailing | $120 (assumed) | 80% |

Weekend holding and bots are reported as allowed at all three firms (UNVERIFIED).

## How it was simulated

- Both strategies were rebuilt trade by trade on Binance BTCUSDT perp 4h bars. SFP+VOL uses the live
  TradingView rules (`sfp_vol_live.py`); BB-B + VOL uses the Pine twin (`bbb_vol_4h.py`), with shorts at half risk.
  Fees are 0.06% a side.
- Each account (challenge phase or funded) starts flat and only counts trades opened after it starts.
- Daily loss and max loss are checked on every 4h bar against the worst open equity inside the bar.
- A phase passes at the first 4h close at or above the target, after at least 5 days with a position open.
- When an account breaches, a new challenge is bought at once.
- Funded accounts pay out at each month end: 80% of the profit above $10,000, if it's at least $100.
- Fixed risk of r% of $10,000 a trade.

## Results

**Continuous run, Sep 2020 – Oct 2026 (6.2 years), one account at a time.** Range of net $ a year across the
four rule sets:

| Risk a trade | SFP+VOL | BB-B + VOL | Challenges bought (avg) | Pass rate |
|---|---|---|---|---|
| 0.25% | −$82 to +$179 | −$33 to +$50 | 3 | 42–56% |
| 0.50% | −$255 to −$56 | −$138 to +$91 | 7–11 | 17–62% |
| 0.75% | −$306 to +$9 | −$313 to −$109 | 15–17 | 30–34% |
| 1.00% | −$481 to −$280 | −$510 to −$306 | 24–25 | 33–36% |
| 1.50% | −$971 to −$460 | −$944 to −$466 | 42–47 | 29% |

- Only 10 of 40 setups ended positive. All 10 are at 0.25–0.75% risk, with 1–7 challenges, and the best
  made $179 a year.
- **12-month windows started every month (61 starts): the median is negative in all 24 setups.** At most
  27% of windows were profitable (BB-B on the 2-step at 0.75%).
- Funded accounts usually breached before or soon after the first payout. Passing tends to happen after a
  run of wins, and the drawdown that follows is deeper than the 6% cushion.

**For comparison, your own $10k account at the same fixed risk:** SFP+VOL at 0.5% makes $1,130 a year
(worst drop −10%); at 1%, $2,260 a year (−20%). BB-B at 0.5% makes $1,650 a year (−19%). No fees, no
breaches, and you keep 100%.

## Caveats

- Rules are unverified third-party figures. A firm with a much wider loss limit (10–15%) and no daily limit
  would change the answer, but I didn't find one in the search.
- Simplifications: the daily-loss reference is equity at the day boundary for every firm (Breakout uses
  balance); "trading days" counts days with a position open; BB-B's in-bar worst adds up the worst points of
  trades open at the same time; minimum days before a payout and leverage caps are not modelled.
- 2020–26 is a strong period for BTC trend. A weaker trend regime makes prop accounts worse, not better.
- Futures prop firms (Lucid, MFFU) don't list BTC perps, and they require positions to be flat at the close.

## Bottom line

Prop accounts pay for strategies with small, frequent wins and shallow drawdowns: intraday, like ORB E on
Lucid. The BTC strategies are the opposite. Keep them on Phemex and grow that account in steps, as the
action plan already says.
