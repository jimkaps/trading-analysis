"""Unit tests for sfp_vol_bot's order handling against a fake Phemex (no network).
Run: python test_sfp_vol_bot.py   (or pytest)"""
import types

import ccxt
import pandas as pd

import maker_entry as me
import sfp_vol_bot as bot

H4 = bot.H4


class FakeEx:
    """Just enough of ccxt.phemex. Stop orders (market + triggerPrice) rest as 'open' until the test
    triggers them; plain market orders fill at `last`. `fail` maps a call name to exceptions to raise."""

    def __init__(self, last=100_000.0, now=10**13):
        self.orders, self.n, self.last, self.now, self.fail = {}, 0, last, now, {}

    def _maybe_fail(self, name):
        q = self.fail.get(name)
        if q:
            raise q.pop(0)

    def milliseconds(self):
        return self.now

    def price_to_precision(self, s, p):
        return f"{float(p):.1f}"

    def amount_to_precision(self, s, q):
        return f"{q:.3f}"

    def fetch_ticker(self, s):
        return {"last": self.last}

    def create_order(self, s, typ, side, qty, price, params):
        trig = params.get("triggerPrice")
        self._maybe_fail("stop" if trig else "market")
        self.n += 1
        oid = f"o{self.n}"
        if trig:
            self.orders[oid] = {"id": oid, "kind": "stop", "status": "open", "trigger": float(trig),
                                "side": side, "qty": qty, "filled": 0, "params": params}
        else:
            self.orders[oid] = {"id": oid, "kind": "market", "status": "closed", "side": side, "qty": qty,
                                "filled": qty, "average": self.last, "params": params}
        return {"id": oid}

    def cancel_order(self, oid, s):
        self._maybe_fail("cancel")
        if self.orders[oid]["status"] != "open":
            raise ccxt.OrderNotFound(oid)
        self.orders[oid]["status"] = "canceled"

    def fetch_order(self, oid, s):
        return dict(self.orders[oid])

    def live_stops(self):
        return [o for o in self.orders.values() if o["kind"] == "stop" and o["status"] == "open"]


class Entry:
    """Stand-in for MakerEntry: `result` (EntryResult) or `exc` decides what enter() does."""
    tick, min_qty, params = 0.1, 0.001, {}

    def __init__(self, ex):
        self.ex, self.result, self.exc, self.calls = ex, None, None, []

    def enter(self, side, qty, ref_price=None):
        self.calls.append((side, qty))
        if self.exc:
            raise self.exc
        return self.result

    def wait_done(self, oid, max_wait=10.0):
        return self.ex.fetch_order(oid, None)


def make_bot(paper=False, **ex_kw):
    b = bot.Bot.__new__(bot.Bot)
    b.a = types.SimpleNamespace(equity=10_000, once=False)
    b.paper, b.ex = paper, FakeEx(**ex_kw)
    b.entry = Entry(b.ex)
    b.state_file, b.pos, b.journal = "-", {}, "-"
    b.save = lambda: None
    b.rows = []
    b.record = lambda **r: b.rows.append(r)
    b.equity = lambda: 10_000.0
    return b


def long_pos(b, stop=98_000.0, opened=None):
    p = bot.Position("SFP", "buy", 0.05, 100_000.0, 2_000.0, stop, 100_000.0,
                     opened if opened is not None else b.ex.now - H4)
    p.stop_id = b.place_stop(p)
    b.pos["SFP"] = p
    return p


def bar(high, low, close=None):
    return pd.DataFrame({"high": [high], "low": [low], "close": [close if close is not None else (high + low) / 2]})


# ---- stop ratchet at 4h closes (live rule: close - k x ATR, never backwards) ------------------------
# long_pos: SFP (k = 2.0), stop 98,000. A close of 102,000 with ATR 1,500 gives 99,000.

def test_ratchet_places_new_stop_before_cancelling_old():
    b = make_bot()
    p = long_pos(b)
    old = p.stop_id
    b.ratchet(102_000.0, 1_500.0)
    assert p.stop == 99_000.0 and p.stop_id != old
    assert b.ex.orders[old]["status"] == "canceled"
    assert [o["trigger"] for o in b.ex.live_stops()] == [99_000.0]


def test_ratchet_never_loosens():
    b = make_bot()
    p = long_pos(b)
    b.ratchet(102_000.0, 1_500.0)
    b.ratchet(100_500.0, 1_500.0)                               # close - 2 ATR = 97,500: below the stop
    assert p.stop == 99_000.0 and [o["trigger"] for o in b.ex.live_stops()] == [99_000.0]


def test_ratchet_uses_k_of_each_half_and_short_side():
    b = make_bot()
    p = bot.Position("VOL", "sell", 0.05, 100_000.0, 2_500.0, 102_500.0, 100_000.0, b.ex.now - H4)
    p.stop_id = b.place_stop(p)
    b.pos["VOL"] = p
    b.ratchet(98_000.0, 1_000.0)                                # 98,000 + 2.5 x 1,000
    assert p.stop == 100_500.0


def test_stop_does_not_move_between_4h_closes():
    b = make_bot()
    p = long_pos(b)
    b.bars = lambda tf, n: bar(105_000, 104_000)                # a big rise inside the bar
    b.trail()
    assert p.stop == 98_000.0 and [o["trigger"] for o in b.ex.live_stops()] == [98_000.0]


def test_ratchet_network_error_keeps_old_stop_then_retries_next_minute():
    b = make_bot()
    p = long_pos(b)
    b.ex.fail["stop"] = [ccxt.NetworkError("timeout")]
    b.ratchet(102_000.0, 1_500.0)                               # placing the new stop fails once
    assert p.stop == 98_000.0 and [o["trigger"] for o in b.ex.live_stops()] == [98_000.0]
    b.bars = lambda tf, n: bar(100_400, 99_500)
    b.trail()                                                   # the minute check retries it
    assert p.stop == 99_000.0 and [o["trigger"] for o in b.ex.live_stops()] == [99_000.0]


def test_ratchet_swaps_if_phemex_refuses_two_stops():
    b = make_bot()
    p = long_pos(b)
    b.ex.fail["stop"] = [ccxt.InvalidOrder("reduce-only qty exceeds position")]
    b.ratchet(102_000.0, 1_500.0)
    assert p.stop == 99_000.0 and [o["trigger"] for o in b.ex.live_stops()] == [99_000.0]


def test_ratchet_exits_at_market_if_price_already_through_new_stop():
    b = make_bot(last=98_900.0)                                 # crashed in the seconds after the close
    long_pos(b)
    b.ratchet(102_000.0, 1_500.0)
    assert "SFP" not in b.pos and not b.ex.live_stops()
    assert b.rows[-1]["event"] == "exit" and b.rows[-1]["kind"] == "stop" and b.rows[-1]["px"] == 98_900.0


def test_bar_close_ratchets_open_position_but_not_the_new_entry():
    b = _entry_bot()
    p = long_pos(b)
    b.entry.result = me.EntryResult("buy", 0.2, filled=0.2, avg_price=100_000.0, maker_qty=0.2, ref_price=100_000.0)
    b.on_bar_close(force="VOL:buy")                             # flat bars: close 100,000, ATR 1,000
    assert p.stop == 98_000.0                                   # 100,000 - 2 x 1,000: not tighter, unchanged
    assert b.pos["VOL"].stop == 100_000.0 - 2.5 * 1_000.0      # the new entry starts at entry - k x ATR


# ---- signals: live rules ----------------------------------------------------------------------------

def test_atr_is_wilder_like_tradingview():
    df = pd.DataFrame({"high": [10.0, 12, 11, 15], "low": [9.0, 10, 9, 11], "close": [9.5, 11, 10, 14]})
    tr = [1.0, 2.5, 2.0, 5.0]
    a = tr[0]
    for x in tr[1:]:
        a += (x - a) / 14
    assert abs(bot.wilder_atr(df).iloc[-1] - a) < 1e-9


def test_no_long_when_close_below_ema200():
    c = [100.0 + i for i in range(300)] + [399.0 - 4 * (i + 1) for i in range(30)]   # long rise, sharp drop
    df = pd.DataFrame({"open": [x + 0.5 for x in c], "high": [x + 1 for x in c], "low": [x - 1 for x in c],
                       "close": c, "volume": 1.0})
    last = len(c) - 1
    df.loc[last, ["open", "close", "high", "low"]] = [c[-2], c[-2] + 2, c[-2] + 3, c[-2] - 80]   # SFP bar
    e50 = df.close.ewm(span=50, adjust=False).mean().iloc[-1]
    e200 = df.close.ewm(span=200, adjust=False).mean().iloc[-1]
    lo20 = df.low.rolling(20).min().shift().iloc[-1]
    assert df.low.iloc[-1] < lo20 < df.close.iloc[-1]                                  # a valid SFP wick
    assert e50 > e200 and df.close.iloc[-1] < e200                                      # old rule would go long
    assert "SFP" not in bot.signals(df)


# ---- stop watchdog ----------------------------------------------------------------------------------

def test_missing_stop_is_replaced():
    b = make_bot()
    p = long_pos(b)
    b.ex.orders[p.stop_id]["status"] = "canceled"              # e.g. cancelled by hand or by Phemex
    b.bars = lambda tf, n: bar(99_900, 99_800)                  # no new high, so no trailing either
    b.trail()
    assert [o["trigger"] for o in b.ex.live_stops()] == [98_000.0] and "SFP" in b.pos


def test_missing_stop_with_price_through_it_exits():
    b = make_bot(last=97_500.0)
    p = long_pos(b)
    b.ex.orders[p.stop_id]["status"] = "canceled"
    b.bars = lambda tf, n: bar(98_100, 97_400, 97_500)
    b.trail()
    assert "SFP" not in b.pos and b.rows[-1]["kind"] == "stop"


def test_triggered_stop_logs_actual_fill():
    b = make_bot()
    p = long_pos(b)
    b.ex.orders[p.stop_id].update(status="closed", filled=0.05, average=97_950.0)   # slipped 50
    b.bars = lambda tf, n: bar(98_100, 97_900)
    b.trail()
    assert "SFP" not in b.pos
    assert b.rows[-1]["px"] == 97_950.0 and b.rows[-1]["stop"] == 98_000.0


# ---- exits ------------------------------------------------------------------------------------------

def test_failed_time_exit_keeps_position_and_stop_then_retries():
    b = make_bot()
    p = long_pos(b, opened=b.ex.now - 61 * H4)
    b.ex.fail["market"] = [ccxt.ExchangeNotAvailable("502")]
    try:
        b.close("SFP", "time")
    except ccxt.ExchangeNotAvailable:
        pass
    assert "SFP" in b.pos and b.ex.orders[p.stop_id]["status"] == "open"
    b.bars = lambda tf, n: bar(100_200, 99_800)
    b.trail()                                                   # next minute: retried
    assert "SFP" not in b.pos and not b.ex.live_stops() and b.rows[-1]["kind"] == "time"


def test_failed_time_exit_does_not_block_new_entries():
    b = make_bot()
    long_pos(b, opened=b.ex.now // H4 * H4 - 60 * H4)
    b.ex.fail["market"] = [ccxt.ExchangeNotAvailable("502")]
    df = pd.DataFrame({"open": 100_000.0, "high": 100_500.0, "low": 99_500.0, "close": 100_000.0, "volume": 1.0},
                      index=[b.ex.now // H4 * H4 - (30 - i) * H4 for i in range(30)])
    b.bars = lambda tf, n: df
    b.entry.result = me.EntryResult("buy", 0.2, filled=0.2, avg_price=100_000.0, maker_qty=0.2, ref_price=100_000.0)
    b.on_bar_close(force="VOL:buy")
    assert "SFP" in b.pos and "VOL" in b.pos                    # SFP exit failed and is kept; VOL still entered
    assert len(b.ex.live_stops()) == 2


# ---- entries ----------------------------------------------------------------------------------------

def _entry_bot():
    b = make_bot()
    df = pd.DataFrame({"open": 100_000.0, "high": 100_500.0, "low": 99_500.0, "close": 100_000.0, "volume": 1.0},
                      index=[b.ex.now // H4 * H4 - (30 - i) * H4 for i in range(30)])
    b.bars = lambda tf, n: df
    return b


def test_zero_fill_creates_no_position():
    b = _entry_bot()
    b.entry.result = me.EntryResult("buy", 0.2, ref_price=100_000.0)
    b.on_bar_close(force="VOL:buy")
    assert not b.pos and not b.ex.live_stops() and b.rows[-1]["event"] == "entry_failed"


def test_unsettled_entry_tracks_confirmed_part_with_stop():
    b = _entry_bot()
    r = me.EntryResult("buy", 0.2, filled=0.08, avg_price=99_990.0, maker_qty=0.08, ref_price=100_000.0)
    b.entry.exc = me.EntryUnsettled("limit order not confirmed", r)
    b.on_bar_close(force="VOL:buy")
    assert b.pos["VOL"].qty == 0.08 and len(b.ex.live_stops()) == 1
    assert [x["event"] for x in b.rows] == ["entry_unsettled", "entry"]


def test_initial_stop_failure_keeps_position_and_watchdog_places_it():
    b = _entry_bot()
    b.entry.result = me.EntryResult("buy", 0.2, filled=0.2, avg_price=100_000.0, maker_qty=0.2, ref_price=100_000.0)
    b.ex.fail["stop"] = [ccxt.NetworkError("timeout")]
    b.on_bar_close(force="VOL:buy")
    assert "VOL" in b.pos and not b.ex.live_stops()
    b.bars = lambda tf, n: bar(100_100, 99_900)
    b.trail()
    assert len(b.ex.live_stops()) == 1


# ---- timing -----------------------------------------------------------------------------------------

def test_acts_3_seconds_after_the_4h_close():
    start = (1_700_000_000 // (H4 // 1000) + 1) * (H4 // 1000) - 300.5     # 5 min before a 4h close
    clock = {"t": float(start)}
    fired = []

    class Stop(Exception):
        pass

    b = make_bot(paper=True)
    b.ex.milliseconds = lambda: int(clock["t"] * 1000)
    b.trail = lambda: None

    def obc(force=None):
        fired.append(clock["t"] % (H4 / 1000))
        if len(fired) >= 2:
            raise Stop

    b.on_bar_close = obc
    real_time, real_sleep, real_exc = bot.time.time, bot.time.sleep, bot.log.exception
    bot.time.time = lambda: clock["t"]
    bot.time.sleep = lambda s: clock.__setitem__("t", clock["t"] + s + 0.05)   # 50 ms of work per loop
    bot.log.exception = lambda *a: (_ for _ in ()).throw(Stop())
    try:
        b.run()
    except Stop:
        pass
    finally:
        bot.time.time, bot.time.sleep, bot.log.exception = real_time, real_sleep, real_exc
    assert all(2 <= f <= 5 for f in fired), fired


if __name__ == "__main__":
    n = 0
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); n += 1; print("ok", name)
    print(f"{n} tests passed")
