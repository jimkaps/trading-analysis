"""Moves the mouse and clicks in Tradovate. Used by server.py; the positions come from calibrate.py.

  * Before anything is clicked, each place must look exactly as it did in the calibration: right account, no open position, brackets on, buttons in place.
    A moved window, a popup, a logout or the wrong account means: no click.
  * Numbers typed into the ticket are copied back and compared before the order button is touched.
  * An entry is clicked once. "ok" means Tradovate's position box changed; if it didn't, the answer is "unknown", never a second click.
  * After an exit the position box must be back to "no position".
"""
import json, math, os, sys, time
if sys.platform == "win32":                                  # real pixels on screens with display scaling; must come before pynput
    import ctypes
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError): pass
from PIL import Image, ImageChops, ImageGrab
import pyperclip
if sys.platform.startswith("linux"): pyperclip.set_clipboard("xclip")      # Debian's version would otherwise look for Gtk
from pynput.keyboard import Controller as Keyboard, Key
from pynput.mouse import Button, Controller as Mouse

# name: (kind, what to point at).  spot = one point; button = one point plus a picture; box = two corners plus a picture
ITEMS = {
    "park": ("spot", "an EMPTY part of the Tradovate page where the mouse does nothing, not even when it clicks (not on the chart)"),
    "account": ("box", "the account name or number (it must be readable inside the box)"),
    "flat": ("box", "the position size, now showing 0 / flat. Tight around that number: no prices or P&L inside"),
    "contract": ("box", "the contract name in the order ticket, e.g. MNQH2027 or MNQH7 (only the name, no prices)"),
    "qty": ("spot", "the quantity field of the order ticket"),
    "stop": ("spot", "the Stop Loss number field"),
    "target": ("spot", "the Profit (target) number field"),
    "bracket_Evaluation": ("box", "the two checkboxes, Stop Loss ON and Profit ON (only the boxes, not the numbers)"),
    "bracket_Funded": ("box", "the two checkboxes, Stop Loss ON and Profit OFF (only the boxes, not the numbers)"),
    "buy": ("button", "the button that BUYS at market"),
    "sell": ("button", "the button that SELLS at market"),
    "exit": ("button", "the button that closes the position at market AND cancels orders"),
}
LABEL = {"account": "the account name", "contract": "the contract name", "flat": "the 'no position' box", "bracket_Evaluation": "the Stop Loss / Profit checkboxes", "bracket_Funded": "the Stop Loss / Profit checkboxes",
         "buy": "the Buy button", "sell": "the Sell button", "exit": "the Exit button"}
HALF = (32, 9)                                               # a button's picture: 64 x 18 pixels around the point


class NotClicked(Exception):
    """Something was wrong before the order button was touched."""


class Clicker:
    done_entry, done_exit = "Tradovate shows a position", "Tradovate shows no position"

    def __init__(self, folder, cfg):
        self.dir, self.cfg, self.file = os.path.join(folder, "screen"), cfg, os.path.join(folder, "screen", "places.json")
        os.makedirs(self.dir, exist_ok=True); self.mouse, self.keys = Mouse(), Keyboard()
        self.wait_fill = cfg.get("wait_fill_seconds", 10); self.places = {}; self.filled = None
        if os.path.exists(self.file):
            with open(self.file, encoding="utf-8") as f: self.places = json.load(f)
        if sys.platform == "win32": ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)     # keep the PC and screen awake while the bot runs

    # ---------------------------------------------------------------- looking
    def grab(self):
        return ImageGrab.grab().convert("RGB")

    def box(self, n):
        p = self.places[n]
        return tuple(p["box"]) if "box" in p else (p["x"] - HALF[0], p["y"] - HALF[1], p["x"] + HALF[0], p["y"] + HALF[1])

    def picture(self, n):
        with Image.open(os.path.join(self.dir, n + ".png")) as i: return i.convert("RGB")

    @staticmethod
    def changed(a, b):
        """How many pixels clearly differ."""
        if a.size != b.size: return 10**9
        r, g, c = ImageChops.difference(a, b).split()
        return ImageChops.lighter(ImageChops.lighter(r, g), c).point(lambda v: 255 if v > 48 else 0).histogram()[255]

    def same(self, n, shot, ref=None):
        a = shot.crop(self.box(n)); most = a.size[0] * a.size[1] * 0.03 if ITEMS[n][0] == "button" else 3
        return self.changed(a, self.picture(ref or n)) <= most

    def missing(self, phase):
        need = [n for n in ITEMS if not n.startswith("bracket_") and (n != "target" or phase == "Evaluation")] + ["bracket_" + phase]
        m = [n for n in need if n not in self.places]
        return "Run calibrate.py first (still to do: " + ", ".join(m) + ")" if m else None

    def problem(self, names, shot=None):
        shot = shot or self.grab()
        if list(shot.size) != self.places["size"]: return "the screen size has changed since calibration"
        bad = [LABEL[n] for n in names if not self.same(n, shot)]
        return "the screen does not look right at " + ", ".join(bad) if bad else None

    def check(self, phase):
        """(good, text). Looks only: never touches the mouse."""
        try:
            why = self.missing(phase)
            if why: return False, why
            self.mouse.position; shot = self.grab(); flat = self.same("flat", shot)      # the mouse too: its connection can die on its own
            why = self.problem(["account", "contract", "bracket_" + phase, "buy", "sell", "exit"] if flat else ["account"], shot)
            self.lost = 0; return (False, why) if why else (True, "Tradovate is ready, no position" if flat else "Tradovate shows a position")
        except Exception as e:
            self.lost = getattr(self, "lost", 0) + 1; return False, f"can't read the screen ({type(e).__name__}). Is the computer locked?"

    # ---------------------------------------------------------------- moving
    def move(self, n):
        x, y = self.places[n]["x"], self.places[n]["y"]
        x0, y0 = self.mouse.position
        for i in range(1, 13): self.mouse.position = (round(x0 + (x - x0) * i / 12), round(y0 + (y - y0) * i / 12)); time.sleep(0.015)
        time.sleep(0.1); a, b = self.mouse.position
        if abs(a - x) > 2 or abs(b - y) > 2: raise NotClicked("someone else is moving the mouse")

    def combo(self, k):
        with self.keys.pressed(Key.cmd if sys.platform == "darwin" else Key.ctrl): self.keys.tap(k)
        time.sleep(0.08)

    def select(self, n):
        """Everything in this field, and only this field: Ctrl+A can highlight the whole page and hide what the bot checks."""
        self.move(n); self.mouse.click(Button.left); time.sleep(0.25); self.keys.tap(Key.end); time.sleep(0.05)
        with self.keys.pressed(Key.shift): self.keys.tap(Key.home)
        time.sleep(0.1)

    def type_into(self, n, text):
        self.select(n); self.keys.type(text); time.sleep(0.1); self.keys.tap(Key.tab); time.sleep(0.6)
        for _ in range(3):                                   # reading back is harmless, so a slow page gets three chances
            pyperclip.copy(""); self.select(n); self.combo("c"); got = ""
            for _ in range(8):
                got = pyperclip.paste().strip().replace(",", "").replace("$", "")
                if got: break
                time.sleep(0.1)
            try:
                if math.isclose(float(got), float(text), abs_tol=1e-6): return
            except ValueError: pass
            time.sleep(0.7)
        raise NotClicked(f"typed {text} into the {n} field but it shows {got[:20]!r}")

    def amount(self, price, level, qty):
        """Stop or target in the unit the ticket uses."""
        pts = round(abs(price - level) * 4) / 4; u = self.cfg.get("bracket_unit", "ticks")
        v = {"ticks": pts * 4, "points": pts, "dollars": pts * 2 * qty, "price": round(level * 4) / 4}[u]
        return str(int(v)) if v == int(v) else f"{v:.2f}"

    def prepare(self, m):
        """Everything up to, but not including, the click on Buy or Sell."""
        phase = m["extras"]["phase"]; t0 = time.monotonic(); side = {"buy": "buy", "sell": "sell"}.get(m["action"])
        why = self.missing(phase)
        if why: raise NotClicked(why)
        have = self.places["contract"].get("name")
        if m.get("ticker", have) != have: raise NotClicked(f"the alert is for {m['ticker']}, but the ticket was calibrated for {have}")
        names = ["account", "contract", "flat", "bracket_" + phase, "buy", "sell", "exit"]
        self.move("park"); time.sleep(0.3); why = self.problem(names)
        if why: raise NotClicked(why)
        want = dict(qty=str(m["quantity"]), stop=self.amount(m["signalPrice"], m["stopLoss"]["stopPrice"], m["quantity"]))
        if phase == "Evaluation": want["target"] = self.amount(m["signalPrice"], m["takeProfit"]["limitPrice"], m["quantity"])
        shot = self.grab(); f = self.filled                  # already filled in at 08:30 and untouched since? Then nothing needs typing
        if not (f and f[0] == want and all(self.changed(shot.crop(self.box(n)), p) <= 3 for n, p in f[1].items())):
            self.filled = None
            for n, v in want.items(): self.type_into(n, v)
            self.move("park"); self.mouse.click(Button.left); time.sleep(0.4)      # on nothing: takes the focus ring off the fields and boxes
            shot = self.grab(); why = self.problem(names, shot)
            if why: raise NotClicked(why)
            self.filled = (want, {n: shot.crop(self.box(n)) for n in want})
        if side is None: return None
        if time.monotonic() - t0 > 25: raise NotClicked("filling in the ticket took too long")
        self.move(side); return side

    # ---------------------------------------------------------------- what the bot calls
    def arm(self, m):
        """08:30: fill in the ticket so that the breakout only needs a look and a click."""
        try: self.prepare({**m, "action": "fill"}); return "ok", "the ticket is filled in and waiting"
        except Exception as e: return "rejected", str(e) or type(e).__name__

    def rehearse(self, m):
        """Practice: the same steps, with the mouse ending on the button, not clicked."""
        try:
            if m["action"] == "exit":
                self.exit_place(); self.move("exit"); return "ok", "the mouse is on Exit, not clicked"
            return "ok", f"ticket filled in, the mouse is on {self.prepare(m).capitalize()}, not clicked"
        except Exception as e: return "rejected", str(e) or type(e).__name__

    def send(self, m):
        return self.close() if m["action"] == "exit" else self.enter(m)

    def enter(self, m):
        try: self.prepare(m)
        except Exception as e: return "rejected", "nothing was clicked: " + (str(e) or type(e).__name__)
        try:
            self.mouse.click(Button.left); time.sleep(0.3); self.move("park")
            end, last = time.monotonic() + self.wait_fill, None
            while time.monotonic() < end:
                time.sleep(0.4); shot = self.grab(); now = shot.crop(self.box("flat"))
                if self.problem(["account"], shot) or self.same("flat", shot): last = None; continue
                if last and self.changed(now, last) <= 3:    # the same new number twice in a row
                    shot.crop(self.box("exit")).save(os.path.join(self.dir, "exit_open.png")); return "ok", self.done_entry
                last = now
            return "unknown", "clicked, but no position appeared"
        except Exception as e: return "unknown", f"clicked, then: {str(e) or type(e).__name__}"

    def exit_place(self):
        """The Exit button may change colour with a position open, so unmoved Buy and Sell buttons also prove the page is in place."""
        why = self.missing_exit()
        if why: raise NotClicked(why)
        self.move("park"); time.sleep(0.3); shot = self.grab(); why = self.problem(["account"], shot)
        if why: raise NotClicked(why)
        seen = os.path.exists(os.path.join(self.dir, "exit_open.png")) and self.same("exit", shot, "exit_open")
        if not (seen or self.same("exit", shot) or not self.problem(["buy", "sell"], shot)): raise NotClicked("the screen does not look right at the Exit button")

    def missing_exit(self):
        m = [n for n in ("park", "account", "flat", "buy", "sell", "exit") if n not in self.places]
        return "Run calibrate.py first" if m else None

    def close(self):
        try: self.exit_place(); self.move("exit")
        except Exception as e: return "rejected", "nothing was clicked: " + (str(e) or type(e).__name__)
        try:
            self.mouse.click(Button.left); time.sleep(0.3); self.move("park"); end, n = time.monotonic() + self.wait_fill, 0
            while time.monotonic() < end:
                time.sleep(0.4); shot = self.grab(); n = n + 1 if self.same("flat", shot) and not self.problem(["account"], shot) else 0
                if n == 2: return "ok", self.done_exit
            return "unknown", "clicked Exit, but a position still shows"
        except Exception as e: return "unknown", f"clicked Exit, then: {str(e) or type(e).__name__}"

    # ---------------------------------------------------------------- calibration
    def learn(self, n, points, name=None):
        """points: [(x, y)] or two corners. Returns None or what is wrong."""
        kind = ITEMS[n][0]; old = self.places.get(n)
        if kind == "box":
            (a, b), (c, d) = points; b_ = [min(a, c), min(b, d), max(a, c), max(b, d)]
            if b_[2] - b_[0] < 6 or b_[3] - b_[1] < 6: return "that box is too small"
            self.places[n] = dict(box=b_)
        else: self.places[n] = dict(x=points[0][0], y=points[0][1])
        if n != "park" and "park" in self.places: self.move("park"); time.sleep(0.5)
        looks = [self.grab()]
        if kind != "spot":
            for _ in range(5): time.sleep(0.5); looks.append(self.grab())
            crops = [s.crop(self.box(n)) for s in looks]; why = None
            if any(self.changed(c, crops[0]) > 3 for c in crops): why = "that part of the screen keeps changing: leave out prices and P&L"
            elif max(hi - lo for lo, hi in crops[0].getextrema()) < 40: why = "there is nothing readable there"
            if why:
                if old: self.places[n] = old
                else: del self.places[n]
                return why
            crops[0].save(os.path.join(self.dir, n + ".png"))
        if name: self.places[n]["name"] = name
        self.places["size"] = list(looks[0].size)
        with open(self.file + ".tmp", "w", encoding="utf-8") as f: json.dump(self.places, f, indent=1)
        os.replace(self.file + ".tmp", self.file)
