# Automating the Lucid trades (NQ ORB E, prop mode)

Set up 1 Dec 2026. Strategy 4 in [STRATEGIES.md](STRATEGIES.md); script `nq_orb_prop.pine`.

**What it does.** TradingView keeps watching the London range and the breakout exactly as it does now.
When TradingView fills the breakout, it sends the order to **TradersPost**, which places it on your Lucid
account (through Tradovate): a market order for 2 MNQ, with the stop-loss and, in the evaluation, the
$1,200 take-profit attached at the broker. At 15:55 New York it cancels any open orders and exits. Nothing
runs on your computer.

**Why this route.** Tradovate's own API is closed to prop-firm accounts, so a home-made bot can't place
the orders. A relay service (TradersPost) can.

| | |
|---|---|
| Trades | The same as strategy 4: one breakout a day, stop 1 × 14-day average range, flat 15:55 New York |
| Orders | Market entry a few seconds after TradingView sees the breakout; stop-loss and target held at the broker |
| You need | A TradingView plan with webhook alerts (not the free plan), **real-time CME data** on TradingView, a TradersPost plan that includes futures, your Lucid Tradovate login |
| Cost | Check current prices for both plans and compare them with the $3–7k a year the backtest gives this strategy |
| Your work | About 2 minutes a quarter (contract roll), and recreating the alert when the account phase changes |

**Optional (22 Dec 2026): [`orb_bot/`](orb_bot/README.md)**, a web bot that sits between TradingView and TradersPost. It checks each order, has Pause and Close buttons and sends
its own exit if TradingView's doesn't arrive. Not yet tried with the real services.

## Is it allowed?

Lucid's rules, as summarised by several prop-firm review sites in 2026, **allow automated trading** on
evaluation and funded accounts. They ban high-frequency trading, hedging (opposite positions across
accounts) and microscalping (most profit from trades held 5 seconds or less). This strategy trades once a
day and holds for hours, so none of that applies. You are responsible for anything the software gets
wrong. Lucid's own pages couldn't be read from here, so before going live send Lucid support one line:
*"I'd like to automate my own strategy on my LucidFlex account using TradingView alerts and TradersPost
(one trade a day). Is that allowed?"*, and keep the answer.

## Setting it up (one step at a time)

**1. Check TradingView's data is real time.** Open a 5-minute MNQ chart. If there's a "D" (delayed) mark
next to the symbol name, add real-time CME data in TradingView's settings first. The script also checks:
if bars arrive more than 2 minutes late it stops sending orders and says why.

**2. Create a TradersPost account** and connect its **paper trading** broker first, for testing.

**3. In TradersPost, create a strategy** (futures) and copy its **webhook URL**. In the strategy's
subscription settings (names may differ slightly):
- use the quantity from the signal: **on**;
- use the stop loss from the signal: **on**;
- use the take profit from the signal: **on** (TradersPost ignores the target in the message without this);
- adding to an open position: **off** (a second guard against a duplicate entry);
- trading window: none, or 07:30–21:00 UK time.

**4. In TradingView, update the script.** Open the Pine editor, replace the code of "NQ ORB E - Lucid prop"
with the new `nq_orb_prop.pine`, save, and put it on a **5-minute chart of the contract you trade**:
`MNQZ2026` until 10 Dec 2026, then `MNQH2027` (table below). Inputs:
- Account phase: **Evaluation** (or Funded), contracts **2 / 2**, cap **1200**;
- **Send orders to TradersPost: on**;
- leave "Contract to trade" blank.

A box at the top right of the chart must say, in green, **Automation ON: MNQZ2026, Evaluation, 2 MNQ**.
If it's orange it says what's wrong.

**5. Create the alert** on the strategy:
- Condition: "ORB E prop", **Order fills and alert() function calls**;
- Message: `{{strategy.order.alert_message}}`;
- Notifications: tick **Webhook URL** and paste the TradersPost URL (keep the app notification too);
- Expiration: open-ended.

Then **delete the old "ORB E prop" alert**, so only one alert runs.

**6. Paper test for about two weeks.** Each trading day, check TradersPost's signal log:
- 08:30 London: an "INFO" message, **rejected as not-JSON. That's expected**: it means "no order".
  Every message starting with INFO or AUTOMATION PAUSED is for you, not for TradersPost.
- When the breakout fills: a buy or sell of 2 MNQ in the paper account, **with a stop-loss and (in the
  evaluation) a take-profit attached**. If either is missing, fix the settings in step 3 before going on.
- 15:55 New York (12:55 on early-close days): an exit, and no orders left open.
- Note the fill price against the signal price (TradersPost logs both).

**7. Go live.** In TradersPost, connect **Tradovate** with the login from your Lucid dashboard, subscribe the
strategy to the Lucid account and remove the paper one. On the first live day, open Tradovate after the
entry and check: 2 MNQ open, a stop order and (evaluation) a limit order working.

## Running it

| When | What to do |
|---|---|
| Every day | Nothing. Glance at the phone notifications. |
| You pass the evaluation | Set the input to **Funded** and **recreate the alert** (alerts keep the inputs they were made with). |
| A funded account busts | Buy a new evaluation, set the input back to **Evaluation**, recreate the alert. |
| Contract roll (4 times a year) | From 8 days before expiry the script stops sending orders and the alerts say "AUTOMATION PAUSED ... switch the chart to MNQH2027 and recreate the alert". Do that: about 2 minutes. |
| A paused day | Trade it by hand from the alert text, including the 15:55 exit, or skip it. |
| Requesting a payout | Unchanged (STRATEGIES.md, strategy 4). |

**Roll dates.** Switch the chart to the next contract on or after these days. From these dates the script
pauses until you do.

| Contract | Expires | Pauses from | Switch the chart to |
|---|---|---|---|
| MNQZ2026 | Fri 18 Dec 2026 | Thu 10 Dec 2026 | MNQH2027 |
| MNQH2027 | Fri 19 Mar 2027 | Thu 11 Mar 2027 | MNQM2027 |
| MNQM2027 | Fri 18 Jun 2027 | Thu 10 Jun 2027 | MNQU2027 |
| MNQU2027 | Fri 17 Sep 2027 | Thu 9 Sep 2027 | MNQZ2027 |

## What can go wrong

| Problem | What happens | What protects you |
|---|---|---|
| TradingView or TradersPost is down at the breakout | No entry that day | A missed trade, nothing else |
| Down at 15:55 (12:55 on early-close days) | The position stays open | Lucid flattens at 16:45 New York; check the app. Don't rely on that on early-close days: close by hand before 13:00 |
| Stop or target not attached | A position with no stop | The paper test (step 6) and the first live check (step 7) |
| Entry slippage | Market orders fill a few seconds after the breakout | The backtest made $33 a trade per MNQ in 2020–26 and broke even at about 17 points of slippage per round trip. Every extra point costs about $2 a trade per MNQ (6%). |
| Duplicate entry | Two orders for one breakout | TradingView sends one alert per fill; "adding to a position" is off in TradersPost |
| Wrong contract, stale contract after a roll, delayed data | Orders at the wrong prices | The script pauses itself and says why |
| Lucid changes its rules on automation | Could breach the account terms | Keep Lucid's written answer; re-check when Lucid updates its rules |

**Keep it only if it's cheaper than doing it by hand.** After 20 live entries, take the average of
(fill − signal price) per entry. If it's more than about 2 points, placing the resting stop orders by
hand at 08:30 is cheaper, so switch the input off and go back to the manual process.

**Two Lucid accounts.** Subscribe both to the same TradersPost strategy: same trades in both, so there's
no hedging.

## Checks done here

`test_nq_orb_prop_json.py` reads the order messages straight from the Pine script, builds them for
sample trades and checks them against TradersPost's published webhook spec: valid JSON, known fields only,
numbers as numbers, the stop and target on the right side of the entry, and no target once funded. It
also checks the contract-expiry and next-contract rules against the calendar. The script itself couldn't
be compiled here (TradingView only), so step 4's green box and step 6's paper test are the real checks.
