"""Real mouse and keyboard against a stand-in trading page (NOT Tradovate) on a virtual screen. Linux only: needs Xvfb, xclip and Chromium.
Run: python test_clicker.py
On the Pi's private screen: start pi_screen.sh with ORB_URL=http://127.0.0.1:8765, then DISPLAY=:5 CLICK_TEST=1 (and 2) TEST_PORT=8765 python3 test_clicker.py"""
import json, os, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
if __name__ == "__main__" and not os.environ.get("CLICK_TEST"):
    P = [subprocess.Popen(["xvfb-run", "-n", str(int(os.environ.get("SCREEN", 90)) + i), "-s", "-screen 0 1280x800x24", sys.executable, os.path.abspath(__file__)], env={**os.environ, "CLICK_TEST": h}) for i, h in enumerate("12")]
    sys.exit(max([p.wait() for p in P]))                 # two halves side by side, each on its own virtual screen
PAGE = """<body style="margin:0;font:16px sans-serif;background:#1b2028;color:#eee"><style>.a{position:absolute}button{width:140px;height:36px;font-size:15px;border:0;color:#fff}input[type=text]{width:90px}</style>
<div class=a id=all style="inset:0"><div class=a id=acc style="left:40px;top:20px">LFE-50K-00123</div><div class=a style="left:400px;top:20px">P&L <span id=pl>0</span></div>
<div class=a id=con style="left:240px;top:80px">MNQH7</div><div class=a style="left:40px;top:80px">Position</div><div class=a id=pos style="left:140px;top:80px">0</div>
<input type=text class=a id=qty style="left:140px;top:140px" value=1><input type=checkbox class=a id=cs checked style="left:40px;top:182px"><input type=text class=a id=stop style="left:140px;top:180px" value=20>
<input type=checkbox class=a id=ct checked style="left:40px;top:222px"><input type=text class=a id=target style="left:140px;top:220px" value=40>
<button class=a id=buy style="left:40px;top:300px;background:#177a4c">Buy Market</button><button class=a id=sell style="left:220px;top:300px;background:#a33">Sell Market</button>
<button class=a id=exit style="left:40px;top:360px;background:#555">Exit and Cancel</button></div>
<div class=a id=pop hidden style="left:20px;top:280px;width:420px;height:140px;background:#fff;color:#000">Your session is about to expire</div><script>
const $=i=>document.getElementById(i);let p=0,o={},seen=0,log=(k)=>fetch('/log',{method:'POST',body:JSON.stringify({k,qty:$('qty').value,stop:$('stop').value,target:$('target').value})});
function set(n){setTimeout(()=>{p=n;$('pos').textContent=n;$('exit').style.background=n?'#c60':'#555'},400)}
$('buy').onclick=()=>{log('buy');if(!o.nofill)set(+$('qty').value)};$('sell').onclick=()=>{log('sell');if(!o.nofill)set(-$('qty').value)};$('exit').onclick=()=>{log('exit');if(!o.noexit)set(0)};
async function tick(){try{$('pl').textContent=(Math.random()*999).toFixed(2);o=await(await fetch('/o?'+seen)).json();$('pop').hidden=!o.pop;$('all').style.visibility=o.out?'hidden':'visible';$('all').style.top=(o.shift||0)+'px';
$('acc').textContent=o.acc||'LFE-50K-00123';$('con').textContent=o.con||'MNQH7';$('cs').checked=!o.nostop;if(o.ro&&!$('stop').readOnly)$('stop').value=20;$('stop').readOnly=!!o.ro;if(o.pos!==undefined&&o.pos!=p)set(o.pos);seen=o.v||0}catch(e){}setTimeout(tick,100)}tick()</script>"""
O, LOG, SEEN = {}, [], [0]


class Web(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, b, t="text/html"): self.send_response(200); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if not self.path.startswith("/o"): return self.out(PAGE.encode())
        SEEN[0] = int(self.path.partition("?")[2] or 0); self.out(json.dumps(O).encode(), "application/json")
    def do_POST(self): LOG.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.out(b"")


def main():
    from clicker import Clicker
    from test_orb_bot import msg
    w = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("TEST_PORT", 0))), Web); threading.Thread(target=w.serve_forever, daemon=True).start()
    b = None if os.environ.get("TEST_PORT") else subprocess.Popen([os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium"), "--no-sandbox", "--kiosk", "--no-first-run", "--test-type", "--enable-automation", "--disable-background-networking", "--disable-component-update", "--window-size=1280,800", "--window-position=0,0", "--disable-gpu",
                          "--user-data-dir=" + tempfile.mkdtemp(), f"http://127.0.0.1:{w.server_port}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n = 0
    def ok(name, cond, *info):
        nonlocal n
        if not cond: c.grab().save(os.path.join(tempfile.gettempdir(), "click_test_failed" + os.environ["CLICK_TEST"] + ".png")); print("FAILED", name, info, LOG[-3:]); raise SystemExit(1)
        n += 1; print("ok", name)
    def world(**o):                                         # waits until the page says it shows the new situation: a slow page must not be tested in the old one
        world.v += 1; O.clear(); O.update(o, v=world.v); LOG.clear(); end = time.time() + 15
        while SEEN[0] != world.v and time.time() < end: time.sleep(0.05)
        if SEEN[0] != world.v: raise SystemExit("FAILED the test page does not respond")
        time.sleep(0.6)
    world.v = int(time.time())
    try:
        folder = tempfile.mkdtemp(); c = Clicker(folder, dict(wait_fill_seconds=4)); end = time.time() + 45
        O["pos"] = 0; time.sleep(4 if not b else 0); O.clear()      # a page left over from an earlier run may still show a position
        Y = None                                            # height of the browser's own banner, if any
        while True:
            g = c.grab(); Y = next((y for y in range(200) if g.getpixel((900, y)) == (27, 32, 40)), None)
            if Y is not None and max(hi - lo for lo, hi in g.crop((40, Y + 20, 160, Y + 40)).getextrema()) > 40: break
            if time.time() > end: raise SystemExit("the browser did not open")
            time.sleep(0.3)
        time.sleep(1.5); g = c.grab(); Y = next(y for y in range(200) if g.getpixel((900, y)) == (27, 32, 40)); learn = lambda k, p: c.learn(k, [(x, y + Y) for x, y in p], "MNQH2027" if k == "contract" else None)
        ok("refuses before calibration", c.send(msg())[0] == "rejected" and "calibrate" in c.check("Evaluation")[1])
        r = learn("account", [(430, 18), (520, 42)]); ok("calibration refuses a moving number", "keeps changing" in str(r) and "account" not in c.places, r)
        for k, p in dict(park=[(900, 600)], account=[(35, 16), (170, 44)], flat=[(136, 78), (180, 102)], contract=[(236, 78), (320, 102)], qty=[(180, 150)], stop=[(180, 190)], target=[(180, 230)], bracket_Evaluation=[(36, 178), (66, 244)],
                         buy=[(110, 318)], sell=[(290, 318)], exit=[(110, 378)]).items(): ok("calibrate " + k, learn(k, p) is None)
        c = Clicker(folder, dict(wait_fill_seconds=4))      # as after a restart
        world(); ok("screen check", c.check("Evaluation") == (True, "Tradovate is ready, no position"), c.check("Evaluation"))
        if os.environ["CLICK_TEST"] == "1":
            r = c.rehearse(msg()); ok("practice fills in but does not click", r[0] == "ok" and LOG == [] and c.rehearse({"action": "exit"})[0] == "ok" and LOG == [], r)
            m = msg(); m.pop("action"); world(); r = c.arm(m); ok("ticket filled in early", r[0] == "ok" and not LOG, r); t0 = time.time(); r = c.prepare(msg()); quick = time.time() - t0; ok(f"then ready to click in {quick:.1f} s", quick < 2.5)
            r = c.send(msg()); ok("long: right numbers, one click", r[0] == "ok" and LOG == [dict(k="buy", qty="2", stop="1600", target="1208")], r)
            ok("sees the position", c.check("Evaluation") == (True, "Tradovate shows a position")); r = c.send(msg()); ok("no second entry while in a trade", r[0] == "rejected" and len(LOG) == 1, r)
            LOG.clear(); r = c.close(); ok("exit, button changed colour", r[0] == "ok" and [x["k"] for x in LOG] == ["exit"], r)
            world(); r = c.send(msg("sell")); ok("short", r[0] == "ok" and LOG[0]["k"] == "sell"); os.remove(os.path.join(folder, "screen", "exit_open.png"))
            LOG.clear(); O["noexit"] = 1; time.sleep(.4); r = c.close(); ok("exit that does nothing is not called done", r[0] == "unknown" and len(LOG) == 1, r)
            LOG.clear(); O.clear(); O["pop"] = 1; time.sleep(.6); r = c.close(); ok("exit does not click a popup", r[0] == "rejected" and not LOG, r); O.clear(); time.sleep(.6); r = c.close(); ok("exit works once it is gone", r[0] == "ok", r)
            import datetime as dt, http.client, server
            world(); cfg = dict(max_contracts=2, max_stop_points=1200, hook_secret="s" * 24, panel_password="p" * 10, hook_port=0, panel_port=0, panel_host="127.0.0.1", notify_url="", traderspost_url="")
            bot, V, q = server.start(cfg, folder, c); clock = [dt.datetime(2026, 12, 22, 10, tzinfo=dt.timezone.utc)]; bot.now = lambda: clock[0]
            def alert(): h = http.client.HTTPConnection("127.0.0.1", V[0].server_port); h.request("POST", "/hook/" + "s" * 24, json.dumps(msg())); h.getresponse().read(); q.join()
            ok("whole chain: trading on", bot.command("mode", "LIVE") == "ok"); alert(); ok("whole chain: alert becomes one click", [x["k"] for x in LOG] == ["buy"] and bot.owes_exit(), bot.events(4))
            alert(); ok("whole chain: repeated alert ignored", len(LOG) == 1); clock[0] = dt.datetime(2026, 12, 22, 20, 56, 5, tzinfo=dt.timezone.utc); end = time.time() + 20
            while bot.owes_exit() and time.time() < end: time.sleep(.3)
            ok("whole chain: backup exit clicks Exit by itself", [x["k"] for x in LOG] == ["buy", "exit"] and not bot.owes_exit(), bot.events(4)); [x.shutdown() for x in V]
        else:
            for name, o in dict(popup=dict(pop=1), logged_out=dict(out=1), page_moved=dict(shift=30), page_moved_3px=dict(shift=3), wrong_contract=dict(con="MNQM7"), wrong_account=dict(acc="LFE-50K-00124"), stop_box_off=dict(nostop=1), field_locked=dict(ro=1)).items():
                world(**o); r = c.send(msg()); ok("no click: " + name, r[0] == "rejected" and not LOG and ("typed" in r[1]) == (name == "field_locked"), r)
                if name != "field_locked": ok("  and the check says so", not c.check("Evaluation")[0])
                else: world(); r = c.check("Evaluation"); ok("  and the page is not left highlighted", r[0], r)
            world(); r = c.send(msg(ticker="MNQM2027")); ok("no click: alert for another contract", r[0] == "rejected" and not LOG and "calibrated for" in r[1], r); O["nofill"] = 1; time.sleep(.4); r = c.send(msg()); ok("order without a fill: unknown, one click", r[0] == "unknown" and len(LOG) == 1, r)
            world(); stop = threading.Event()
            def shake():
                i = 0
                while not stop.is_set(): i += 1; c2.position = (600 + i % 50, 500); time.sleep(.005)
            from pynput.mouse import Controller; c2 = Controller(); t = threading.Thread(target=shake); t.start(); r = c.send(msg()); stop.set(); t.join(); ok("no click while someone moves the mouse", r[0] == "rejected" and not LOG, r)
            world(); m = msg(phase="Funded"); r = c.send(m); ok("funded needs its own calibration", r[0] == "rejected" and "bracket_Funded" in r[1], r)
            learn("bracket_Funded", [(36, 178), (66, 244)]); r = c.send(m); ok("funded: target left alone", r[0] == "ok" and LOG[0]["stop"] == "1600", r); ok("closed", c.close()[0] == "ok")
        c.cfg["bracket_unit"] = "dollars"; ok("units", c.amount(26600.0, 26200.0, 2) == "1600" and c.amount(26600.0, 26199.75, 1) == "800.50"); print("half", os.environ["CLICK_TEST"] + ":", n, "checks passed")
    finally:
        if b: b.kill()
        w.shutdown()


if __name__ == "__main__": main()
