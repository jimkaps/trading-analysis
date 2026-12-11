# Action plan, 1 Dec 2026: what to do differently

Based on the execution and microstructure research of 30 Nov – 1 Dec 2026 (`execution/`):
[maker vs taker entries](execution/FINDINGS_2026-11-30_execution.md), [deeper search for small-trade
edges](execution/FINDINGS_2026-11-30_deep_search.md) and [the maker-entry bot](execution/bot/README.md).

**Bottom line:** no new strategy is worth building. The money is in executing the current strategies
better and in scaling the most robust one carefully. Stop searching for short-term BTC signals at retail
speed: 9 more ideas were tested and only one (the wick catcher) survived, and it is small.

## Do now

### 1. Phemex SFP+VOL bot: maker-first entries (≈ 1 hour of work)

- **Change:** replace the market entry with `MakerEntry.enter()` from `execution/bot/maker_entry.py`: a
  post-only limit 1 tick better than the 4h close; if it hasn't filled after 60 s, send a market order
  for the rest. Never skip a trade. Keep the stops and exits as they are.
- **Three checks in the bot while you're there:**
  - set the stop from the **actual average fill price**, not the signal close;
  - stops should trigger on **last price** (Phemex defaults to mark price; the backtest uses last);
  - if it trails the stop, it should place the new stop **before** cancelling the old one; the other way
    round, one failed request leaves the position with no stop (the reference bot had this bug until 1 Dec).
- **Worth:** +$1.33 a trade (0.034%), positive in every year 2023–26. On your TradingView trades,
  $7,970 → about $8,370 over Dec 2022 – Nov 2026 (+5%). Scales with account size.
- **Before real money:** run a few entries with `--live --testnet` and check the journal: orders show as
  post-only, the fallback fires after 60 s, stops have the right trigger and direction.
- **Keep it only if it works live:** after ~30 live entries, the average fill vs the 4h close (logged as
  `bp_vs_close`) minus fees should beat a market order. If not, switch back.

### 2. Log every fill, on every strategy

For each order: signal time and price, order type and price, fill price and time, fee. The backtests assume
costs (2 ticks on MNQ, 0.05–0.06% on BTC); live logs are the only way to see whether a strategy is leaking.
The bot's `trades_journal.jsonl` does this for BTC; do the same by hand (or in a sheet) for ORB E and IBS.

### 3. Check the Phemex fee tier

The maker gain ≈ (taker fee − maker fee) − 0.025% (the cost of adverse selection). At Phemex base fees
(0.01% / 0.06%) that's ~0.035% a trade; at a 0.03% gap it's close to zero. Any fee discount
(volume tier, token, referral) is worth as much as all the order tactics combined.

## Do differently

| Before | Now | Why |
|---|---|---|
| Market entries on the BTC bot | Maker first, market fallback after 60 s | +0.02–0.05% a trade in every test |
| (would have been tempting) skip the trade if the limit doesn't fill | **Never skip**: always fall back to market | Missed trades are the best ones: skipping lost 0.07–0.08% a trade |
| Entering exactly at the bar close is "free" | It costs 1–3 bp of crowd flow from other bar-close bots, on top of the fee | Measured on every 1h/4h close 2023–26; one more reason for maker entries |
| Searching for new intraday BTC signals | Stop; spend the time on execution and sizing | Hour of day, order flow, funding times, carry, cross-exchange gaps: all fail after costs or are luck |
| Trusting a strong in-sample result | Always check a later period | Best hours of 2023–24 had t = 4.2 and lost in 2025–26 |

## Optional: try only if it's cheap to add

### 4. Wick catcher (small forward test)

- **Rule:** every minute, keep a post-only buy 1.5% below the previous 1-minute close; when it fills, sell at
  market 15 minutes later. No stop (stops made it worse in every test). One position at a time.
- **Evidence:** positive in 2020–22 (+16 bp a trade, never used to pick it), 2023–24 (+61) and 2025–26
  (+23), and on Phemex's own data (+33). Fills confirmed on 1-second data.
- **Weaknesses:** a few big wicks make most of the profit; fills are getting rarer (162 in 2020, 15 in
  2025, 3 in 2026 to Oct); single trades have lost 12–17% on crash days.
- **Size:** so that a 15% loss on one trade doesn't matter, e.g. $1–2k per trade ($150–300 worst case).
- **Stop the test if** after ~30 fills the average is below +10 bp, or total losses exceed 3× one trade's
  worst case. The 1% version fills ~3× as often (+15–20 bp) and gives a faster answer.
- **Skip it** if adding it to the bot is a lot of work: it's worth $150–500 a year at best.

### 5. SFP pull-back filter (test before using)

**Tested 9 Dec 2026 on the live rules: rejected** ([FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md), section 7).

In the rebuild, taking SFP signals only after a 5 bp pull-back within 5 minutes added ~+0.2% a trade in both
2023–24 and 2025–26. That's a change to the signal, and the rebuild isn't your exact bot, so test it on the
real "BTC 4h SFP+VOL" Pine script before trading it.

## Bigger lever: scale what already works

- **IBS (phone-app rule)** is the most robust edge in the whole repo: no losing year 2013–26, held across
  QQQ 2001–26 and SPY / IWM / DIA. It earns little only because the size is small (£2k ≈ +£180/yr).
  Follow the existing plan (30-day £500 trial, £2k if real costs ≤ 0.05% a trade), and after that raise
  size in steps only once live results over ~6 months match the backtest within the cost assumption.
- **ORB E, Lucid prop mode:** unchanged; the work there is discipline in following the process in
  STRATEGIES.md, not new signals.

## Don't do

- Cash-and-carry (long spot / short perp): 9.1% (2024) → 2.0% (2026) on capital, below cash rates now.
- Trading the hour of day, funding-settlement timing, order-flow imbalance, Phemex–Binance gaps, or the
  bar-close flow itself: all smaller than costs or not repeatable.
- Deep limit orders (5–40 bp away) with long waits for entries: an entry-timing bet that didn't hold up.
- Selling up-spikes (the mirror of the wick catcher): loses; up-spikes keep going.
