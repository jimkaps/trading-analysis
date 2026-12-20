# Wick catcher mix: live paper bot

Paper only: reads Phemex's public trades, has no keys and no order code. Since 2026-12-20 it runs the mix "original + deep max 2"
($4,000 paper account, $1,000 a trade):
- original (ETH, SOL; `PAPER_TEST_WICK_CATCHER.md`): buy 2% below the last 1-minute price, sell at market after 60 traded minutes.
- deep (16 coins; `PAPER_TEST_WICK_DEEP.md`): buy 4% below the last 1-minute price, sell at the price before the drop, else at
  market after 120 traded minutes; at most 2 deep trades open.
13-20 Dec 2026 it ran the deep rule alone on 19 coins, max 5 (no trades): data kept in `data_deep5_until_20261220/`.
- Results: `ssh pi "~/wick_paper_bot/venv/bin/python ~/wick_paper_bot/bot.py --status"`
- Log: `ssh pi "tail -20 ~/wick_paper_bot/data/events.log"`; all trades: `data/trades.csv`; account value every 10 minutes: `data/equity.csv`
- Stop / start: `ssh pi "systemctl --user stop wick-paper"` / `start wick-paper`

Differences from the 1-minute paper test (`paper_tests/wick_deep_logger.py`): every live trade is used; moving or cancelling an
order takes 1 second, so a crash can fill more than 5; the 120-minute exit sells into the real order book.
While the bot is offline it opens nothing. Open trades are caught up from 1-minute bars when it is back.
Costs: 1 bp for each resting order, 6 bp for a market sell. Not modelled: funding, queue position, exchange outages.
`test_bot.py` replays the 4 December 2026 crash (PC only); last output `test_bot.log`.
