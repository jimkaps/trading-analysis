"""BTC 4h SFP + VOL on Phemex with maker-first entries (reference implementation).

Strategy rules as written in STRATEGIES.md (strategy 3), rebuilt in execution/strategies.py:
  SFP : 4h wick through the prior 20-bar low (high) that closes back inside, with the EMA50/EMA200 trend.
        Chandelier stop 2.0 x ATR14(4h).
  VOL : 4h volume > 2 x its prior 50-bar average, body > 0.8 x ATR14, bar in the trend direction.
        Chandelier stop 2.5 x ATR14(4h).
  Both: risk 1% of equity per half, max 3x leverage, time exit after 60 bars (10 days).
Execution: entries through MakerEntry (post-only, market fallback after 60 s); stops are stop-market
orders triggered on last price, placed from the real fill price and trailed every minute; time exits are
market orders. Your production bot may differ in details (e.g. "smaller in volatile markets"): if so,
keep your bot and only swap its entry call for MakerEntry.enter() (see README.md).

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

import numpy as np
import pandas as pd

from maker_entry import MakerEntry, make_exchange

SYMBOL = "BTC/USDT:USDT"
HALVES = {"SFP": 2.0, "VOL": 2.5}          # ATR multiple of the chandelier stop
RISK, LEV_CAP, TIME_BARS = 0.01, 3.0, 60
log = logging.getLogger("sfp_vol")


@dataclass
class Position:
    half: str
    side: str            # buy / sell
    qty: float
    entry: float
    dist: float          # stop distance in price (k x ATR at the signal)
    stop: float
    ext: float           # best price since entry (for the chandelier)
    opened: int          # ms timestamp of the signal bar close
    stop_id: str | None = None
    maker_share: float = 0.0
    entry_bp_vs_close: float = 0.0


def signals(df: pd.DataFrame) -> dict:
    """df: closed 4h bars (open high low close volume). Returns {half: (side, atr)} for the last bar."""
    c, o, h, l, v = df.close, df.open, df.high, df.low, df.volume
    pc = c.shift()
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    up = c.ewm(span=50, adjust=False).mean() > c.ewm(span=200, adjust=False).mean()
    lo20, hi20 = l.rolling(20).min().shift(), h.rolling(20).max().shift()
    big = (v > 2 * v.rolling(50).mean().shift()) & ((c - o).abs() > 0.8 * atr)
    i = -1
    out = {}
    if l.iloc[i] < lo20.iloc[i] < c.iloc[i] and up.iloc[i]:
        out["SFP"] = ("buy", atr.iloc[i])
    elif h.iloc[i] > hi20.iloc[i] > c.iloc[i] and not up.iloc[i]:
        out["SFP"] = ("sell", atr.iloc[i])
    if big.iloc[i] and c.iloc[i] > o.iloc[i] and up.iloc[i]:
        out["VOL"] = ("buy", atr.iloc[i])
    elif big.iloc[i] and c.iloc[i] < o.iloc[i] and not up.iloc[i]:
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
        step = {"4h": 4 * 3600_000, "1m": 60_000}[tf]
        return df[df.index + step <= self.ex.milliseconds()]           # closed bars only

    def pos_side(self, side):
        return "Long" if side == "buy" else "Short"

    def place_stop(self, p: Position):
        if self.paper:
            return None
        close_side = "sell" if p.side == "buy" else "buy"
        o = self.ex.create_order(SYMBOL, "market", close_side, p.qty, None, {
            "triggerPrice": self.ex.price_to_precision(SYMBOL, p.stop),
            "triggerDirection": "descending" if p.side == "buy" else "ascending",
            "triggerType": "ByLastPrice", "reduceOnly": True, "posSide": self.pos_side(p.side)})
        return o["id"]

    def cancel_stop(self, p: Position):
        if self.paper or not p.stop_id:
            return
        try:
            self.ex.cancel_order(p.stop_id, SYMBOL)
        except Exception as e:                       # already triggered / gone
            log.warning("cancel stop %s: %s", p.stop_id, e)

    def stop_triggered(self, p: Position, last_bar) -> bool:
        if self.paper:
            return (last_bar.low <= p.stop) if p.side == "buy" else (last_bar.high >= p.stop)
        try:
            o = self.ex.fetch_order(p.stop_id, SYMBOL)
            return o["status"] == "closed"
        except Exception:
            return False

    # ---------------------------------------------------------------- strategy
    def on_bar_close(self, force: str | None = None):
        df = self.bars("4h", 500)
        sig = signals(df)
        if force:
            half, side = force.split(":")
            sig[half] = (side, signals_atr(df))
        close, t_close = float(df.close.iloc[-1]), int(df.index[-1] + 4 * 3600_000)
        late = (self.ex.milliseconds() - t_close) / 60_000
        if late > 10 and not force:
            log.warning("last 4h close was %.0f min ago: not acting on its signals (bot started late?)", late)
            sig = {}
        # time exits first
        for half, p in list(self.pos.items()):
            if (t_close - p.opened) / (4 * 3600_000) >= TIME_BARS:
                self.close(half, "time")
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
            r = self.entry.enter(side, qty, ref_price=close)
            d = 1 if side == "buy" else -1
            p = Position(half, side, r.filled, r.avg_price, dist, r.avg_price - d * dist, r.avg_price,
                         t_close, maker_share=r.maker_share, entry_bp_vs_close=r.improvement_bp())
            p.stop_id = self.place_stop(p)
            self.pos[half] = p
            self.save()
            self.record(event="entry", half=half, side=side, qty=r.filled, signal_close=close,
                        fill=r.avg_price, maker_qty=r.maker_qty, taker_qty=r.taker_qty,
                        bp_vs_close=round(r.improvement_bp(), 2), seconds=round(r.seconds, 1), log=r.events)
            log.info("%s %s %.4f @ %.1f (close %.1f, %+.1f bp, maker %.0f%%), stop %.1f",
                     half, side, r.filled, r.avg_price, close, r.improvement_bp(), 100 * r.maker_share, p.stop)

    def trail(self):
        if not self.pos:
            return
        m1 = self.bars("1m", 5)
        last = m1.iloc[-1]
        for half, p in list(self.pos.items()):
            if self.stop_triggered(p, last):
                self.record(event="exit", half=half, kind="stop", px=p.stop, entry=p.entry, side=p.side, qty=p.qty)
                log.info("%s stopped at ~%.1f", half, p.stop)
                del self.pos[half]; self.save(); continue
            d = 1 if p.side == "buy" else -1
            p.ext = max(p.ext, last.high) if d > 0 else min(p.ext, last.low)
            new = p.ext - d * p.dist
            if d * (new - p.stop) >= self.entry.tick:
                self.cancel_stop(p)
                p.stop = float(self.ex.price_to_precision(SYMBOL, new))
                p.stop_id = self.place_stop(p)
                self.save()

    def close(self, half: str, kind: str):
        p = self.pos.pop(half)
        self.cancel_stop(p)
        side = "sell" if p.side == "buy" else "buy"
        if self.paper:
            px = float(self.ex.fetch_ticker(SYMBOL)["last"])
        else:
            o = self.ex.create_order(SYMBOL, "market", side, p.qty, None,
                                     {"reduceOnly": True, "posSide": self.pos_side(p.side)})
            px = float(o.get("average") or self.ex.fetch_ticker(SYMBOL)["last"])
        self.record(event="exit", half=half, kind=kind, px=px, entry=p.entry, side=p.side, qty=p.qty)
        self.save()

    def run(self):
        log.info("mode=%s state=%s open=%s", "paper" if self.paper else "LIVE", self.state_file, list(self.pos))
        if self.a.once:
            self.on_bar_close(self.a.force); self.trail(); return
        last_bar = None
        while True:
            now = self.ex.milliseconds()
            bar = now // (4 * 3600_000)
            if bar != last_bar and now % (4 * 3600_000) >= 3000:       # 3 s after each 4h close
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
            time.sleep(60 - (time.time() % 60) + 1)                     # once a minute, after the close


def signals_atr(df):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return float(tr.rolling(14).mean().iloc[-1])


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
