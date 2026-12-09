# 80% rule: TradingView check (8 December 2026)

**Verdict: no demonstrated edge. Do not re-test the 80% rule or retune it.**
Agrees with [the Python grid](FINDINGS_2026-12-03_80pct_rule_grid.md).

## Setup
`mp80_rule_strategy.pine`, Deep Backtesting, 1-minute, Dec 2023 - 8 Dec 2026, 1 micro contract,
$0.62 per contract per side, 2 ticks slippage. Trade lists: `market_profile/tv_check/` (`_v3`).

| Run | Trades | Net $ | Points/trade | Win % | PF | Max DD, close-to-close |
|---|---|---|---|---|---|---|
| A: MNQ, TPO, 2 x 30m closes | 165 | -1,007 | -3.05 | 58.8 | 0.91 | $2,677 |
| B: MNQ, Volume profile | 147 | -2,484 | -8.45 | 57.1 | 0.79 | $3,274 |
| C: MNQ, Touch | 298 | +3,619 | +6.07 | 41.6 | 1.15 | $3,057 |
| D: MES, TPO | 145 | +571 | +0.79 | 60.0 | 1.10 | $1,097 |
| E: MGC, 08:20-13:30 | 122 | -614 | -0.50 | 51.6 | 0.89 | $2,218 |

Run C is not a lead: 2025 made +$5,104, 2024 +$77, 2026 -$1,284. The Python grid has the same Touch
version on NQ 2023 - Nov 2026 at t = 0.66, and negative in 2013-19.

## Script fixes made during the check
1. Compile error: a ternary cannot return a tuple (now `if`/`else`).
2. Touch runtime error: an unfilled order is now cancelled outside the regular session.
3. Early-close days: positions ran past the halt and one order filled on the Sunday reopen. The script
   now has a list of CME equity-index early closes.

## Checks
- Three MNQ days (12 Nov, 18 Nov, 3 Dec 2026) followed the rules.
- Script levels were within 49 points of TradingView's built-in TPO (50-point rows), read by eye.

## Not done → all closed 9 Dec 2026

Scripts: `market_profile/mp80_tv_match.py` (Python vs TradingView, early-close rule, back-adjustment test) and
`market_profile/tv_trade_check.py` (holiday list, leaks past a halt, same-minute trades). Python data: Dukascopy
1-minute NQ, ES and gold for Nov 2023 – 8 Dec 2026 (`fetch_data.py` into `data/mp/*_tv.parquet`).

**1. Trade-by-trade match with Python: they implement the same rules.**

| Run | TradingView trades | Python trades | Same day | Same side | Same entry minute | P&L correlation on matched days | Exit type agrees | TradingView pts/trade (t) | Python pts/trade (t) |
|---|---|---|---|---|---|---|---|---|---|
| A: MNQ, TPO, 2 × 30m | 165 | 129 | 115 | 115 | 98 | 0.96 | 97% | −3.05 (−0.43) | −5.66 (−0.77) |
| C: MNQ, Touch | 298 | 310 | 264 | 260 | 168 | 0.90 | 95% | +6.07 (+0.90) | +2.27 (+0.39) |
| D: MES, TPO | 145 | 118 | 95 | 95 | 77 | 0.96 | 98% | +0.79 (+0.46) | +2.38 (+1.35) |
| E: MGC, 08:20–13:30 | 122 | 117 | 96 | 96 | 82 | 0.94 | 94% | −0.50 (−0.49) | −1.23 (−1.22) |

Where both take a trade they agree on the side every time (A, D, E) or almost (C: 260 of 264), and the P&L moves
together. The days only one side trades come from the data: TradingView uses CME futures, Python the Dukascopy
cash index / spot gold, so the value areas differ slightly and a borderline open lands inside one and outside the
other. No run reaches |t| = 1.4 on either side. Run B (volume profile) has no Python twin: Dukascopy index volume
isn't exchange volume. Matched trades: `market_profile/mp80_tv_match_run*.csv`.

**2. Holiday list: correct.** The script's 13:00 and 13:15 ET lists equal the CME rules for 2023–26 exactly (federal
holidays CME trades at 13:00; day after Thanksgiving, Christmas Eve Mon–Thu and 3 July before a weekday 4 July at
13:15). The one special day outside the rules, 9 Jan 2025 (Carter day of mourning, equity index halted 09:30 ET),
had no regular session and no trade. No trade in any run ends after the session end or on another day (checked
all 877). Gold isn't cut on holidays, and doesn't need to be: COMEX bars ran to 13:25 on those days. The lists end
in 2026; extend them only if the script is ever used again.

**3. Back-adjustment: TradingView's MNQ1! was not back-adjusted.** Futures entry price minus the Dukascopy index at
the same minute is +20 to +310 points in every quarter from 2023 Q4 to 2026 Q4: a carry basis that shrinks into
each expiry and jumps at the roll. Back-adjusted prices would sit about 1,000 points or more below the index in
2024. Unadjusted is right for intraday levels (`market_profile/mp80_tv_basis_runA.csv`).

**4. Early-close rule in Python: added, and it changes almost nothing.** Dukascopy prints flat candles after a CME
halt, which leaked into the trigger and yesterday's profile. With the halt applied, the runs change by one trade
each (A 128 → 129, C 309 → 310, D 119 → 118, E unchanged). The 2013–26 grid's verdict can't move by that.

**5. Trades closed in the entry minute.** On close triggers (A, D, E) both sides have a few target hits in the
entry minute (TradingView 8 / 4 / 3, Python 7 / 4 / 5). On Touch (C) TradingView has 10, nine of them stopped out
(−227 points in total), and Python has none. Python sets the stop beyond the fill minute's own extreme, so it can't
be hit in that minute; TradingView assumes price may make a new extreme after the fill. One-minute bars can't say
which is right. It's worth about 0.8 points a trade on Touch, against Python, and doesn't change the verdict.

**Verdict unchanged and now fully checked: no edge in the 80% rule. Closed.**
