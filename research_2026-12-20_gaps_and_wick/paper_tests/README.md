# Paper-test loggers

Three scripts that run the frozen plans on public prices and write down every paper trade. **Paper only:** no keys, no
accounts, no order code, no alerts.

| Script | Plan | Scored on | Log |
|---|---|---|---|
| `wick_logger.py` | `../PAPER_TEST_WICK_CATCHER.md` | Phemex ETH + SOL, 1-minute bars | `wick_log/fills.csv` |
| `wick_deep_logger.py` | `../PAPER_TEST_WICK_DEEP.md` | Phemex, 19 coins, 1-minute bars | `wick_deep_log/trades.csv` |
| `event_fade_logger.py` | `../PAPER_TEST_EVENT_FADE.md` | MNQ 5-minute bars (Yahoo front month) | `event_fade_log/events.csv` |

Needs Python 3.9+ and the `tzdata` package. Run from this folder.

## Commands (same three for each script)

- `python wick_logger.py start`: sets the start date, once. Default tomorrow, or give a future date (`2026-12-15`).
  A past date or a second start is refused.
- `python wick_logger.py update`: catches up from the last run. Safe to repeat.
- `python wick_logger.py status`: results so far, and whether a stop or keep rule has been reached.

**How often:** weekly is fine. The scripts replay price history, so nothing has to run all day.
**The event fade needs an update at least once a month:** Yahoo drops 5-minute bars after 60 days and they cannot be
recovered. The wick logger can catch up after any gap.

## How the plans were turned into code

- Wick: a fill needs price 1 bp through the limit; sell at the close 60 bars after the fill minute; 7 bp costs.
- Wick: Binance fills are also confirmed trade by trade, about a day later (`trade_check`). Phemex has no free trade
  history, so its fills rest on 1-minute bars.
- Wick: the plan does not say what happens at fill 60 if the average is zero or negative. The script says STOP.
- Deep wick: trades that fill in the same minute take the 5 portfolio places in the plan's coin order. Every fill counts for
  the average, also those without a place. An update takes about 3 minutes for a week or two of prices.
- Deep wick: scoring uses the date that all coins have reached, so one stuck coin holds back the "too rare" check.
- Wick: "too rare" is first checked 12 months after the start.
- Event fade: if stop and target are both touched in one 5-minute bar, it counts as the stop (as in the backtest).
- Event fade: holes in MNQ bars are filled from NQ=F (same price) and shown as CHECK DATA in `status`.
- Event fade: the research CFD (Dukascopy) is logged next to it for comparison and never scored.
- Funding and exit slippage beyond the assumed costs are not modelled.

## Checks

`test_wick_deep.py` does the same for `wick_deep_logger.py` (about 2 minutes). Last output: `test_wick_deep.log`, all pass.

`test_loggers.py` compares both scripts with the backtests (needs the research environment; takes 10+ minutes):
`sh ../deep/recent_regime/code/run.sh test_loggers.py`. Last output: `test_run.log`.
