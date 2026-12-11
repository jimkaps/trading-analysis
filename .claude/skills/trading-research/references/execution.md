# Execution: Phemex fees, maker entries and the bot

Source: `execution/` and `ACTION_PLAN_2026-12-01.md` on `jimkaps/trading-analysis` main.
The research used Binance BTCUSDT perp trades (Dec 2022 – Oct 2026,
about 2 billion, as 1-second bars) and Phemex 1-minute bars.

## The headline

Maker-first entries on the SFP+VOL bot gain +$1.33 a trade (0.034%) at 1% risk on $10k, and
the gain is positive in every year 2023–26. On the user's TradingView trades that is $7,970 →
about $8,370 over Dec 2022 – Nov 2026. The gain scales with account size. No new strategy is
worth building; execution and sizing are the levers.

## Maker-first entry rule

1. At the signal bar's close, post a post-only limit 1 tick better than the close.
2. If it isn't filled after 60 s (300 s was no better), send a market order for the rest.
3. **Never skip the trade.** Missed trades are the best ones, and skipping lost 0.07–0.08% a
   trade.

| Gain vs a market order, % a trade | 2023–24 | 2025–26 | Fill rate |
|---|---|---|---|
| BB60, 60 s | +0.017 | +0.020 | 74% |
| SFP, 60 s | +0.043 | +0.035 | 92% |
| VOL, 60 s | +0.017 | +0.037 | 74% |

- **Adverse selection costs about 0.02–0.03% a trade:** filled trades are worse than missed
  ones.
- **Rule of thumb: gain ≈ (taker fee − maker fee) − 0.025%.** At Phemex base fees (0.01% /
  0.06%) that is about 0.035%. At a 0.03% gap it is close to zero, so a fee discount is
  worth as much as all order tactics combined.
- **Entering exactly at the bar close is not free:** other bots' bar-close flow moves the
  price 1–3 bp in the breakout direction within 5–30 s.

## Bot checklist (`execution/bot/README.md`)

| Point | What to do |
|---|---|
| Drop-in module | `maker_entry.py`: `MakerEntry(exchange, "BTC/USDT:USDT", timeout=60, params={"posSide": "Long"})`, then `res = entry.enter("buy", qty, ref_price=signal_close)` |
| Stop placement | From the actual average fill (`res.avg_price`), not the signal close |
| Stop trigger | Last price (`triggerType: ByLastPrice`); Phemex defaults to mark price |
| Partial fills | The unfilled rest goes as one market order |
| Fill confirmation | After the cancel, wait until Phemex confirms the limit order is finished before the market order (an out-of-date read could double the position); wait for the market fill too. Unconfirmed after ~30 s → `EntryUnsettled`, check by hand |
| Stale reference price | > 30 bp from mid → join the best bid/ask instead |
| Post-only rejection | Re-price once at best bid/ask, then market ("cancelled" or "rejected" status) |
| Order-query lag | Retry `fetch_order` for about 10 s |
| Trailing stops | Place the new stop before cancelling the old one; check every minute that a live stop exists and re-place it if not |
| Exits | Drop a position from the bot's state only after its exit order went through; retry failed time exits |
| Account mode | Hedge mode (posSide Long/Short), so SFP and VOL halves don't net off |
| Logging | `trades_journal.jsonl`: maker qty, taker qty, `bp_vs_close`, events |
| Leverage | 3× or lower (the live bot runs at about 5×) |
| Before real money | `--live --testnet` for a few entries; check that orders are post-only, the fallback fires after 60 s, and stops have the right trigger and direction |
| Keep or revert | After about 30 live entries, the average fill vs the 4h close minus fees should beat a market order; if not, switch back |

The Phemex parameter names (`timeInForce: PostOnly`, `triggerPrice`/`triggerDirection`,
`posSide`) come from ccxt 4.5's Phemex adapter source. They have not been tested against an
authenticated account.

`sfp_vol_bot.py` is a full reference bot (paper mode by default). It is a rebuild, not the
user's production bot, so prefer swapping the one entry call in their own bot. Since 9 Dec 2026 it uses the
live rules (close vs EMA200, Wilder ATR, stop ratcheted to close − k × ATR at each 4h close only; signals match
`sfp_vol_live.py` on 16,946 of 16,948 checks). Before that it trailed from the highest high every minute, which
makes the SFP leg ~0R instead of +0.38R (`FINDINGS_2026-12-09_gaps.md`, sections 1 and 6).

On 1 Dec 2026 a review fixed six order-handling bugs (merged to main from `ccr-1177ec3b-z5h09d`): a possible
double entry after a cancel, an unconfirmed market fill, a "rejected" order costing a 60 s wait
(all in `maker_entry.py`), and, in the reference bot only, a stop lost after one failed trail, a
failed time exit leaving an unprotected, untracked position, and entries 61 s late instead of 3 s.
Tests: `test_maker_entry.py` (15) and `test_sfp_vol_bot.py` (19).

## Funding

Funding is about 0.002% a trade on BB60 (10 h median hold) and about 0.02% on SFP/VOL
(33–43 h). Longs pay 0.02–0.13% and shorts receive 0.02–0.04%. It comes with the signal, so
there is nothing to optimise.

## Logging fills on every strategy

The backtests assume 2 ticks on MNQ and 0.05–0.06% on BTC, and only live logs show whether a
strategy is leaking. For each order, record:
- signal time and price;
- order type and price;
- fill price and time;
- fee.

The bot's journal does this for BTC. For ORB E and IBS, do it by hand or in a sheet. The IBS
assistant app already logs fills and fees and compares real costs with the backtest.
