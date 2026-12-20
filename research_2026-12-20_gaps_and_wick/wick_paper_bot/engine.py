"""Wick catcher mix, trade by trade. Pure logic: no network, no files, no orders.

Two rules, one position per coin each:
- original (ETH, SOL; PAPER_TEST_WICK_CATCHER.md): buy limit 2% below the previous minute's last price; sell at market when
  60 traded minutes have passed after the fill minute. No limit on open trades.
- deep (16 other coins; PAPER_TEST_WICK_DEEP.md): buy limit 4% below; from the next minute a sell at that previous price; else
  sell at market when 120 traded minutes have passed. At most CAP deep trades open.
Closer to real life than the 1-minute backtest: a moved or cancelled order takes LAT seconds to take effect, so in a crash more
than CAP deep trades can fill."""
THROUGH, MAX_GAP_MIN, CAP, SIZE, LAT = 1e-4, 11, 2, 1000.0, 1.0
ORIGINAL = dict(rule='original', drop=0.02, hold=60, bounce=False)
DEEP = dict(rule='deep', drop=0.04, hold=120, bounce=True)
FEE_MAKER, FEE_TAKER = 1.0, 6.0                            # bp


class Engine:
    def __init__(self, coins, log=lambda *a: None, rules=None):
        self.coins, self.log = list(coins), log
        self.rules = rules or {c: DEEP for c in coins}
        self.s = {c: dict(m=None, last=None, ts=0.0, ref=None, old=None, block=-1) for c in coins}
        self.pos, self.trades, self.full_since, self.block = {}, [], None, -1

    def reset_feed(self, c):
        """After a gap: no orders until a full new minute has started. Open positions stay."""
        self.s[c].update(m=None, last=None, ref=None, old=None)

    def _roll(self, c, m):
        s = self.s[c]
        if s['m'] == m:
            return
        if s['m'] is not None:
            # the order of the minute before stays live for the first LAT seconds
            s['old'] = s['ref'] if m == s['m'] + 1 else s['last']
            s['ref'] = s['last'] if m - s['m'] <= MAX_GAP_MIN else None
        s['m'] = m
        p = self.pos.get(c)
        if p and m > p['min']:
            if p['n'] >= p['hold']:
                p['exiting'] = True
            else:
                p['n'] += 1
                p['n_min'] = m

    def on_trade(self, c, ts, px, qty, entries=True):
        s = self.s[c]
        if ts < s['ts']:
            return
        m = int(ts // 60)
        self._roll(c, m)
        p = self.pos.get(c)
        if p:
            p['low'], p['last'] = min(p['low'], px), px
            if ts - p['ts'] < 60 and px < p['lim']:
                p['below_usdt'] += px * qty
            if p['bounce'] and not p['exiting'] and m > p['min'] and px >= p['ref'] * (1 + THROUGH):
                self.close(c, ts, p['ref'], 'bounce')
        elif entries:
            first = ts < m * 60 + LAT
            ref, k = (s['old'], m - 1) if first else (s['ref'], m)
            r = self.rules[c]
            deep = r['rule'] == 'deep'
            live = not deep or self.full_since is None or ts < self.full_since + LAT
            if ref and live and k > max(s['block'], self.block if deep else -1) and px <= ref * (1 - r['drop']) * (1 - THROUGH):
                lim = ref * (1 - r['drop'])
                self.pos[c] = dict(ts=ts, min=m, ref=ref, lim=lim, low=px, last=px, n=0, n_min=m, exiting=False, below_usdt=px * qty, gap=False,
                                   rule=r['rule'], hold=r['hold'], bounce=r['bounce'])
                self.log('FILL', c, ts, f'{r["rule"]}: bought at {lim:.8g}, price before the drop {ref:.8g}; {len(self.pos)} open')
                if deep and self.n_deep() >= CAP and self.full_since is None:
                    self.full_since = ts
        s['last'], s['ts'] = px, ts

    def due(self, now):
        """Coins whose 120th traded minute is over and that must now be sold at market."""
        for p in self.pos.values():
            if p['n'] >= p['hold'] and now >= (p['n_min'] + 1) * 60:
                p['exiting'] = True
        return [c for c, p in self.pos.items() if p['exiting']]

    def close(self, c, ts, px, why):
        p = self.pos.pop(c)
        net = (px / p['lim'] - 1) * 1e4 - FEE_MAKER - (FEE_MAKER if why == 'bounce' else FEE_TAKER)
        m = p['n_min'] if why == 'time' else int(ts // 60)   # a time exit sells at the close of the last held minute
        self.s[c]['block'] = m
        if self.full_since is not None and self.n_deep() < CAP:
            self.full_since, self.block = None, m          # the other coins' orders return from the next minute
        t = dict(rule=p['rule'], coin=c, fill_ts=p['ts'], exit_ts=ts, ref=p['ref'], limit=p['lim'], exit=px, reason=why, net_bp=net, usd=net / 1e4 * SIZE,
                 worst_open_pct=(p['low'] / p['lim'] - 1) * 100, usdt_below_60s=p['below_usdt'], after_gap=p['gap'])
        self.trades.append(t)
        self.log('SELL', c, ts, f'{why} at {px:.8g}: {net / 100:+.2f}% (${t["usd"]:+.2f})')
        return t

    def catch_up(self, c, bars):
        """1-minute bars (ts, o, h, l, c, v) for minutes missed while offline: exits of an open position only."""
        for ts, _, h, l, cl, v in bars:
            p, m = self.pos.get(c), int(ts // 60)
            if not p:
                return
            if v <= 0 or m < p['n_min'] or m <= p['min']:
                continue
            if m > p['n_min']:                             # the minute of the break itself was already counted
                p['n'], p['n_min'] = p['n'] + 1, m
            p['gap'] = True
            p['low'], p['last'] = min(p['low'], l), cl
            if p['bounce'] and h >= p['ref'] * (1 + THROUGH):
                self.close(c, ts + 59, p['ref'], 'bounce')
            elif p['n'] >= p['hold']:
                self.close(c, ts + 59, cl, 'time')

    def n_deep(self):
        return sum(p['rule'] == 'deep' for p in self.pos.values())

    def open_usd(self):
        return sum((p['last'] / p['lim'] - 1) * SIZE for p in self.pos.values())

    def realised(self):
        return sum(t['usd'] for t in self.trades)

    def state(self):
        return dict(pos=self.pos, full_since=self.full_since, block=self.block, blocks={c: s['block'] for c, s in self.s.items()})

    def restore(self, d, trades):
        self.pos, self.full_since, self.block, self.trades = d['pos'], d['full_since'], d['block'], trades
        for c, b in d['blocks'].items():
            if c in self.s:
                self.s[c]['block'] = b
