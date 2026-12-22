# ORB bot for the funded account

A small web bot for strategy 4 (NQ ORB E, prop mode). **It starts in practice mode: it checks and logs everything and sends nothing.**

```
TradingView (nq_orb_prop.pine) -> this bot -> TradersPost -> Tradovate (Lucid account)
```

**Why TradersPost is in the middle.** Tradovate reportedly gives no API access to prop accounts, so the bot can't log in there directly. It never asks for or stores
your Tradovate or TradingView password.

## Do you need the bot?

`LUCID_AUTOMATION.md` already sends TradingView alerts straight to TradersPost without a bot. The bot adds safety, but it is also one more thing that must be running.

| | Straight to TradersPost | With this bot |
|---|---|---|
| Checks before an entry | A few, in TradingView | Contract, size, stop, target, phase, time, one entry a day |
| Pause and Close buttons on your phone | No | Yes |
| TradingView's exit doesn't arrive | Trade stays open | The bot sends its own a minute later, and repeats it until accepted |
| Your computer or home internet is off | No effect | **No entries and no timed exit.** The stop-loss at the broker still works |

So run the bot on something that is always on, and not on a laptop.

## What it can't do

- **It can't see your account.** "Accepted by TradersPost" does not mean filled. Check Tradovate after each entry until you trust it.
- It doesn't know your balance, drawdown or payouts, and doesn't stop trading when the account is close to its limit.
- It hasn't been tried with the real TradingView, TradersPost or Tradovate; they can't be reached from where it was built. Steps 5 and 7 are that test.

## Setting it up

Do steps 1 to 3 of [LUCID_AUTOMATION.md](../LUCID_AUTOMATION.md) first (real-time data, a TradersPost account **with its paper broker**, a strategy), and ask Lucid if automation
through TradersPost is allowed.

1. **Copy the `orb_bot` folder** to the machine and install Python 3.10 or newer. On Windows also run `pip install tzdata`.
2. **Start it:** in that folder run `python3 server.py` (Windows: `python server.py`). It prints the control panel's address. User name `orb`; the password is in `data/config.json`, made on the first start.
3. **Look at the panel.** It should say "Practice mode". To open it from your phone at home, set `panel_host` in `data/config.json` to `0.0.0.0` and restart. Use it only on your home network
   or VPN; never put port 8081 on the internet.
4. **Give TradingView a way in.** TradingView can only reach a public https address. One free way is Tailscale Funnel: install Tailscale, then run `tailscale funnel --bg 8080`. It shows an address
   like `https://name.something.ts.net`. Your webhook address is that plus `/hook/` plus the `hook_secret` from `data/config.json`. Treat it like a password.
5. **Practice.** In TradingView load `nq_orb_prop.pine` and create the alert as in LUCID_AUTOMATION.md steps 4 and 5, but paste **your bot's** webhook address. Delete the old "ORB E prop" alert, or you could get two orders.
   For at least two trading days check the panel: a range at 08:30 London, an entry marked "practice" when it breaks out, an exit at 20:55.
6. **Keep it running** (Raspberry Pi or Linux; the folder must be at `~/orb_bot`):
   ```
   mkdir -p ~/.config/systemd/user && cp ~/orb_bot/orb-bot.service ~/.config/systemd/user/
   systemctl --user enable --now orb-bot && loginctl enable-linger
   ```
7. **Two weeks on paper.** Put the TradersPost webhook address in `traderspost_url` in `data/config.json`, restart, press "Turn on sending". Orders now go to TradersPost's **paper** broker. Check that each entry has its stop-loss
   (and take-profit in the evaluation), that the exit closes it, and that "Close trade now" works.
8. **Funded account.** Only then connect the Lucid Tradovate login inside TradersPost. Watch the first live trade in Tradovate from entry to exit.

## Using it

| You see | What to do |
|---|---|
| Sending orders | Nothing |
| Entry refused | No trade was placed. The log says why |
| Entry may or may not have arrived | Check Tradovate now. The bot never sends an entry twice |
| **Exit not confirmed** | Close the trade in Tradovate, then press "I closed it myself". Until then the bot keeps trying and takes no new trades on later days |
| No contact with the bot | Check Tradovate, then restart the bot |

- **Evaluation passed or account lost:** change the phase in the panel **and** in TradingView, and recreate the alert. If they differ, entries are refused.
- **Contract roll:** as in LUCID_AUTOMATION.md; the script pauses and the panel's log says so.
- **Phone messages (optional):** put an [ntfy](https://ntfy.sh) topic address in `notify_url`. Anyone who knows the topic name can read them, so choose a long random one.
- **Limits** in `data/config.json`: `max_contracts` (2) and `max_stop_points` (1200, only to catch nonsense). Restart after any change.

## Tests

`python test_orb_bot.py` (from this folder, inside the full repo). Offline: the messages are built from `nq_orb_prop.pine` itself and TradersPost is a stand-in.
