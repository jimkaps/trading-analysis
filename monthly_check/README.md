# Monthly check

One command, once a month. It answers two questions:

1. **Should I still be trading each strategy?** It checks ORB E, IBS and the BTC bot against the written stop rules, and gives the T3 signal for the month.
2. **Am I getting what the rules say I should?** It matches your real trades one by one and lists the missed, extra and different ones.

It only reads public prices. It has no passwords and cannot place, change or close a trade.

## Each month

1. In the first days of the month, export your closed trades from Phemex, Trading 212 and Lucid.
2. Send them to Claude and say **"run the monthly check"**. Claude puts them into `my_trades.csv` and runs it.

To run it yourself:

```
pip install -r monthly_check/requirements.txt
python3 monthly_check/check.py             # last finished month
python3 monthly_check/check.py 2026-12     # a chosen month
```

`my_trades.csv` has the columns of `my_trades_example.csv`: strategy (BTC, IBS or ORB), opened, closed (blank if still open), side, entry, exit, profit, currency. Times are UK time, written like `2026-11-10 16:00`.

**Your trades stay private.** `my_trades.csv` and the reports are never uploaded, because this repo is public. So keep your own copy: a new cloud session starts without them. Only `ledger/`, the record of what the rules did, is saved here.

## Reading it

- **KEEP TRADING / STOP** follows the rules in `STRATEGIES.md`, "Monthly stop check". ORB E stops when it is further below its best than the stop level. IBS and BTC also need a losing 12 months.
- **Different** means your price move and the rules' differ by more than 0.25 points, or the exit time is clearly different.
- **Missed** and **Not in the rules** are the ones to look into first.
- The comparison uses price moves before fees. Your prices come from your broker and the rules' from Dukascopy or Phemex, so small gaps are normal.

## Limits

- ORB E and IBS use Dukascopy's Nasdaq-100 prices, not MNQ or Trading 212's own.
- Trades match on time, direction and result. Position size isn't checked.
- ORB E's record uses the 15:55 New York exit on early-close days up to November 2026, and 12:55 after that.
- BTC's record starts in December 2022 on Phemex prices. The stop level is lower than the 27 R in the 10 December study, which used Binance.
- Wick catcher results are the rules on Binance prices with no limit on open trades. They are for information: it has no written stop rule yet.
- If Dukascopy is missing a day, the report says so and that part isn't saved. Run it again later.

Tests: `python3 monthly_check/test_check.py`
