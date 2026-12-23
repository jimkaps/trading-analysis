# ORB click bot for the funded account

Trades strategy 4 (NQ ORB E, prop mode) by moving the mouse and clicking in Tradovate on a Raspberry Pi (or a PC). **It starts in practice mode: it never clicks Buy, Sell or Exit until you type LIVE.**

```
TradingView alert (nq_orb_prop.pine) -> this bot on your Pi -> mouse and keyboard -> Tradovate (Lucid account)
```

It never asks for or stores your Tradovate or TradingView password: you log in yourself. No TradersPost needed.

## Where we left off (23 Dec 2026): parked

- **Built and tested on a Linux server with a stand-in page only.** Never run on a real Raspberry Pi, on Windows or on the real Tradovate; `pi_setup.sh` has never been run from start to finish.
- **The code is on the branch `claude/clever-pascal-fwmby1`**, not in `main`.
- **Still to do, in order:** (1) Lucid's written OK for a program that clicks in Tradovate; (2) which Pi it will run on (4 or 5, 4 GB or more, 64-bit system); (3) run `pi_setup.sh`;
  (4) check from a screenshot that Tradovate's order ticket shows everything the bot needs, and which units its stop and target use; (5) calibrate, "Practice run", practice days, simulated account, then funded.
- **Files:** `core.py` rules and timing, `clicker.py` mouse and screen checks, `calibrate.py` teaching it the screen, `server.py` alerts and control panel, `pi_setup.sh` / `pi_screen.sh` the Pi. The alerts come from `nq_orb_prop.pine` in the folder above.
- `data/` (passwords, calibration, log) stays on the machine and is never uploaded, so a new machine needs its own setup and calibration.

## Read this first

- **It has never run against the real Tradovate.** It was tested on a stand-in page (`test_clicker.py`). Your practice runs are the real test.
- **Ask Lucid in writing** whether a program that clicks in Tradovate for you (one trade a day) is allowed. Third-party sites say automation is, but Lucid's own page couldn't be read.
- **The Pi, its internet and the Tradovate login must hold** from 08:15 to 21:00 London. If Tradovate logs out or the power fails, you miss an entry or, worse, **an exit**. The stop-loss at the broker still works, and Lucid is reported to flatten at 16:45 New York. Turn on phone messages, and keep
  the Tradovate app on your phone. The bot can't log in for you.
- It doesn't know your balance or drawdown and doesn't stop trading when the account is near its limit.

## How it stays safe

| Before an order | After an order |
|---|---|
| Contract, size (2 at most), stop, target, phase and time are checked. One entry a day | An entry counts only when Tradovate's position box changes. If it doesn't, you get an alarm. It never clicks an entry twice |
| The account name, contract name, "no position", the Stop Loss / Profit boxes and the buttons must look exactly as you taught it. A popup, logout, moved window or other account means no click | An exit counts only when the position box is back to zero. If not, it tries again and sends an alarm |
| The typed quantity, stop and target are copied back and compared. This happens at 08:30, so at the breakout the bot only looks and clicks (about a second in tests, probably slower on a Pi) | If TradingView's exit doesn't arrive, the bot exits by itself a minute later (12:56 New York on early-close days, else 15:56) |

It can't tell whether the stop order really reached the exchange. Check that in Tradovate, especially in the first weeks.

## Setting it up on a Raspberry Pi

Best on a Pi 4 or 5 with 4 GB or more and the 64-bit Raspberry Pi OS. The bot gets a **private screen** of its own, so nobody else's mouse, screen lock or desktop gets in the way.

1. **Get the files** (on the Pi): `git clone https://github.com/jimkaps/trading-analysis.git`, then `cd trading-analysis/orb_bot`.
   Until the bot is in `main`, add `-b claude/clever-pascal-fwmby1` after `clone`.
2. **Install:** `bash pi_setup.sh`. It asks for your Pi password, then for a new password for the private screen. It starts two services that come back by themselves after a restart: `orb-screen` and `orb-bot`.
3. **Look at the private screen.** On your PC run `ssh -L 5905:localhost:5905 yourname@the-pi`  (the setup prints the exact line) and leave it open, then open a VNC viewer (for example TigerVNC Viewer) at `localhost:5905`. You see Tradovate on the left and a small terminal on the right.
4. **Set up Tradovate** there: log in yourself, first with a **simulated** account that isn't your Lucid one, if you have it. Show an order ticket for the MNQ contract you trade (e.g. MNQH2027) with, all visible at once: account name, contract name, position size, quantity,
   Stop Loss and Profit boxes with a number each, a buy-at-market button, a sell-at-market button, and one that exits at market and cancels orders. Turn off order confirmation popups. **If it can't show all of these, stop and send me a screenshot** (hide the account number).
5. **Units:** see whether the Stop Loss and Profit numbers are in ticks, points, dollars or prices. The bot assumes **ticks**. If it's different, change `bracket_unit` in `data/config.json` to `points`, `dollars` or `price`. Getting this wrong puts the stop in the wrong place.
6. **Teach it:** with no position open, click in the small terminal, type `python3 calibrate.py` and follow the questions. Nothing is bought or sold. Don't move, resize or zoom the Tradovate window afterwards; if you do, do this again. Then run `systemctl --user restart orb-bot`.
7. **Open the control panel.** Set `panel_host` to `0.0.0.0` in `data/config.json`, restart the bot, and open `http://<the Pi's address>:8081` on your phone (user `orb`, password in `data/config.json`). Home network or VPN only; never put port 8081 on the internet.
8. **Press "Practice run"** and watch the private screen: the mouse fills in the ticket and stops on Buy, then Sell, then Exit, without clicking. It uses a 400-point stop, so with ticks the field must say **1600**, and in the evaluation the target **1208**. Then **close the VNC viewer**: your mouse in it is the bot's mouse.
9. **Give TradingView a way in.** TradingView can only reach a public https address. One free way is Tailscale Funnel: install Tailscale on the Pi and run `sudo tailscale funnel --bg 8080`. The alert's webhook address is the address it shows, plus `/hook/`, plus the `hook_secret` from `data/config.json`.
   Treat it like a password. You need a TradingView plan with webhooks and real-time CME data.
10. **Create the alert:** load `nq_orb_prop.pine` on a 5-minute chart of the same contract with **Send orders to TradersPost: on** (that only sets the message format; nothing goes to TradersPost). Condition "Order fills and alert() function calls", message `{{strategy.order.alert_message}}`,
    webhook = your address. Delete the old "ORB E prop" alert.

**On a Windows PC instead:** install Python 3.10+ and `pip install pynput pillow pyperclip tzdata`, turn off sleep and screen lock, open Tradovate on the main screen, run `python calibrate.py`, then `python server.py`. Nobody may use that PC from 08:15 to 21:00 London.

**Then, in this order:** at least 2 days in practice mode, 2 weeks with trading on in the simulated account, and only then the Lucid account (run `python calibrate.py` again, because the account name changes). Watch the first live trade from entry to exit.

## Using it

| You see | What to do |
|---|---|
| Tradovate is not ready | Log in, close the popup, or put the window back. If the layout really changed, calibrate again |
| Entry not placed / refused | No trade. The log says why |
| Entry may or may not be in | Check Tradovate now |
| **Exit not confirmed** | Close the trade in Tradovate, then press "I closed it myself". Until then the bot keeps trying and takes no new trades on later days |
| No contact with the bot | Check Tradovate, then `systemctl --user restart orb-bot`. What went wrong: `journalctl --user -u orb-bot -n 50` |

- **Evaluation passed or account lost:** change the phase in the panel **and** in TradingView, recreate the alert, and calibrate again (funded trades have the Profit box **off**).
- **Contract roll:** the script pauses about 8 days before expiry. Change the contract in TradingView **and** in Tradovate's order ticket, then run `python calibrate.py contract` and restart the bot. If they don't match, it refuses to trade.
- **Phone messages (recommended):** put an [ntfy](https://ntfy.sh) topic address in `notify_url`. Anyone who knows the topic name can read them, so choose a long random one.
- **Limits** in `data/config.json`: `max_contracts` (2) and `max_stop_points` (1200, only to catch nonsense). Restart after any change.

## Tests

`python test_orb_bot.py` (rules, control panel) and `python test_clicker.py` (Linux: real mouse on a virtual screen, stand-in page). The private screen from `pi_screen.sh` was tested on an ordinary Linux server with the same packages. Not tested: a real Raspberry Pi, `pi_setup.sh` from start to end, Windows, Tradovate itself.
The other route, `"method": "traderspost"` in `data/config.json`, sends orders to a TradersPost webhook instead of clicking; it is off.
