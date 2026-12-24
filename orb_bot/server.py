"""ORB funded-account bot. Start with:  python server.py      Needs Python 3.10+ and: pip install pynput pillow pyperclip tzdata

Two separate doors:
  * port 8080, for TradingView only: accepts alerts at /hook/<secret> and nothing else. This is the one you make reachable from the internet.
  * port 8081, the control panel: password protected, this computer only unless you change "panel_host". Never expose it to the internet.
"""
import base64, hmac, json, os, queue, secrets, socket, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from core import Bot

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("ORB_BOT_DATA", os.path.join(HERE, "data"))


def config():
    p = os.path.join(DATA, "config.json"); os.makedirs(DATA, exist_ok=True)
    if not os.path.exists(p):
        c = dict(method="click", bracket_unit="ticks", wait_fill_seconds=10, traderspost_url="", max_contracts=2, max_stop_points=1200, hook_secret=secrets.token_urlsafe(24), panel_password=secrets.token_urlsafe(9),
                 hook_port=8080, panel_port=8081, panel_host="127.0.0.1", notify_url="")
        with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f: json.dump(c, f, indent=1)
    with open(p, encoding="utf-8") as f: c = json.load(f)
    if len(c["hook_secret"]) < 16 or len(c["panel_password"]) < 8: sys.exit("config.json: hook_secret needs 16+ characters and panel_password 8+")
    if c["method"] not in ("click", "traderspost") or c["bracket_unit"] not in ("ticks", "points", "dollars", "price"): sys.exit("config.json: method or bracket_unit is not one the bot knows")
    if c["traderspost_url"] and not c["traderspost_url"].startswith("https://"): sys.exit("config.json: traderspost_url must start with https://")
    return c


def sender(url):
    def send(m):
        r = urllib.request.Request(url, json.dumps(m).encode(), {"Content-Type": "application/json", "User-Agent": "orb-bot"})
        try:
            with urllib.request.urlopen(r, timeout=10) as a: t = a.read(2000).decode("utf-8", "replace")
            try: ok = json.loads(t).get("success") is not False
            except (ValueError, AttributeError): ok = True
            return ("ok", "accepted by TradersPost") if ok else ("rejected", t[:200])
        except urllib.error.HTTPError as e:
            return ("rejected" if 400 <= e.code < 500 else "unknown"), f"HTTP {e.code} {e.read(200).decode('utf-8', 'replace')}"
        except Exception as e:                               # timeout or lost connection: it may have arrived
            return "unknown", type(e).__name__ + ": " + str(getattr(e, "reason", e))[:120]
    return send


def notifier(url):
    def go(text):
        try: urllib.request.urlopen(urllib.request.Request(url, text.encode(), {"User-Agent": "orb-bot"}), timeout=10).close()
        except Exception as e: print("phone message failed:", type(e).__name__, flush=True)
    return (lambda text: threading.Thread(target=go, args=(text,), daemon=True).start()) if url else (lambda text: None)


class Base(BaseHTTPRequestHandler):
    timeout = 15
    server_version, sys_version = "bot", ""
    def log_message(self, *a): pass
    def reply(self, code, body=b"", kind="text/plain; charset=utf-8", **h):
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Frame-Options", "DENY")
        for k, v in h.items(): self.send_header(k.replace("_", "-"), v)
        self.end_headers(); self.wfile.write(body)
    def body(self, most):
        try: n = int(self.headers.get("Content-Length", ""))
        except ValueError: return None
        return self.rfile.read(n) if 0 < n <= most else None


def hook_handler(secret, q):
    class Hook(Base):
        def do_GET(self): self.reply(404)
        def do_POST(self):
            if not hmac.compare_digest(self.path.encode(), f"/hook/{secret}".encode()): self.close_connection = True; return self.reply(404)
            b = self.body(10_000)
            if b is None: self.close_connection = True; return self.reply(400)
            q.put(b.decode("utf-8", "replace")); self.reply(200, b"ok")     # answer at once: TradingView gives up after a few seconds
    return Hook


def panel_handler(bot, password, token):
    with open(os.path.join(HERE, "panel.html"), encoding="utf-8") as f: page = f.read().replace("__TOKEN__", token).encode()
    want = "Basic " + base64.b64encode(f"orb:{password}".encode()).decode()
    class Panel(Base):
        def allowed(self):
            if hmac.compare_digest(self.headers.get("Authorization", "").encode(), want.encode()): return True
            time.sleep(1); self.close_connection = True; self.reply(401, b"Password needed", WWW_Authenticate='Basic realm="ORB bot"'); return False
        def do_GET(self):
            if not self.allowed(): return
            if self.path == "/": self.reply(200, page, "text/html; charset=utf-8")
            elif self.path == "/state": self.reply(200, json.dumps(bot.view()).encode(), "application/json")
            else: self.reply(404)
        def do_POST(self):
            if not self.allowed(): return
            b = self.body(2000)
            if self.path != "/do" or b is None or not hmac.compare_digest(self.headers.get("X-Token", "").encode(), token.encode()): self.close_connection = True; return self.reply(403)
            try: m = json.loads(b); r = bot.command(m["do"], m.get("value"))
            except (ValueError, KeyError, TypeError): return self.reply(400)
            self.reply(200, json.dumps({"result": r}).encode(), "application/json")
    return Panel


def start(c, data=DATA, clicker=None):
    """Start everything; returns (bot, servers, queue)."""
    if clicker: bot = Bot(data, c, clicker.send, notifier(c["notify_url"]), rehearse=clicker.rehearse, not_ready=clicker.missing, arm=clicker.arm)
    else: bot = Bot(data, c, sender(c["traderspost_url"]), notifier(c["notify_url"]), not_ready=lambda p: None if c["traderspost_url"] else "Add your TradersPost webhook address to config.json, then restart.")
    q = queue.Queue(maxsize=200)
    def alerts():
        while True:
            raw = q.get()
            try: bot.handle(raw)
            except Exception as e: bot.log("alarm", f"Problem with an alert ({type(e).__name__}: {e}). Check Tradovate.", True)
            q.task_done()
    def clock():
        while True:
            try: bot.tick()
            except Exception as e: bot.log("alarm", f"Problem in the exit timer ({type(e).__name__}: {e}). Check Tradovate.", True); time.sleep(55)
            time.sleep(5)
    def watch():                                             # looks at Tradovate every half minute, never while an order is being placed
        while True:
            with bot.exit_lock: r = clicker.check(bot.s["phase"])
            bot.saw_screen(*r)
            if getattr(clicker, "lost", 0) >= 2 and os.environ.get("INVOCATION_ID"):     # a service on the Pi: start again, connected to the new screen
                bot.log("setting", "Lost the private screen: restarting the bot"); time.sleep(1); os._exit(3)
            time.sleep(30 if r[0] else 10)
    S = [ThreadingHTTPServer(("127.0.0.1", c["hook_port"]), hook_handler(c["hook_secret"], q)),
         ThreadingHTTPServer((c["panel_host"], c["panel_port"]), panel_handler(bot, c["panel_password"], secrets.token_urlsafe(24)))]
    for t in (alerts, clock, *([watch] if clicker else []), *(s.serve_forever for s in S)): threading.Thread(target=t, daemon=True).start()
    return bot, S, q


if __name__ == "__main__":
    try:
        c = config(); k = None
        if c["method"] == "click":
            try: from clicker import Clicker
            except ImportError as e: sys.exit(f"Something is missing ({e}). Run:  pip install pynput pillow pyperclip tzdata")
            k = Clicker(DATA, c)
        bot, S, _ = start(c, DATA, k)
    except OSError as e: sys.exit(f"Could not start ({e}). Is the bot already running?")
    bot.log("setting", f"Bot started in {bot.s['mode']} mode")
    print(f"Control panel:  http://{'127.0.0.1' if c['panel_host'] == '127.0.0.1' else socket.gethostname()}:{S[1].server_port}   user: orb   password: in {os.path.join(DATA, 'config.json')}")
    print(f"TradingView alerts arrive on port {S[0].server_port}; the secret address ending is in the same file (README step 9). Stop with Ctrl+C.", flush=True)
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt: bot.log("setting", "Bot stopped")
