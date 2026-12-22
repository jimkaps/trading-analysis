# ORB click bot for the funded account

Trades strategy 4 (NQ ORB E, prop mode) by moving the mouse and clicking in Tradovate on your computer. **It starts in practice mode: it never clicks Buy, Sell or Exit until you type LIVE.**

```
TradingView alert (nq_orb_prop.pine) -> this bot on your PC -> mouse and keyboard -> Tradovate (Lucid account)
```

It never asks for or stores your Tradovate or TradingView password: you log in yourself. No TradersPost needed.

## Read this first

- **It has never run against the real Tradovate.** It was tested on a stand-in page (`test_clicker.py`). Your practice runs are the real test.
- **Ask Lucid in writing** whether a program that clicks in Tradovate for you (one trade a day) is allowed. Third-party sites say automation is, but Lucid's own page couldn't be read.
- **The computer must be on, unlocked and left alone** from 08:15 to 21:00 London, with Tradovate logged in and visible on the main screen. A Windows update, a logout or someone using the mouse means a missed
  entry or, worse, **a missed exit**. The stop-loss at the broker still works, and Lucid is reported to flatten at 16:45 New York. Keep the Tradovate app on your phone.
- It doesn't know your balance or drawdown and doesn't stop trading when the account is near its limit.

## How it stays safe

| Before an order | After an order |
|---|---|
| Contract, size (2 at most), stop, target, phase and time are checked. One entry a day | An entry counts only when Tradovate's position box changes. If it doesn't, you get an alarm. It never clicks an entry twice |
| The account name, contract name, "no position", the Stop Loss / Profit boxes and the buttons must look exactly as you taught it. A popup, logout, moved window or other account means no click | An exit counts only when the position box is back to zero. If not, it tries again and sends an alarm |
| The typed quantity, stop and target are copied back and compared | If TradingView's exit doesn't arrive, the bot exits by itself a minute later (12:56 New York on early-close days, else 15:56) |

It can't tell whether the stop order really reached the exchange. Check that in Tradovate, especially in the first weeks.

## Setting it up (Windows)

1. **Install Python** 3.10 or newer from python.org (tick "Add Python to PATH"). Copy the `orb_bot` folder to the PC. In that folder open a terminal and run `pip install pynput pillow pyperclip tzdata`.
2. **Set the PC:** no sleep, no screen lock, no screensaver.
3. **Set up Tradovate** on the **main** screen, first with a **simulated** account that isn't your Lucid one, if you have it. Show an order ticket for the MNQ contract you trade (e.g. MNQH2027) with, all visible at once: account name, contract name, position size, quantity,
   Stop Loss and Profit boxes with a number each, a buy-at-market button, a sell-at-market button, and one that exits at market and cancels orders. Turn off order confirmation popups. **If your screen can't show all of these, stop and send me a screenshot** (hide the account number).
4. **Units:** see whether the Stop Loss and Profit numbers are in ticks, points, dollars or prices. The bot assumes **ticks**. If it's different, change `bracket_unit` in `data/config.json` (made on the first start) to `points`, `dollars` or `price`. Getting this wrong puts the stop in the wrong place.
5. **Teach it:** with no position open, run `python calibrate.py` and follow the questions. Nothing is bought or sold. Don't move or zoom the Tradovate window afterwards; if you do, run it again.
6. **Start it:** `python server.py`. Open the control panel address it prints (user `orb`, password in `data/config.json`). Open the panel on your **phone or a second screen**, because on the main screen it would cover Tradovate. For the phone, set `panel_host` to `0.0.0.0`,
   restart, and use it only on your home network or VPN.
7. **Press "Practice run".** Watch the mouse fill in the ticket and stop on Buy, then Sell, then Exit, without clicking. It uses a 400-point stop, so with ticks the field must say **1600**, and in the evaluation the target **1208**.
8. **Give TradingView a way in.** TradingView can only reach a public https address. One free way is Tailscale Funnel: install Tailscale and run `tailscale funnel --bg 8080`. The alert's webhook address is the address it shows, plus `/hook/`, plus the `hook_secret` from `data/config.json`.
   Treat it like a password. You need a TradingView plan with webhooks and real-time CME data.
9. **Create the alert:** load `nq_orb_prop.pine` on a 5-minute chart of the same contract with **Send orders to TradersPost: on** (that only sets the message format; nothing goes to TradersPost). Condition "Order fills and alert() function calls", message `{{strategy.order.alert_message}}`,
   webhook = your address. Delete the old "ORB E prop" alert.

**Then, in this order:** at least 2 days in practice mode, 2 weeks with trading on in the simulated account, and only then the Lucid account (run `python calibrate.py` again, because the account name changes). Watch the first live trade from entry to exit.

## Using it

| You see | What to do |
|---|---|
| Tradovate is not ready | Log in, close the popup, or put the window back. If the layout really changed, calibrate again |
| Entry not placed / refused | No trade. The log says why |
| Entry may or may not be in | Check Tradovate now |
| **Exit not confirmed** | Close the trade in Tradovate, then press "I closed it myself". Until then the bot keeps trying and takes no new trades on later days |
| No contact with the bot | Check Tradovate, then restart the bot |

- **Evaluation passed or account lost:** change the phase in the panel **and** in TradingView, recreate the alert, and calibrate again (funded trades have the Profit box **off**).
- **Contract roll:** the script pauses about 8 days before expiry. Change the contract in TradingView **and** in Tradovate's order ticket, then run `python calibrate.py contract` and restart the bot. If they don't match, it refuses to trade.
- **Phone messages (recommended):** put an [ntfy](https://ntfy.sh) topic address in `notify_url`. Anyone who knows the topic name can read them, so choose a long random one.
- **Limits** in `data/config.json`: `max_contracts` (2) and `max_stop_points` (1200, only to catch nonsense). Restart after any change.

## Tests

`python test_orb_bot.py` (rules, control panel) and `python test_clicker.py` (Linux: real mouse on a virtual screen, stand-in page). Not tested: Windows, Mac, Tradovate itself.
The other route, `"method": "traderspost"` in `data/config.json`, sends orders to a TradersPost webhook instead of clicking; it is off.
