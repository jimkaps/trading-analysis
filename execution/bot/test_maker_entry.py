"""Unit tests for MakerEntry against a scripted fake exchange (no network). Run: python test_maker_entry.py"""
import ccxt

import maker_entry as me

me.time.sleep = lambda s: None                       # no real waiting


class Clock:
    t = 1_000.0


me.time.time = lambda: Clock.t


class FakeEx:
    """Order book 100.0 / 100.1, tick 0.1. `script` decides each limit order's fate per poll."""

    def __init__(self, script, reject_post=0, fetch_lag=0):
        self.script = list(script)      # per poll: filled qty so far (cumulative) for the resting order
        self.reject_post = reject_post  # how many post-only orders the exchange cancels as "would take"
        self.fetch_lag = fetch_lag      # how many fetch_order calls raise OrderNotFound first
        self.orders, self.calls, self.n = {}, [], 0

    def market(self, s):
        return {"precision": {"price": 0.1}, "limits": {"amount": {"min": 0.001}}}

    def price_to_precision(self, s, p):
        return f"{p:.1f}"

    def amount_to_precision(self, s, q):
        return f"{q:.3f}"

    def fetch_order_book(self, s, n):
        return {"bids": [[100.0, 1]], "asks": [[100.1, 1]]}

    def fetch_ticker(self, s):
        return {"last": 100.05}

    def create_order(self, s, typ, side, qty, price, params):
        self.n += 1
        oid = str(self.n)
        self.calls.append((typ, side, qty, price, params.get("timeInForce")))
        if typ == "market":
            self.orders[oid] = {"id": oid, "status": "closed", "filled": qty, "average": 100.1 if side == "buy" else 100.0}
        elif self.reject_post > 0:
            self.reject_post -= 1
            self.orders[oid] = {"id": oid, "status": "canceled", "filled": 0, "price": price}
        else:
            self.orders[oid] = {"id": oid, "status": "open", "filled": 0, "price": price, "amount": qty}
        return {"id": oid}

    def fetch_order(self, oid, s):
        if self.fetch_lag:
            self.fetch_lag -= 1
            raise ccxt.OrderNotFound("lag")
        o = self.orders[oid]
        if o["status"] == "open":
            Clock.t += 1
            if self.script:
                f = self.script.pop(0)
                o["filled"] = f
                if f >= o["amount"]:
                    o["status"] = "closed"
        o = dict(o)
        o["average"] = o.get("average") or o["price"]
        return o

    def cancel_order(self, oid, s):
        o = self.orders[oid]
        if o["status"] == "closed":
            raise ccxt.OrderNotFound("filled")
        o["status"] = "canceled"


def run(ex, side="buy", qty=1.0, ref=100.05, timeout=60):
    Clock.t = 1_000.0
    return me.MakerEntry(ex, "BTC/USDT:USDT", timeout=timeout).enter(side, qty, ref_price=ref)


def test_full_maker_fill():
    ex = FakeEx([0, 0, 1.0])
    r = run(ex)
    assert r.limit_price == 99.9, r.limit_price            # min(ref - tick, bid) = min(99.95, 100.0) -> 99.9 (rounded down)
    assert (r.maker_qty, r.taker_qty, r.filled) == (1.0, 0.0, 1.0)
    assert r.avg_price == 99.9 and ex.calls[0][4] == "PostOnly"
    assert not [c for c in ex.calls if c[0] == "market"]


def test_timeout_falls_back_to_market():
    ex = FakeEx([0] * 100)
    r = run(ex)
    assert r.maker_qty == 0 and r.taker_qty == 1.0 and r.avg_price == 100.1
    assert ex.calls[-1][0] == "market"


def test_partial_fill_then_market_for_rest():
    ex = FakeEx([0.4] * 100)
    r = run(ex)
    assert abs(r.maker_qty - 0.4) < 1e-9 and abs(r.taker_qty - 0.6) < 1e-9
    assert abs(r.avg_price - (0.4 * 99.9 + 0.6 * 100.1)) < 1e-9
    assert ex.calls[-1][2] == 0.6


def test_post_only_rejected_reprices_at_best_bid():
    ex = FakeEx([1.0], reject_post=1)
    r = run(ex)
    assert ex.calls[1][3] == 100.0                        # second attempt joins the best bid
    assert r.maker_qty == 1.0 and r.taker_qty == 0


def test_post_only_rejected_twice_goes_market():
    ex = FakeEx([], reject_post=2)
    r = run(ex)
    assert r.maker_qty == 0 and r.taker_qty == 1.0 and ex.calls[-1][0] == "market"


def test_sell_side_prices_above():
    ex = FakeEx([1.0])
    r = run(ex, side="sell", ref=100.05)
    assert r.limit_price == 100.2, r.limit_price          # max(ref + tick, ask) = 100.15 -> 100.2 (rounded up)


def test_fetch_lag_is_retried():
    ex = FakeEx([1.0], fetch_lag=3)
    r = run(ex)
    assert r.maker_qty == 1.0


def test_fill_during_cancel_not_doubled():
    class Race(FakeEx):
        def cancel_order(self, oid, s):              # fills completely just as we cancel
            self.orders[oid].update(status="closed", filled=1.0)
            raise ccxt.OrderNotFound("filled")
    ex = Race([0] * 100)
    r = run(ex)
    assert r.maker_qty == 1.0 and r.taker_qty == 0 and not [c for c in ex.calls if c[0] == "market"]


def test_stale_reference_ignored():
    ex = FakeEx([1.0])
    r = run(ex, ref=98.0)                                 # 2% below the book: stale
    assert r.limit_price == 100.0, r.limit_price          # joins the best bid instead


# ---- fixes of 1 Dec 2026 ----------------------------------------------------------------------------

def test_stale_read_after_cancel_does_not_double():
    class Lag(FakeEx):                               # fills in full as the cancel lands; the cancel returns OK,
        reads_after_cancel = None                    # and the next order query still shows the old state
        def cancel_order(self, oid, s):
            self.orders[oid].update(status="closed", filled=1.0)
            self.reads_after_cancel = 0
        def fetch_order(self, oid, s):
            if self.reads_after_cancel == 0:
                self.reads_after_cancel = 1
                o = self.orders[oid]
                return {"id": oid, "status": "open", "filled": 0, "price": o["price"], "average": o["price"]}
            return super().fetch_order(oid, s)
    ex = Lag([0] * 100)
    r = run(ex)
    assert r.maker_qty == 1.0 and r.taker_qty == 0 and r.filled == 1.0, r
    assert not [c for c in ex.calls if c[0] == "market"], "must not market-buy what already filled"


def test_market_fill_waited_for():
    class SlowMarket(FakeEx):                        # market order shows as unfilled on the first read
        def create_order(self, s, typ, side, qty, price, params):
            out = super().create_order(s, typ, side, qty, price, params)
            if typ == "market":
                self.orders[out["id"]].update(status="open", filled=0, price=None, amount=qty, slow=2)
            return out
        def fetch_order(self, oid, s):
            o = self.orders[oid]
            if o.get("slow"):
                o["slow"] -= 1
                Clock.t += 1
                if not o["slow"]:
                    o.update(status="closed", filled=o["amount"], average=100.1)
                return dict(o)
            return super().fetch_order(oid, s)
    ex = SlowMarket([0] * 100)
    r = run(ex)
    assert r.taker_qty == 1.0 and r.filled == 1.0 and r.avg_price == 100.1, r


def test_rejected_post_only_reprices_without_waiting():
    class Rej(FakeEx):
        def create_order(self, s, typ, side, qty, price, params):
            out = super().create_order(s, typ, side, qty, price, params)
            if typ == "limit" and len(self.calls) == 1:
                self.orders[out["id"]]["status"] = "rejected"
            return out
    ex = Rej([1.0])
    r = run(ex)
    assert ex.calls[1][3] == 100.0 and ex.calls[1][4] == "PostOnly"    # re-priced at the best bid
    assert r.maker_qty == 1.0 and r.taker_qty == 0
    assert r.seconds < 5, r.seconds                                    # no 60 s wait on a dead order


def test_cancel_network_error_is_retried():
    class Flaky(FakeEx):
        fails = 1
        def cancel_order(self, oid, s):
            if self.fails:
                self.fails -= 1
                raise ccxt.NetworkError("timeout")
            super().cancel_order(oid, s)
    ex = Flaky([0.4] * 100)
    r = run(ex)
    assert abs(r.maker_qty - 0.4) < 1e-9 and abs(r.taker_qty - 0.6) < 1e-9


def test_unconfirmed_cancel_raises_and_sends_no_market_order():
    class Stuck(FakeEx):                             # the cancel never takes effect
        def cancel_order(self, oid, s):
            pass
    ex = Stuck([0.3] * 1000)
    try:
        run(ex)
    except me.EntryUnsettled as e:
        assert abs(e.result.filled - 0.3) < 1e-9 and e.result.avg_price == 99.9
    else:
        raise AssertionError("expected EntryUnsettled")
    assert not [c for c in ex.calls if c[0] == "market"]


def test_unconfirmed_market_order_raises():
    class StuckMarket(FakeEx):
        def create_order(self, s, typ, side, qty, price, params):
            out = super().create_order(s, typ, side, qty, price, params)
            if typ == "market":
                self.orders[out["id"]].update(status="open", filled=0, price=None, amount=qty)
            return out
    ex = StuckMarket([0] * 1000)
    try:
        run(ex)
    except me.EntryUnsettled as e:
        assert e.result.filled == 0
    else:
        raise AssertionError("expected EntryUnsettled")


if __name__ == "__main__":
    n = 0
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); n += 1; print("ok", name)
    print(f"{n} tests passed")
