"""Offline tests: no internet, no orders. Run: python test_orb_bot.py   The entry messages are built from nq_orb_prop.pine itself."""
import base64, datetime as dt, http.client, json, os, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import server, test_early_close as te, test_nq_orb_prop_json as tp
from core import Bot, NY, early_close, expiry
CFG = dict(traderspost_url="https://example.invalid/x", max_contracts=2, max_stop_points=1200)


def msg(side="buy", phase="Evaluation", **kw):
    ns = tp.build(phase=phase); buy = side == "buy"
    m = json.loads(ns["orderJson"](side, 26600.0, 26200.0 if buy else 27000.0, (26902.0 if buy else 26298.0) if phase == "Evaluation" else None, "x"))
    m.update(kw); return {k: v for k, v in m.items() if v is not None}
EXIT = tp.build()["exitJson"]


class Rig:
    def __init__(self, when="2026-12-22 05:00", live=True, answers=(), folder=None):
        self.sent, self.told, self.answers = [], [], list(answers); self.at(when); self.dir = folder or tempfile.mkdtemp()
        self.b = self.boot()
        if live: assert self.b.command("mode", "LIVE") == "ok"
    def at(self, s): self.t = dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=NY)
    def boot(self): return Bot(self.dir, CFG, self.send, self.told.append, lambda: self.t.astimezone(dt.timezone.utc))
    def send(self, m): self.sent.append(m); return self.answers.pop(0) if self.answers else ("ok", "")
    def go(self, m): return self.b.handle(m if isinstance(m, str) else json.dumps(m))


def test_calendar_matches_pine():
    rule, d = te.date_rule("nq_orb_prop.pine"), dt.date(2021, 1, 1)
    while d.year < 2036: assert early_close(d) == bool(rule(d)), d; d += dt.timedelta(1)
    assert expiry("MNQH2027") == dt.date(2027, 3, 19) and expiry("MNQ1!") is None and expiry(None) is None

def test_normal_day():
    r = Rig(); assert r.go("INFO (automation ON: MNQH2027) ORB | range set 26500.00 - 26600.00 | x") == "info" and "26500" in r.b.view()["day"]["range"]
    m = msg(); assert r.go(m) == "ok" and r.sent == [m] and r.b.view()["day"]["entry"]["risk"] == 1600
    r.at("2026-12-22 15:55"); assert r.b.tick() is None and r.go(EXIT) == "ok" and r.sent[-1]["action"] == "exit"
    r.at("2026-12-22 15:57"); assert r.b.tick() is None and r.go(EXIT) == "already" and len(r.sent) == 2
    r.at("2026-12-23 05:00"); assert r.go(msg("sell")) == "ok" and len(r.sent) == 3
    f = Rig(); f.b.command("phase", "Funded"); assert f.go(msg(phase="Funded")) == "ok" and "takeProfit" not in f.sent[0]

def test_practice_sends_nothing():
    r = Rig(live=False); assert r.go(msg()) == "practice"; r.at("2026-12-22 15:55"); assert r.go(EXIT) == "practice"; r.at("2026-12-22 16:30"); r.b.tick(); assert r.sent == []

def test_bad_entries_refused():
    sl = lambda p: {"type": "stop", "stopPrice": p}
    for kw in (dict(quantity=3), dict(quantity=0), dict(quantity=2.0), dict(quantity=True), dict(quantity="2"), dict(ticker="NQH2027"), dict(ticker="MNQ1!"), dict(ticker="MNQZ2026"), dict(ticker="MNQZ2027"),
               dict(ticker=["x"]), dict(stopLoss=None), dict(stopLoss=sl(26700.0)), dict(stopLoss=sl(25000.0)), dict(stopLoss=sl(float("nan"))), dict(stopLoss=sl("26200")), dict(takeProfit=None),
               dict(takeProfit={"limitPrice": 26500.0}), dict(signalPrice=None), dict(orderType="limit"), dict(cancel=False), dict(extras={"phase": "Funded"}), dict(extras="x"), dict(quantityType="dollar_amount"),
               dict(action="add"), dict(action=None), dict(action=["buy"]), dict(ignoreTradingWindows=True)):
        r = Rig(); assert r.go(msg(**kw)) == "refused" and not r.sent and r.told, kw
    for w in ("2026-12-22 03:29", "2026-12-22 15:55", "2026-12-24 12:55", "2026-12-26 05:00"): r = Rig(w); assert r.go(msg()) == "refused" and not r.sent, w
    r = Rig(); r.b.command("pause", True); assert r.go(msg()) == "refused"; r.b.command("pause", False); assert r.go(msg()) == "ok"
    for x in ("", "[]", "7", "null", "{", "hello"): assert Rig().go(x) == "info"

def test_one_entry_a_day_even_after_restart_or_failure():
    for a in (("ok", ""), ("unknown", "timeout"), ("rejected", "HTTP 400")):
        r = Rig(answers=[a]); assert r.go(msg()) == a[0] and r.go(msg("sell")) == "refused"; r.b = r.boot(); assert r.b.s["mode"] == "live" and r.go(msg()) == "refused" and len(r.sent) == 1

def test_entry_is_saved_before_sending():
    r = Rig()
    def die(m): raise KeyboardInterrupt
    r.b.send = die
    try: r.go(msg())
    except KeyboardInterrupt: pass
    r.b = r.boot(); assert r.go(msg()) == "refused" and r.b.owes_exit(); r.at("2026-12-22 15:56"); assert r.b.tick() == "ok" and r.sent[-1]["action"] == "exit"

def test_backup_exit():
    r = Rig(answers=[("ok", ""), ("unknown", "timeout"), ("rejected", "x")]); r.go(msg()); r.b.command("pause", True)
    r.at("2026-12-22 15:55"); assert r.b.tick() is None
    r.at("2026-12-22 15:56"); assert r.b.tick() == "unknown" and r.b.tick() is None
    r.at("2026-12-22 15:57"); assert r.b.tick() == "rejected"; r.at("2026-12-22 15:58"); assert r.b.tick() == "ok"; r.at("2026-12-22 15:59"); assert r.b.tick() is None
    e = Rig("2026-12-24 05:00"); e.go(msg()); e.at("2026-12-24 12:55"); assert e.b.tick() is None; e.at("2026-12-24 12:56"); assert e.b.tick() == "ok"

def test_missed_exit_is_not_forgotten():
    r = Rig(); r.go(msg()); r.at("2026-12-23 05:00"); r.b = r.boot(); assert r.go(msg("sell")) == "refused" and r.b.tick() == "ok" and r.go(msg("sell")) == "ok"

def test_exit_when_switched_to_practice_and_close_button():
    r = Rig(); r.go(msg()); r.b.command("mode", "practice"); r.at("2026-12-22 15:55"); assert r.go(EXIT) == "ok"
    r = Rig(); r.go(msg()); assert r.b.command("close") == "ok" and r.b.command("close") == "ok" and len(r.sent) == 3
    r = Rig(); assert r.go(json.dumps({"action": "exit", "ticker": "garbage"})) == "refused" and not r.sent
    r = Rig(live=False); r.b.not_ready = lambda p: "calibrate"; assert r.b.command("mode", "LIVE") == "calibrate" and r.b.s["mode"] == "practice"

def test_failed_close_is_retried_and_can_be_confirmed_by_hand():
    r = Rig(answers=[("ok", ""), ("unknown", "x"), ("rejected", "x")]); r.go(msg()); assert "no unconfirmed" in r.b.command("closed") and r.b.owes_exit()
    assert r.b.command("close") == "unknown" and r.b.tick() is None; r.at("2026-12-22 05:01"); assert r.b.tick() == "rejected"
    assert r.b.command("closed") == "ok" and not r.b.owes_exit(); r.at("2026-12-22 15:57"); assert r.b.tick() is None and len(r.sent) == 3 and r.go(msg()) == "refused"

def test_practice_rehearses_and_screen_alarm():
    r, seen = Rig(live=False), []; r.b.rehearse = lambda m: (seen.append(m["action"]), ("rejected", "popup"))[1] if len(seen) > 0 else (seen.append(m["action"]), ("ok", "fine"))[1]
    assert r.go(msg()) == "practice" and not r.told; r.at("2026-12-22 15:55"); r.go(EXIT); assert seen == ["buy", "exit"] and "FAILED" in r.told[-1] and not r.sent
    r = Rig("2026-12-22 03:10"); r.b.saw_screen(False, "logged out"); assert not r.told; r.at("2026-12-22 03:16"); [r.b.saw_screen(False, "logged out") for _ in range(3)]; assert len(r.told) == 1
    r.b.saw_screen(True, "ready"); r.b.saw_screen(False, "logged out"); assert len(r.told) == 2

def test_ticket_filled_in_at_0830():
    R = "INFO (automation ON: MNQH2027) ORB E prop (%s, 2 MNQ) | range set 26500.00 - 26600.00 | buy stop 26600.00 (SL 26200.00, TP %s) | sell stop 26500.00 (SL 26900.00, TP 26198.00)"
    r, got = Rig(), []; r.b.arm = lambda m: (got.append(m), ("ok", "filled"))[1]; r.go(R % ("Evaluation", "26902.00"))
    assert got == [dict(quantity=2, signalPrice=26600.0, stopLoss=dict(stopPrice=26200.0), takeProfit=dict(limitPrice=26902.0), extras=dict(phase="Evaluation"))] and not r.sent
    r.go(R % ("Funded", "none")); r.go("AUTOMATION PAUSED (x) " + R % ("Evaluation", "26902.00")); assert len(got) == 1
    r.b.command("phase", "Funded"); r.go(R % ("Funded", "none")); assert len(got) == 2 and "takeProfit" not in got[1]

def test_close_button_waits_for_entry_in_flight():
    r = Rig(); inside, go, order = threading.Event(), threading.Event(), []
    def slow(m):
        if m["action"] != "exit": inside.set(); go.wait(5)
        order.append(m["action"]); return "ok", ""
    r.b.send = slow; a = threading.Thread(target=r.go, args=(msg(),)); a.start(); inside.wait(5)
    c = threading.Thread(target=r.b.command, args=("close",)); c.start(); time.sleep(.2); go.set(); a.join(); c.join(); assert order == ["buy", "exit"] and not r.b.owes_exit()

def test_web_end_to_end():
    got, codes = [], [200, 200]
    class TP(BaseHTTPRequestHandler):
        def do_POST(s):
            got.append(json.loads(s.rfile.read(int(s.headers["Content-Length"])))); c = codes.pop(0) if codes else 200; s.send_response(c); s.send_header("Content-Length", "16"); s.end_headers(); s.wfile.write(b'{"success":true}')
        def log_message(s, *a): pass
    fake = HTTPServer(("127.0.0.1", 0), TP); threading.Thread(target=fake.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{fake.server_port}/"
    c = dict(CFG, traderspost_url=url, hook_secret="s" * 24, panel_password="p" * 10, hook_port=0, panel_port=0, panel_host="127.0.0.1", notify_url="")
    bot, S, q = server.start(c, tempfile.mkdtemp()); bot.now = lambda: dt.datetime(2026, 12, 22, 10, tzinfo=dt.timezone.utc)
    def call(i, method, path, body=None, h={}):
        k = http.client.HTTPConnection("127.0.0.1", S[i].server_port, timeout=10); k.request(method, path, body, h); r = k.getresponse(); return r.status, r.read()
    au = {"Authorization": "Basic " + base64.b64encode(b"orb:" + b"p" * 10).decode()}
    assert call(0, "POST", "/hook/wrong", "x")[0] == 404 and call(0, "GET", "/")[0] == 404 and call(0, "GET", "/state")[0] == 404
    assert call(0, "POST", "/hook/" + "s" * 24, "x" * 20000)[0] == 400 and call(1, "GET", "/")[0] == 401 and call(1, "GET", "/state")[0] == 401
    page = call(1, "GET", "/", None, au)[1].decode(); tok = page.split('tok="')[1].split('"')[0]
    assert call(1, "POST", "/do", '{"do":"mode","value":"LIVE"}', au)[0] == 403 and bot.s["mode"] == "practice"
    assert call(1, "POST", "/do", '{"do":"mode","value":"LIVE"}', {**au, "X-Token": tok})[0] == 200 and bot.s["mode"] == "live"
    assert call(0, "POST", "/hook/" + "s" * 24, json.dumps(msg()))[0] == 200; q.join(); assert got == [msg()]
    assert json.loads(call(1, "GET", "/state", None, au)[1])["day"]["entry"]["result"] == "ok"
    call(0, "POST", "/hook/" + "s" * 24, EXIT); q.join(); assert got[-1]["action"] == "exit" and not bot.owes_exit()
    s = server.sender(url); codes[:] = [400, 500]; assert s({})[0] == "rejected" and s({})[0] == "unknown"; fake.shutdown(); fake.server_close(); assert s({})[0] == "unknown"
    [x.shutdown() for x in S]


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); n += 1; print("ok", k)
    print(n, "tests passed")
