"""Maker-first entry for Phemex perpetuals (ccxt): post-only limit, market fallback after a timeout.

This is the execution rule tested in FINDINGS_2026-11-30_execution.md ("maker through, 0bp, 60s, chase"):
  1. At the signal, post a post-only limit 1 tick better than the reference price (the signal bar's close
     or the last trade), never crossing the book: buy at min(ref - tick, best bid), sell at
     max(ref + tick, best ask).
  2. If Phemex rejects it as post-only-would-take (price moved), re-price once at the current best
     bid/ask; if that is rejected too, go to step 4.
  3. Wait up to `timeout` seconds (default 60) for a fill. No re-quoting: chasing the price with limits
     is what the backtest showed to lose.
  4. Cancel whatever is left and send a market order for the remainder. A trade is never skipped.

Returns an EntryResult with the average fill price (use it to place the stop), the quantity filled as
maker / taker, and a log of what happened, so you can check maker savings live.

Paper mode (`paper=True`) needs no API keys: it reads Phemex's public order book and trades and fills
the limit only once a trade prints 1 tick through it (same rule as the backtest).

Usage inside an existing bot (replaces the market entry):

    from maker_entry import MakerEntry, make_exchange
    ex = make_exchange(api_key, secret)                       # or your existing ccxt.phemex instance
    entry = MakerEntry(ex, "BTC/USDT:USDT", timeout=60)
    res = entry.enter("buy", qty=0.05, ref_price=signal_close)
    place_stop(res.avg_price - stop_distance, res.filled)       # stop from the real fill, not the signal
"""
from __future__ import annotations

import logging
import math
import os
import time
from dataclasses import dataclass, field

import ccxt

log = logging.getLogger("maker_entry")


def make_exchange(api_key: str | None = None, secret: str | None = None, testnet: bool = False) -> ccxt.phemex:
    ex = ccxt.phemex({"apiKey": api_key, "secret": secret, "enableRateLimit": True})
    if testnet:
        ex.set_sandbox_mode(True)
    ca = os.environ.get("MAKER_ENTRY_CA_BUNDLE")      # only for networks with a TLS-inspecting proxy
    if ca:
        ex.session.trust_env = True
        ex.verify = ca
    ex.load_markets()
    return ex


@dataclass
class EntryResult:
    side: str
    requested: float
    filled: float = 0.0
    avg_price: float = float("nan")
    maker_qty: float = 0.0
    taker_qty: float = 0.0
    ref_price: float = float("nan")
    limit_price: float = float("nan")
    seconds: float = 0.0
    events: list = field(default_factory=list)

    @property
    def maker_share(self) -> float:
        return self.maker_qty / self.filled if self.filled else 0.0

    def improvement_bp(self) -> float:
        """Fill vs reference price, in basis points, positive = better than the reference."""
        d = 1 if self.side == "buy" else -1
        return d * (self.ref_price / self.avg_price - 1) * 1e4


class MakerEntry:
    def __init__(self, exchange, symbol: str, timeout: float = 60.0, poll: float = 1.0,
                 paper: bool = False, params: dict | None = None, max_ref_dev_bp: float = 30.0):
        self.ex = exchange
        self.symbol = symbol
        self.timeout = timeout
        self.poll = poll
        self.paper = paper
        self.params = params or {}          # e.g. {"posSide": "Long"} in hedge mode
        self.max_ref_dev_bp = max_ref_dev_bp  # stale reference guard (bot restarted late, fast market)
        m = exchange.market(symbol)
        self.tick = float(m["precision"]["price"])
        self.min_qty = float(m["limits"]["amount"]["min"] or 0.0)

    # ---------------------------------------------------------------- helpers
    def _round_price(self, p: float, side: str) -> float:
        # round away from the market so a post-only order never crosses by rounding
        n = p / self.tick
        n = math.floor(n + 1e-9) if side == "buy" else math.ceil(n - 1e-9)
        return float(self.ex.price_to_precision(self.symbol, n * self.tick))

    def _passive_price(self, side: str, ref: float | None) -> float:
        """1 tick better than ref but never through the book; ref=None -> join the best bid/ask.
        A ref more than max_ref_dev_bp from the mid is stale and is ignored (join the book instead)."""
        ob = self.ex.fetch_order_book(self.symbol, 5)
        bid, ask = ob["bids"][0][0], ob["asks"][0][0]
        mid = (bid + ask) / 2
        if ref is not None and abs(ref / mid - 1) * 1e4 > self.max_ref_dev_bp:
            log.warning("reference %.1f is %.0f bp from mid %.1f: ignoring it", ref, (ref / mid - 1) * 1e4, mid)
            ref = None
        if side == "buy":
            p = bid if ref is None else min(ref - self.tick, bid)
        else:
            p = ask if ref is None else max(ref + self.tick, ask)
        return self._round_price(p, side)

    def _fetch(self, oid: str, tries: int = 8) -> dict:
        """fetch_order with retries: Phemex's order-query endpoint can lag a fresh order by ~1 s."""
        for k in range(tries):
            try:
                return self.ex.fetch_order(oid, self.symbol)
            except (ccxt.OrderNotFound, ccxt.NetworkError):
                if k == tries - 1:
                    raise
                time.sleep(0.5 * (k + 1))

    def _post(self, side: str, qty: float, price: float) -> dict:
        params = {**self.params, "timeInForce": "PostOnly"}
        return self.ex.create_order(self.symbol, "limit", side, qty, price, params)

    @staticmethod
    def _filled(o: dict) -> tuple[float, float]:
        f = float(o.get("filled") or 0.0)
        px = float(o.get("average") or o.get("price") or float("nan")) if f else float("nan")
        return f, px

    # ---------------------------------------------------------------- live
    def enter(self, side: str, qty: float, ref_price: float | None = None) -> EntryResult:
        if self.paper:
            return self._enter_paper(side, qty, ref_price)
        t0 = time.time()
        ref = ref_price or float(self.ex.fetch_ticker(self.symbol)["last"])
        res = EntryResult(side, qty, ref_price=ref)
        order = None
        for attempt in range(2):
            price = self._passive_price(side, ref if attempt == 0 else None)
            res.limit_price = price
            try:
                order = self._post(side, qty, price)
            except ccxt.InvalidOrder as e:            # e.g. post-only would take, rejected up front
                res.events.append(f"post-only rejected at {price}: {e}")
                order = None
                continue
            order = self._fetch(order["id"])
            if order["status"] == "canceled" and not float(order.get("filled") or 0):
                res.events.append(f"post-only cancelled by exchange at {price} (would take)")
                order = None
                continue
            res.events.append(f"resting {side} {qty} @ {price}")
            break

        maker_px = float("nan")
        if order is not None:
            while time.time() - t0 < self.timeout and order["status"] not in ("closed", "canceled"):
                time.sleep(self.poll)
                order = self._fetch(order["id"])
            if order["status"] != "closed":
                try:
                    self.ex.cancel_order(order["id"], self.symbol)
                except ccxt.OrderNotFound:
                    pass                               # filled while cancelling
                order = self._fetch(order["id"])
            res.maker_qty, maker_px = self._filled(order)
            res.events.append(f"maker filled {res.maker_qty} @ {maker_px}")

        remaining = float(self.ex.amount_to_precision(self.symbol, qty - res.maker_qty)) if qty - res.maker_qty > 0 else 0.0
        taker_px = float("nan")
        if remaining >= max(self.min_qty, 1e-12):
            mo = self.ex.create_order(self.symbol, "market", side, remaining, None, dict(self.params))
            mo = self._fetch(mo["id"])
            res.taker_qty, taker_px = self._filled(mo)
            res.events.append(f"market fallback {res.taker_qty} @ {taker_px}")
        res.filled = res.maker_qty + res.taker_qty
        if res.filled:
            parts = [(q, p) for q, p in ((res.maker_qty, maker_px), (res.taker_qty, taker_px)) if q]
            res.avg_price = sum(q * p for q, p in parts) / res.filled
        res.seconds = time.time() - t0
        log.info("entry %s %s: %s", side, qty, "; ".join(res.events))
        return res

    # ---------------------------------------------------------------- paper
    def _enter_paper(self, side: str, qty: float, ref_price: float | None) -> EntryResult:
        """Simulated on live public data: fill only once a trade prints 1 tick through the limit."""
        t0 = time.time()
        ref = ref_price or float(self.ex.fetch_ticker(self.symbol)["last"])
        res = EntryResult(side, qty, ref_price=ref)
        price = self._passive_price(side, ref)
        res.limit_price = price
        res.events.append(f"[paper] resting {side} {qty} @ {price}")
        since = int(t0 * 1000)
        while time.time() - t0 < self.timeout:
            time.sleep(self.poll)
            trades = self.ex.fetch_trades(self.symbol, since=since)
            hit = [t for t in trades if (t["price"] <= price - self.tick if side == "buy" else t["price"] >= price + self.tick)]
            if hit:
                res.maker_qty, res.avg_price = qty, price
                res.events.append(f"[paper] maker fill @ {price} after {time.time() - t0:.0f}s")
                break
        if not res.maker_qty:
            ob = self.ex.fetch_order_book(self.symbol, 5)
            res.taker_qty = qty
            res.avg_price = ob["asks"][0][0] if side == "buy" else ob["bids"][0][0]
            res.events.append(f"[paper] market fallback @ {res.avg_price}")
        res.filled = qty
        res.seconds = time.time() - t0
        log.info("entry %s %s: %s", side, qty, "; ".join(res.events))
        return res
