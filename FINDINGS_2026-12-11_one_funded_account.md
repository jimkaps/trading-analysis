# Findings, 11 Dec 2026: one 50K funded account, which method? (your 211/205 London ORB vs ORB E and the rest)

Scripts and outputs: [`research_2026-12-11_one_funded_account/`](research_2026-12-11_one_funded_account/).

**Verdict:** with only one funded account, trade **ORB E at 2 MNQ in the evaluation and 2 MNQ funded**
(Lucid Flex 50K). It beat every other method in both test periods and from its worst start date. Your 211/205
London ORB works, but earns about half as much at its best size and fails when sized up. Mixing methods in one
account gives no reliable gain; running each strategy in its own account does add up.

## Set-up

- **Data:** the same Dukascopy NQ 1-minute data (Jul 2013 – Nov 2026) for every intraday rule, 1 pt + $1.24 a round
  trip.
- **Your rule, rebuilt** (`london_stream.py`):
  - range = the ten 5-minute bars from 02:30 to 03:20 ET;
  - entry on the next bar's open after the first 5-minute close outside it, until 12:00 ET;
  - stop 211 / target 205 points from the fill (stop first if both hit in one bar);
  - flat at the 15:55 bar close.
- **Rebuild check:** it matches TradingView's deep backtest of `london_bo_v3.pine` (filter off):
  - May 2019 – Nov 2026: 1,953 trades, +$35.3k vs TradingView 1,898 trades, +$36.1k;
  - 2022–26 by year: +10.5k / +11.7k / +7.0k / −2.6k / +8.7k vs +9.6k / +11.4k / +8.7k / −2.6k / +8.2k.
- **ORB E** recomputed with the same code as the 9 Dec streams, plus each trade's worst open loss (`e_mae.py`):
  +$57.1k vs +$55.1k in the saved stream (the data runs to a slightly later date). Worst open loss per MNQ:
  median −$93, 5th percentile −$566, worst −$1,824.
- **Account model** (`one_account2.py`): Lucid Flex 50K as in `funded_vs_own.py`:
  - $115 evaluation, $3k target, 40% consistency, $2k end-of-day trailing drawdown locking at +$100;
  - payouts 50% of profit, at most $2k, 90% split;
  - re-buy after every failure;
  - **new:** the account also blows if the day's worst open loss touches the floor.
- **Worst open loss used for each method:**
  - real per-trade values for your rule and ORB E;
  - the stop distance for ORB15 and the event fade (slightly pessimistic);
  - the day's closing loss for the volatility breakout (no intraday data saved; this flatters it).
- **Method:** size picked on 2018–22, then checked on 2023–26 and 2013–17. Net is per year after all fees,
  median over monthly start dates, worst start in brackets.

## Results

| Method, eval/funded MNQ | 2013–17 | 2018–22 | 2023–26 | 12-month windows 2019–26: median / % losing |
|---|---|---|---|---|
| **ORB E 2/2** | −$190 | **$4,900 ($2,900)** | **$6,000 ($4,600)** | $750 / **20%** |
| ORB15 3/3 | −$160 | $4,100 ($2,400) | $4,600 ($480) | $700 / 28% |
| Your 211/205, 3/2 | −$540 | $3,000 ($1,700) | $2,100 ($720) | $1,640 / 29% |
| Your 211/205, 2/1 | −$310 | $1,500 ($830) | $2,100 ($710) | $1,840 / 33% |
| Your 211/205, 4/4 (best in 2018–22) | −$740 | $7,200 ($4,300) | **−$570** | −$1,880 / 66% |
| Volatility breakout 4/4 (*flattered*) | −$100 | $7,300 ($4,600) | $1,800 ($880) | −$320 / 59% |
| Event fade 2/2 | −$40 | $460 | $60 | −$120 / 92% |

ORB E and your rule at each size (`sizes.txt`):

| Size | ORB E 2018–22 / 2023–26 | Yours 2018–22 / 2023–26 |
|---|---|---|
| 1/1 | $1,720 / $3,050 | $740 / $1,240 |
| 2/1 | $2,980 / $3,940 | $1,490 / $2,060 |
| 2/2 | **$4,900 / $6,030** | $1,790 / $1,000 |
| 3/2 | $1,790 / $12,600 | $3,010 / $2,080 |
| 3/3 | $1,180 / $12,390 | $6,720 / $1,800 |

## What this means

1. **Choose ORB E at 2/2.** It is the only setting that is best in training and still best on the unseen years,
   with the fewest losing 12-month windows.
2. **Your rule and E are nearly the same trade:** same range and the same days, daily correlation 0.59. Pick one.
   E's stop follows the daily range and it has no fixed target. Your 205 target cuts off the big trend days, and the
   fixed 211 stop doesn't adapt (2025: yours −$2.6k at 1 MNQ, E +$8.6k).
3. **Your rule's one advantage:** a capped loss (about $425 per MNQ). E's worst open loss has reached about $1.8k per
   MNQ, so at 2 MNQ one bad trade can blow the account. The model counts that, and E still wins.
4. **Don't size up on one good period:** your rule at 4/4 and E at 3/3 both looked best on one period and failed on
   the other.
5. **One account with several methods** (`one_vs_many.py`, end-of-day model): adding the event fade, the breakout or
   ORB15 to E moves results by noise in either direction. **Separate accounts** per strategy add up (E alone
   $5.1k → $11.8k/yr; E + breakout + fade $10.0k → $15.0k/yr), as found on 9 Dec.

## Caveats

- Every method lost money in 2013–17. At a prop firm this costs only the fees ($100–700 a year), but the edge is a
  post-2018 regime.
- The Lucid rules are from notes and are not confirmed. This model doesn't move an account to live after 5 payouts.
- The volatility breakout has no intraday breach check, so its row is too kind.
- Python only. TradingView can't simulate prop-account rules; each strategy's trades were matched to TradingView
  earlier.
- **To re-run:** the Dukascopy `.pkl` files in `~/work/nq-es-edge-search/data/idx` were written by pandas 3. Run the
  scripts with pandas ≥ 3 (`pip install "pandas>=3" numpy numba pyarrow`) in this order: `london_stream.py`,
  `e_mae.py`, `one_account2.py`, `sizes.py`, `one_vs_many.py`.
