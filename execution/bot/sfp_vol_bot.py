"""BTC 4h SFP + VOL on Phemex with maker-first entries (reference implementation).

Strategy rules: the LIVE TradingView rules, as rebuilt and matched trade by trade in
research_2026-12-09_gaps/sfp_vol_live.py (262 of 298 TradingView trades; FINDINGS_2026-12-09_gaps.md, section 1):
  trend: EMA50 > EMA200 and close > EMA200 for longs; EMA50 < EMA200 and close < EMA200 for shorts.
  SFP : 4h wick through the prior 20-bar low (high) that closes back inside, with the trend. Stop 2.0 x ATR14(4h).
  VOL : 4h volume > 2 x its prior 50-bar average, body > 0.8 x ATR14, bar in the trend direction. Stop 2.5 x ATR14.
  ATR : TradingView's ta.atr (Wilder average), not a simple average.
  Stop: entry -/+ k x ATR; at each 4h close it ratchets to close -/+ k x ATR of that bar, never backwards.
        It does NOT trail from the highest high every minute (that version made the SFP leg ~0R a trade).
  Both: risk 1% of equity per half, max 3x leverage, time exit after 60 bars (10 days).
Execution: entries through MakerEntry (post-only, market fallback after 60 s), 3 s after each 4h close;
stops are stop-market orders triggered on last price, placed from the real fill price and moved only at
4h closes (a move that fails is retried every minute); time exits are market orders. Your production bot may differ in details (e.g. "smaller in
volatile markets"): if so, keep your bot and only swap its entry call for MakerEntry.enter() (see README.md).

Safety (live mode): a trailed stop is placed before the old one is cancelled, so a failed request never
leaves the position without a stop; every minute the bot checks that each open position has a live stop
on Phemex and re-places it if not (or exits at market if price is already through it); a position is only
dropped from the bot's state once its exit order has gone through, and failed time exits are retried
every minute.

Modes:  --paper  (default) no keys, simulated fills on live public data, state in paper_state.json
        --live   real orders; needs PHEMEX_API_KEY / PHEMEX_API_SECRET; hedge mode on the account
        --testnet with --live, use Phemex testnet keys
Usage:  python sfp_vol_bot.py --paper --equity 10000
        python sfp_vol_bot.py --paper --once --force VOL:buy      (one cycle, forced signal, for a test)
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import time
from dataclasses import asdict, dataclass

import ccxt
import numpy as np
import pandas as pd

from maker_entry import DEAD, EntryUnsettled, MakerEntry, make_exchange

SYMBOL = "BTC/USDT:USDT"
HALVES = {"SFP": 2.0, "VOL": 2.5}          # ATR multiple of the stop (k)
RISK, LEV_CAP, TIME_BARS = 0.01, 3.0, 60
H4 = 4 * 3600_000                          # 4h in ms
BAR_DELAY_S = 3                            # act this many seconds after each 4h close
log = logging.getLogger("sfp_vol")


@dataclass
class Position:
    half: str
    side: str            # buy / sell
    qty: float
    entry: float
    dist: float          # stop distance in price (k x ATR at the signal)
    stop: float
    ext: float           # unused since the 9 Dec 2026 switch to the live ratchet; kept so old state files load
    opened: int          # ms timestamp of the signal bar close
    stop_id: str | None = None
    maker_share: float = 0.0
    entry_bp_vs_close: float = 0.0
    target: float | None = None   # where the stop should be after the last 4h ratchet (retried if a move failed)


def wilder_atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """TradingView ta.atr: true range smoothed with Wilder's average (RMA)."""
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def signals(df: pd.DataFrame) -> dict:
    """df: closed 4h bars (open high low close volume). Returns {half: (side, atr)} for the last bar."""
    c, o, h, l, v = df.close, df.open, df.high, df.low, df.volume
    atr = wilder_atr(df)
    e50, e200 = c.ewm(span=50, adjust=False).mean(), c.ewm(span=200, adjust=False).mean()
    up = (e50 > e200) & (c > e200)
    dn = (e50 < e200) & (c < e200)
    lo20, hi20 = l.rolling(20).min().shift(), h.rolling(20).max().shift()
    big = (v > 2 * v.rolling(50).mean().shift()) & ((c - o).abs() > 0.8 * atr)
    i = -1
    out = {}
    if l.iloc[i] < lo20.iloc[i] < c.iloc[i] and up.iloc[i]:
        out["SFP"] = ("buy", atr.iloc[i])
    elif h.iloc[i] > hi20.iloc[i] > c.iloc[i] and dn.iloc[i]:
        out["SFP"] = ("sell", atr.iloc[i])
    if big.iloc[i] and c.iloc[i] > o.iloc[i] and up.iloc[i]:
        out["VOL"] = ("buy", atr.iloc[i])
    elif big.iloc[i] and c.iloc[i] < o.iloc[i] and dn.iloc[i]:
        out["VOL"] = ("sell", atr.iloc[i])
    return out


class Bot:
    def __init__(self, args):
        self.a = args
        self.paper = not args.live
        key, sec = os.environ.get("PHEMEX_API_KEY"), os.environ.get("PHEMEX_API_SECRET")
        self.ex = make_exchange(key if args.live else None, sec if args.live else None, testnet=args.testnet)
        self.entry = MakerEntry(self.ex, SYMBOL, timeout=args.timeout, paper=self.paper)
        self.state_file = args.state or ("paper_state.json" if self.paper else "live_state.json")
        self.pos: dict[str, Position] = {}
        self.journal = args.journal
        if os.path.exists(self.state_file):
            self.pos = {k: Position(**v) for k, v in json.load(open(self.state_file)).items()}

    # ---------------------------------------------------------------- plumbing
    def save(self):
        json.dump({k: asdict(p) for k, p in self.pos.items()}, open(self.state_file, "w"), indent=1)

    def record(self, **row):
        row["t"] = pd.Timestamp.now("UTC").isoformat()
        with open(self.journal, "a") as f:
            f.write(json.dumps(row) + "\n")

    def equity(self) -> float:
        if self.paper:
            return self.a.equity
        bal = self.ex.fetch_balance({"type": "swap", "code": "USDT"})
        return float(bal["USDT"]["total"])

    def bars(self, tf: str, n: int) -> pd.DataFrame:
        raw = self.ex.fetch_ohlcv(SYMBOL, tf, limit=n)
        df = pd.DataFrame(raw, columns=["t", "open", "high", "low", "close", "volume"]).set_index("t")
        step = {"4h": H4, "1m": 60_000}[tf]
        return df[df.index + step <= self.ex.milliseconds()]           # closed bars only

    def last_price(self, fallback: float) -> float:
        if self.paper:
            return fallback
        return float(self.ex.fetch_ticker(SYMBOL)["last"])

    def pos_side(self, side):
        return "Long" if side == "buy" else "Short"

    # ---------------------------------------------------------------- stops
    def place_stop(self, p: Position, price: float | None = None):
        if self.paper:
            return None
        close_side = "sell" if p.side == "buy" else "buy"
        o = self.ex.create_order(SYMBOL, "market", close_side, p.qty, None, {
            "triggerPrice": self.ex.price_to_precision(SYMBOL, p.stop if price is None else price),
            "triggerDirection": "descending" if p.side == "buy" else "ascending",
            "triggerType": "ByLastPrice", "reduceOnly": True, "posSide": self.pos_side(p.side)})
        return o["id"]

    def cancel_order_id(self, oid: str | None):
        if self.paper or not oid:
            return
        try:
            self.ex.cancel_order(oid, SYMBOL)
        except Exception as e:                       # already triggered / gone
            log.warning("cancel stop %s: %s", oid, e)

    def stop_state(self, p: Position) -> tuple[str, dict | None]:
        """Live mode: 'triggered', 'ok', 'missing' (cancelled, rejected or never placed) or 'unknown'
        (the query failed: try again next minute)."""
        if not p.stop_id:
            return "missing", None
        try:
            o = self.ex.fetch_order(p.stop_id, SYMBOL)
        except Exception as e:
            log.warning("%s: could not check stop %s: %s", p.half, p.stop_id, e)
            return "unknown", None
        if o.get("status") == "closed":
            return "triggered", o
        if o.get("status") in DEAD:
            return "missing", o
        return "ok", o

    def protect(self, half: str, p: Position, level: float, px: float) -> bool:
        """Put a stop at `level` (live). If price `px` is already through it, exit at market instead, as
        the backtest would. Returns False if the position was closed."""
        d = 1 if p.side == "buy" else -1
        if d * (px - level) <= 0:
            log.warning("%s: price %.1f already through stop %.1f: exiting at market", half, px, level)
            self.close(half, "stop")
            return False
        p.stop_id, p.stop = self.place_stop(p, level), level
        self.save()
        return True

    def move_stop(self, half: str, p: Position, new: float, px: float):
        """Trail the stop to `new`. The new stop goes in before the old one is cancelled, so the position is
        never without a stop. If Phemex refuses the new order outright (InvalidOrder, e.g. it won't hold two
        reduce-only stops), swap them instead; on a network error keep the old stop and retry next minute."""
        if self.paper:
            p.stop = new
            return
        d = 1 if p.side == "buy" else -1
        if d * (px - new) <= 0:
            log.warning("%s: price %.1f already through trailed stop %.1f: exiting at market", half, px, new)
            self.close(half, "stop")
            return
        old_id, old_stop = p.stop_id, p.stop
        try:
            new_id = self.place_stop(p, new)
        except ccxt.InvalidOrder as e:
            log.warning("%s: Phemex refused a second stop (%s): cancelling the old one first", half, e)
            self.cancel_order_id(old_id)
            p.stop_id = None
            self.save()
            try:
                self.protect(half, p, new, px)
            except Exception:
                log.exception("%s: placing stop at %.1f failed: putting back %.1f", half, new, old_stop)
                self.protect(half, p, old_stop, px)   # if this raises too, the minute check retries
            return
        except Exception as e:
            log.warning("%s: could not place trailed stop at %.1f (%s): old stop at %.1f stays", half, new, e, old_stop)
            return
        p.stop, p.stop_id = new, new_id
        self.save()
        self.cancel_order_id(old_id)

    # ---------------------------------------------------------------- strategy
    def on_bar_close(self, force: str | None = None):
        expected = self.ex.milliseconds() // H4 * H4                  # the 4h close we are acting on
        for _ in range(5):                                             # wait for Phemex to publish that bar
            df = self.bars("4h", 500)
            if int(df.index[-1]) + H4 >= expected:
                break
            time.sleep(2)
        sig = signals(df)
        if force:
            half, side = force.split(":")
            sig[half] = (side, signals_atr(df))
        close, t_close = float(df.close.iloc[-1]), int(df.index[-1] + H4)
        late = (self.ex.milliseconds() - t_close) / 60_000
        if late > 10 and not force:
            log.warning("last 4h close was %.0f min ago: not acting on its signals (bot started late?)", late)
            sig = {}
        # time exits first; a failure keeps the position (and its stop) and is retried every minute
        for half, p in list(self.pos.items()):
            if (t_close - p.opened) / H4 >= TIME_BARS:
                try:
                    self.close(half, "time")
                except Exception:
                    log.exception("%s: time exit failed; position and stop kept, retrying every minute", half)
        self.ratchet(close, float(wilder_atr(df).iloc[-1]))         # before entries: new ones start at entry - k x ATR
        eq = self.equity()
        for half, (side, atr) in sig.items():
            if half in self.pos or not atr > 0:
                continue
            other = [p for p in self.pos.values() if p.side != side]
            if other:
                log.info("%s %s skipped: opposite position open (%s)", half, side, other[0].half)
                continue
            dist = HALVES[half] * atr
            qty = min(eq * RISK / dist, LEV_CAP * eq / close)
            qty = float(self.ex.amount_to_precision(SYMBOL, qty))
            if qty < self.entry.min_qty:
                log.info("%s %s: size %.4f below minimum", half, side, qty); continue
            self.entry.params = {"posSide": self.pos_side(side)} if not self.paper else {}
            try:
                r = self.entry.enter(side, qty, ref_price=close)
            except EntryUnsettled as e:
                r = e.result
                log.error("%s %s: %s. CHECK THE PHEMEX ACCOUNT BY HAND; tracking only the confirmed %.4f",
                          half, side, e, r.filled)
                self.record(event="entry_unsettled", half=half, side=side, qty=qty, confirmed=r.filled,
                            error=str(e), log=r.events)
            except Exception as e:
                log.exception("%s %s: entry failed. CHECK THE PHEMEX ACCOUNT BY HAND", half, side)
                self.record(event="entry_error", half=half, side=side, qty=qty, error=repr(e))
                continue
            if not r.filled > 0:
                log.error("%s %s: nothing filled", half, side)
                self.record(event="entry_failed", half=half, side=side, qty=qty, log=r.events)
                continue
            d = 1 if side == "buy" else -1
            p = Position(half, side, r.filled, r.avg_price, dist, r.avg_price - d * dist, r.avg_price,
                         t_close, maker_share=r.maker_share, entry_bp_vs_close=r.improvement_bp())
            self.pos[half] = p                     # track it before the stop, so a failure there isn't lost
            self.save()
            try:
                p.stop_id = self.place_stop(p)
            except Exception:
                log.exception("%s: initial stop failed; retrying every minute", half)
            self.save()
            self.record(event="entry", half=half, side=side, qty=r.filled, signal_close=close,
                        fill=r.avg_price, maker_qty=r.maker_qty, taker_qty=r.taker_qty,
                        bp_vs_close=round(r.improvement_bp(), 2), seconds=round(r.seconds, 1), log=r.events)
            log.info("%s %s %.4f @ %.1f (close %.1f, %+.1f bp, maker %.0f%%), stop %.1f",
                     half, side, r.filled, r.avg_price, close, r.improvement_bp(), 100 * r.maker_share, p.stop)

    def ratchet(self, close: float, atr: float):
        """At a 4h close: move each open stop to close -/+ k x ATR if that is tighter (never loosen it)."""
        if not atr > 0:
            return
        for half, p in list(self.pos.items()):
            d = 1 if p.side == "buy" else -1
            new = float(self.ex.price_to_precision(SYMBOL, close - d * HALVES[half] * atr))
            p.target = new if p.target is None else (max(p.target, new) if d > 0 else min(p.target, new))
            if d * (p.target - p.stop) >= self.entry.tick:
                self.move_stop(half, p, p.target, self.last_price(close))
                self.save()

    def trail(self):
        """Every minute: notice stop fills, re-place missing stops, retry failed time exits and retry a 4h
        ratchet whose stop move failed. The stop itself only moves at 4h closes (ratchet)."""
        if not self.pos:
            return
        m1 = self.bars("1m", 5)
        last = m1.iloc[-1]
        now = self.ex.milliseconds()
        for half, p in list(self.pos.items()):
            d = 1 if p.side == "buy" else -1
            if self.paper:
                if (last.low <= p.stop) if d > 0 else (last.high >= p.stop):
                    self.record(event="exit", half=half, kind="stop", px=p.stop, entry=p.entry, side=p.side, qty=p.qty)
                    log.info("%s stopped at ~%.1f", half, p.stop)
                    del self.pos[half]; self.save(); continue
            else:
                state, o = self.stop_state(p)
                if state == "triggered":
                    px = float(o.get("average") or p.stop)
                    self.record(event="exit", half=half, kind="stop", px=px, stop=p.stop, entry=p.entry,
                                side=p.side, qty=p.qty)
                    log.info("%s stopped at %.1f (stop %.1f)", half, px, p.stop)
                    del self.pos[half]; self.save(); continue
                if state == "missing":
                    log.error("%s: no live stop on Phemex (%s): placing it at %.1f", half,
                              o and o.get("status"), p.stop)
                    try:
                        if not self.protect(half, p, p.stop, self.last_price(float(last.close))):
                            continue
                    except Exception:
                        log.exception("%s: re-placing the stop failed; retrying next minute", half)
            if now - p.opened >= TIME_BARS * H4:                       # a time exit that failed earlier
                try:
                    self.close(half, "time")
                except Exception:
                    log.exception("%s: time exit failed again; retrying next minute", half)
                continue
            if p.target is not None and d * (p.target - p.stop) >= self.entry.tick:   # a failed ratchet
                self.move_stop(half, p, p.target, self.last_price(float(last.close)))
                self.save()

    def close(self, half: str, kind: str):
        """Exit at market. The position is dropped from the state (and its stop cancelled) only after the
        exit order has gone through; if sending it raises, nothing changes and the caller can retry."""
        p = self.pos[half]
        side = "sell" if p.side == "buy" else "buy"
        if self.paper:
            px = float(self.ex.fetch_ticker(SYMBOL)["last"])
        else:
            o = self.ex.create_order(SYMBOL, "market", side, p.qty, None,
                                     {"reduceOnly": True, "posSide": self.pos_side(p.side)})
            try:
                o = self.entry.wait_done(o["id"])
            except Exception as e:
                log.warning("%s: exit sent but its fill couldn't be read: %s", half, e)
            px = float(o.get("average") or self.ex.fetch_ticker(SYMBOL)["last"])
        del self.pos[half]
        self.save()
        self.cancel_order_id(p.stop_id)
        self.record(event="exit", half=half, kind=kind, px=px, entry=p.entry, side=p.side, qty=p.qty)

    def run(self):
        log.info("mode=%s state=%s open=%s", "paper" if self.paper else "LIVE", self.state_file, list(self.pos))
        if self.a.once:
            self.on_bar_close(self.a.force); self.trail(); return
        last_bar = None
        while True:
            now = self.ex.milliseconds()
            bar = now // H4
            # wakes BAR_DELAY_S after each minute; the 1 s margin stops clock jitter pushing it a minute late
            if bar != last_bar and now % H4 >= (BAR_DELAY_S - 1) * 1000:
                if last_bar is not None:
                    try:
                        self.on_bar_close()
                    except Exception:
                        log.exception("bar close")
                last_bar = bar
            try:
                self.trail()
            except Exception:
                log.exception("trail")
            time.sleep(60 - (time.time() % 60) + BAR_DELAY_S)          # once a minute, 3 s after the close


def signals_atr(df):
    return float(wilder_atr(df).iloc[-1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--paper", action="store_true", default=True)
    g.add_argument("--live", action="store_true")
    ap.add_argument("--testnet", action="store_true")
    ap.add_argument("--equity", type=float, default=10_000, help="paper equity (live reads the balance)")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--state")
    ap.add_argument("--journal", default="trades_journal.jsonl")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--force", help="HALF:side, e.g. VOL:buy (testing only)")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    Bot(ap.parse_args()).run()
