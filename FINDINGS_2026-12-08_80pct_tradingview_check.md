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

## Not done

Status 9 Dec 2026: left open on purpose. Python and TradingView both find no edge, and none of these items could
turn that into one ([FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md)).

- No trade-by-trade match with Python.
- The holiday list was not checked against the CME calendar.
- Back-adjustment setting of the TradingView data was not confirmed.
- Python does not yet apply the early-close rule.
- Trades closing within a minute of entry exist (entry close to the target); Python treatment unchecked.
