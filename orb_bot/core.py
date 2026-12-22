"""ORB funded-account bot: the rules. No web server and no network code here, so everything can be tested.

A TradingView alert from nq_orb_prop.pine comes in -> it is checked -> clicker.py clicks it into Tradovate (or, optionally, it goes to
TradersPost). Principles:
  * An entry must pass every check. One entry a day, saved to disk BEFORE it is sent, and never sent twice.
  * An exit is never blocked: not by Pause, not by a failed check. It is retried until it is accepted or the market is closing.
  * If TradingView's exit doesn't arrive, the bot sends its own.
"""
import datetime as dt, json, os, re, threading
from zoneinfo import ZoneInfo

NY, LDN = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
MONTHS = {"H": 3, "M": 6, "U": 9, "Z": 12}
ENTRY_KEYS = {"ticker", "action", "orderType", "quantityType", "quantity", "signalPrice", "cancel", "stopLoss", "takeProfit", "extras"}
POINT_USD = 2.0                                              # MNQ


def early_close(d):
    """US holidays on which CME equity futures stop about 13:00 New York (same rule as isEarlyClose in nq_orb_prop.pine)."""
    y, mo, day, w = d.year, d.month, d.day, d.weekday()
    wk, mon, fri = w < 5, w == 0, w == 4
    return ((mo in (1, 2) and mon and 15 <= day <= 21) or (mo == 5 and mon and day >= 25)
            or (y >= 2022 and mo == 6 and ((wk and day == 19) or (fri and day == 18) or (mon and day == 20)))
            or (mo == 7 and ((wk and day in (3, 4)) or (mon and day == 5))) or (mo == 9 and mon and day <= 7)
            or (mo == 11 and ((w == 3 and 22 <= day <= 28) or (fri and 23 <= day <= 29))) or (mo == 12 and day == 24 and w <= 3))


def expiry(ticker):
    """Third Friday of the contract month, or None if this isn't a dated MNQ contract like MNQH2027."""
    m = re.fullmatch(r"MNQ([HMUZ])(20\d\d)", ticker) if isinstance(ticker, str) else None
    if not m:
        return None
    first = dt.date(int(m[2]), MONTHS[m[1]], 1)
    return first + dt.timedelta((4 - first.weekday()) % 7 + 14)


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e9


class Bot:
    """send(message dict) -> (result, text): 'ok' done, 'rejected' surely not placed, 'unknown' may or may not be placed.
    rehearse(message dict): the same steps without the final click, for practice mode. not_ready(phase) -> reason sending can't be on, or None."""

    def __init__(self, folder, cfg, send, notify=lambda text: None, now=lambda: dt.datetime.now(dt.timezone.utc), rehearse=None, not_ready=lambda phase: None, arm=None):
        self.arm, self.rehearse, self.not_ready, self.screen, self.told_screen = arm, rehearse, not_ready, None, None
        self.dir, self.cfg, self.send, self.notify, self.now = folder, cfg, send, notify, now
        self.lock, self.exit_lock = threading.RLock(), threading.Lock()
        self.s = dict(mode="practice", paused=False, phase="Evaluation", day=None)
        self.file = os.path.join(folder, "state.json")
        os.makedirs(folder, exist_ok=True)
        if os.path.exists(self.file):
            with open(self.file, encoding="utf-8") as f:
                self.s.update(json.load(f))                 # a damaged file stops the bot rather than losing track of a trade

    # ---------------------------------------------------------------- saving
    def save(self):
        with open(self.file + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.s, f, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(self.file + ".tmp", self.file)

    def log(self, kind, text, alarm=False):
        line = json.dumps(dict(t=self.now().isoformat(timespec="seconds"), kind=kind, text=text), ensure_ascii=False)
        with self.lock, open(os.path.join(self.dir, "events.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
        if alarm:
            self.notify(text)

    def events(self, n=60):
        p = os.path.join(self.dir, "events.log")
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            return [json.loads(x) for x in f.readlines()[-n:]][::-1]

    # ---------------------------------------------------------------- clock
    def times(self):
        """(now in New York, exit time, last moment an exit makes sense)"""
        n = self.now().astimezone(NY); e = early_close(n.date())
        at = lambda h, m: n.replace(hour=h, minute=m, second=0, microsecond=0)
        return n, at(12, 55) if e else at(15, 55), at(13, 0) if e else at(16, 59)

    def today(self):
        """Today's record. A trade from an earlier day that never got an accepted exit is kept until it is dealt with."""
        d, day = self.s["day"], self.times()[0].date().isoformat()
        if d is None or (d["date"] != day and not self.owes_exit()):
            d = self.s["day"] = dict(date=day, range=None, entry=None, exit=None)
        return d

    def owes_exit(self):
        d = self.s["day"]
        return bool(d and d["entry"] and d["entry"]["live"] and not (d["exit"] and d["exit"]["result"] == "ok"))

    # ---------------------------------------------------------------- checks
    def why_not(self, m):
        """Reason to refuse this entry message, or None."""
        c, (n, stop_at, _) = self.cfg, self.times()
        if set(m) - ENTRY_KEYS: return f"unexpected fields {sorted(set(m) - ENTRY_KEYS)}"
        exp = expiry(m.get("ticker"))
        if exp is None: return f"contract {m.get('ticker')!r} is not a dated MNQ contract"
        if exp <= n.date(): return f"{m['ticker']} has expired"
        if (exp - n.date()).days > 200: return f"{m['ticker']} is too far away"
        if m.get("orderType") != "market" or m.get("quantityType") != "fixed_quantity" or m.get("cancel") is not True: return "order type is not the one the bot expects"
        q = m.get("quantity")
        if type(q) is not int or not 1 <= q <= c["max_contracts"]: return f"quantity {q} is outside 1 to {c['max_contracts']}"
        x = m.get("extras")
        phase = x.get("phase") if isinstance(x, dict) else None
        if phase != self.s["phase"]: return f"the alert says {phase}, the bot is set to {self.s['phase']}"
        px, sl, tp = m.get("signalPrice"), m.get("stopLoss"), m.get("takeProfit")
        if not number(px) or px <= 0: return "no valid entry price"
        if not isinstance(sl, dict) or set(sl) != {"type", "stopPrice"} or sl["type"] != "stop" or not number(sl["stopPrice"]): return "no stop-loss in the message"
        k = 1 if m["action"] == "buy" else -1
        dist = k * (px - sl["stopPrice"])
        if dist <= 0: return "stop-loss is on the wrong side"
        if dist > c["max_stop_points"]: return f"stop is {dist:.0f} points away, limit {c['max_stop_points']}"
        if tp is None:
            if phase == "Evaluation": return "no take-profit: the evaluation needs the daily cap"
        elif not isinstance(tp, dict) or set(tp) != {"limitPrice"} or not number(tp["limitPrice"]) or k * (tp["limitPrice"] - px) <= 0: return "take-profit is not valid"
        if n.weekday() > 4: return "it is the weekend"
        l = n.astimezone(LDN)
        if (l.hour, l.minute) < (8, 30) or n >= stop_at: return "outside trading hours (08:30 London to the time exit)"
        if self.owes_exit() and self.s["day"]["date"] != n.date().isoformat(): return "an earlier trade has no accepted exit yet"
        if self.today()["entry"]: return "an entry was already handled today"
        if self.s["paused"]: return "the bot is paused"
        return None

    # ---------------------------------------------------------------- messages
    def handle(self, raw):
        """One TradingView alert."""
        raw = raw.strip()
        try:
            m = json.loads(raw)
        except ValueError:
            m = None
        if not isinstance(m, dict):
            with self.lock:
                if "range set" in raw:
                    self.today()["range"] = raw[:400]; self.save()
            self.log("alarm" if "AUTOMATION PAUSED" in raw else "info", raw[:400], "AUTOMATION PAUSED" in raw)
            if self.arm and "range set" in raw and "AUTOMATION PAUSED" not in raw: self.fill_early(raw)
            return "info"
        if m.get("action") == "exit":
            return self.exit("TradingView's time exit", m.get("ticker"))
        if m.get("action") not in ("buy", "sell"):
            self.log("refused", f"Unknown action {str(m.get('action'))[:40]}: nothing sent", True); return "refused"
        with self.lock:
            why = self.why_not(m)
            if why:
                self.log("refused", f"Entry refused: {why}", True); return "refused"
            live = self.s["mode"] == "live"
            e = dict(side="LONG" if m["action"] == "buy" else "SHORT", ticker=m["ticker"], qty=m["quantity"], price=m["signalPrice"], stop=m["stopLoss"]["stopPrice"],
                     target=(m.get("takeProfit") or {}).get("limitPrice"), t=self.now().isoformat(timespec="seconds"), live=live, result="sending" if live else "practice")
            e["risk"] = round(abs(e["price"] - e["stop"]) * POINT_USD * e["qty"])
            self.today()["entry"] = e; self.save()          # on disk first: a crash can lose an entry, never double it
        txt = f"{e['side']} {e['qty']} {e['ticker']} near {e['price']}, stop {e['stop']}" + (f", target {e['target']}" if e["target"] else "")
        if not live:
            with self.exit_lock: self.practise(m, txt)
            return "practice"
        with self.exit_lock:                                 # an exit must wait for an entry on its way, or it would arrive first
            r, why = self.send(m)
            with self.lock:
                e["result"] = r; self.save()
        if r == "ok": self.log("sent", f"Entry done, {why}: {txt}", True)
        elif r == "rejected": self.log("alarm", f"Entry NOT placed ({why}). No trade expected. Check Tradovate. {txt}", True)
        else: self.log("alarm", f"Entry may or may not be in ({why}). It will NOT be tried again. Check Tradovate now. {txt}", True)
        return r

    def fill_early(self, raw):
        """The 08:30 message already has the stop and target distances. A failure here is only a warning: the entry fills in the ticket itself."""
        num = r"([\d.]+|none)"; a = re.search(r"\((Evaluation|Funded), (\d+) MNQ\)", raw); b = re.search(rf"buy stop {num} \(SL {num}, TP {num}\)", raw)
        if not a or not b or "none" in (b[1], b[2]) or a[1] != self.s["phase"] or (b[3] == "none") != (a[1] == "Funded") or int(a[2]) > self.cfg["max_contracts"]: return
        m = dict(quantity=int(a[2]), signalPrice=float(b[1]), stopLoss=dict(stopPrice=float(b[2])), extras=dict(phase=a[1]))
        if b[3] != "none": m["takeProfit"] = dict(limitPrice=float(b[3]))
        with self.exit_lock:
            if self.owes_exit(): return
            r, why = self.arm(m)
        self.log("info" if r == "ok" else "alarm", why.capitalize() if r == "ok" else f"Could not fill in the ticket early: {why}", r != "ok")

    def exit(self, why, ticker=None):
        """Cancel working orders and close the position. Never blocked by Pause or the checks."""
        with self.exit_lock:
            with self.lock:
                d = self.today(); e = d["entry"]
                if d["exit"] and d["exit"]["result"] == "ok" and why != "Close button":
                    return "already"
                live = self.s["mode"] == "live" or self.owes_exit()
                tick = e["ticker"] if e else ticker or self.s.get("last_ticker")
                if not live:
                    d["exit"] = dict(t=self.now().isoformat(timespec="seconds"), result="practice", why=why); self.save()
            if not live:
                self.practise({"action": "exit"}, f"exit ({why})"); return "practice"
            if expiry(tick) is None:
                self.log("alarm", f"Exit wanted ({why}) but the bot doesn't know the contract. Close it by hand in Tradovate.", True); return "refused"
            r, text = self.send({"ticker": tick, "action": "exit", "cancel": True, "ignoreTradingWindows": True, "extras": {"strategy": "ORB E prop", "note": why}})
            with self.lock:
                d["exit"] = dict(t=self.now().isoformat(timespec="seconds"), result=r, why=why); self.save()
            if r == "ok": self.log("sent", f"Exit done, {text} ({why})", True)
            else: self.log("alarm", f"EXIT NOT CONFIRMED ({why}; {text}). Close it by hand in Tradovate if you can.", True)
            return r

    def practise(self, m, txt):
        if not self.rehearse:
            return self.log("practice", f"Practice, not sent: {txt}")
        r, why = self.rehearse(m)
        self.log("practice" if r == "ok" else "alarm", f"Practice, {'worked: ' if r == 'ok' else 'would have FAILED: '}{why}. {txt}", r != "ok")

    def saw_screen(self, good, text):
        """Result of a look at Tradovate. Tells the phone once if it isn't ready while an entry is still possible."""
        with self.lock:
            self.screen = dict(ok=good, text=text, t=self.now().isoformat(timespec="seconds")); n, stop_at, _ = self.times(); l = n.astimezone(LDN)
            matters = n.weekday() < 5 and (l.hour, l.minute) >= (8, 15) and n < stop_at and (self.owes_exit() or not self.today()["entry"]) and not self.s["paused"]
            new = None if good or not matters else text; tell = new and new != self.told_screen; self.told_screen = new
        if tell: self.log("alarm", f"Tradovate is not ready: {text}. The bot can't trade until this is fixed.", True)

    def tick(self):
        """Call every few seconds: the bot's own exit, one minute after the planned time, repeated until accepted."""
        with self.lock:
            d = self.today(); n, stop_at, last = self.times(); owes = self.owes_exit(); old = d["date"] != n.date().isoformat()
            if not owes or not (old or d["exit"] or n >= stop_at + dt.timedelta(minutes=1)):   # d["exit"]: one was tried and failed
                return None
            x = d["exit"]
            wait = 20 if not old and n < last else 900      # after the close, or for an old trade: every 15 minutes
            if x and (self.now() - dt.datetime.fromisoformat(x["t"])).total_seconds() < wait:
                return None
        return self.exit("backup exit by the bot")

    # ---------------------------------------------------------------- control panel
    def command(self, name, value=None):
        if name == "close":
            return self.exit("Close button")
        if name == "practice_run":
            if not self.rehearse: return "Not available"
            if self.owes_exit() or not self.exit_lock.acquire(blocking=False): return "Not now: a trade is open or an order is being placed."
            try:
                p = self.s["phase"]; ok = True
                for a, k in (("buy", 1), ("sell", -1)):
                    m = dict(action=a, quantity=self.cfg["max_contracts"], signalPrice=26000.0, stopLoss=dict(stopPrice=26000.0 - 400 * k), extras=dict(phase=p))
                    if p == "Evaluation": m["takeProfit"] = dict(limitPrice=26000.0 + 302 * k)
                    r, why = self.rehearse(m); self.log("practice" if r == "ok" else "refused", f"Practice run, {a}: {why}"); ok = ok and r == "ok"
                r, why = self.rehearse({"action": "exit"}); self.log("practice" if r == "ok" else "refused", f"Practice run, exit: {why}")
            finally: self.exit_lock.release()
            return "ok" if ok and r == "ok" else "The practice run failed. The log says where."
        with self.lock:
            if name == "closed":
                if not (self.owes_exit() and self.s["day"]["exit"]): return "There is no unconfirmed exit."
                self.s["day"]["exit"] = dict(t=self.now().isoformat(timespec="seconds"), result="ok", why="you confirmed it is closed"); t = "You confirmed the trade is closed in Tradovate"
            elif name == "pause": self.s["paused"] = bool(value); t = "Paused: no new entries. Exits still work." if value else "Resumed"
            elif name == "phase" and value in ("Evaluation", "Funded"): self.s["phase"] = value; t = f"Account phase set to {value}"
            elif name == "mode" and value == "practice":
                self.s["mode"] = "practice"; t = "Practice mode: no new entries are sent" + (". The open trade will still get its exit." if self.owes_exit() else "")
            elif name == "mode" and value == "LIVE":
                why = self.not_ready(self.s["phase"])
                if why: return why
                self.s["mode"] = "live"; t = "Trading is ON: orders are placed for real"
            else: return "Not understood"
            self.save()
        self.log("setting", t); return "ok"

    def view(self):
        with self.lock:
            d = json.loads(json.dumps(self.today())); n, stop_at, _ = self.times()
            return dict(mode=self.s["mode"], paused=self.s["paused"], phase=self.s["phase"], day=d, owes_exit=self.owes_exit(), not_ready=self.not_ready(self.s["phase"]), screen=self.screen, clicks=bool(self.rehearse),
                        early=early_close(n.date()), ny=n.strftime("%H:%M"), london=n.astimezone(LDN).strftime("%H:%M"), date=n.strftime("%a %d %b"),
                        exit_ny=stop_at.strftime("%H:%M"), exit_london=stop_at.astimezone(LDN).strftime("%H:%M"), max_contracts=self.cfg["max_contracts"], events=self.events())
