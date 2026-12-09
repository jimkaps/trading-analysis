# Correction, 4 Dec 2026: do not drop the SFP leg on the strength of the rebuild

Applies to `HANDOFF_2026-12-04.md` and `FINDINGS_2026-12-04_bb4h.md` (and the bare-SFP remarks in
`FINDINGS_2026-12-03_liquidity_orderflow.md`). Added to this repository on 8 Dec 2026, summarising a TradingView
check and robustness tests of 4 Dec 2026 whose scripts and raw output are kept outside this repository.

**"The SFP leg averages ~0R and lost in 2024-26" came from the Python rebuild, not from the live rules.**
The rebuild uses a much tighter trailing stop (from the highest high, not close - 2 ATR ratcheted each 4h close)
and omits the `close > EMA200` trend condition.

| TradingView, 4h BTC perp | SFP trades | SFP average R |
|---|---|---|
| Live rules, Phemex, Dec 2022 - Dec 2026 | 161 | +0.254 (positive 2023, 2024, 2025, 2026) |
| Live rules, Binance, Sep 2019 - Dec 2026 | 289 | +0.245 (2022: -0.8R in total) |
| Rebuild rules, Phemex | 259 | -0.047 |

With the live rules, three legs side by side (BB-B + live SFP + live VOL, Sep 2020 - Oct 2026, $1,000, BB-B shorts
half) ended at $7,628 with worst drawdown 12.7%, against $5,634 and 12.5% for BB-B + VOL.

**The other side.** This is in-sample for the live rules, so it does not show that SFP works. On data no leg was
designed on, SFP was about zero (Bitstamp BTC 2014-17 +0.09R, ETH +0.00R) and BB-B + VOL beat all three legs.
On 2020-26 data SFP is the leg that diversifies (monthly correlation BB-B with VOL 0.82, with SFP 0.08).
The exact BB-B setting also failed the neighbourhood test: expect weaker results than the chosen cell shows.

**Update, 9 Dec 2026: now reproduced inside this repository** ([FINDINGS_2026-12-09_gaps.md](FINDINGS_2026-12-09_gaps.md),
`research_2026-12-09_gaps/sfp_vol_live.py`). The live rules matched 262 of the 298 TradingView trades and labelled
161 of them SFP (+$3,665, positive every year 2023–26). Live-rules SFP was +0.28R on Binance spot 2017–19 and
+0.30R on perp 2020–22, but random entries with the same trend filter and exits did about as well: SFP is a
trend-following leg, not a special trigger.

**What to do:** leave the live bot's SFP leg as it is. Any change to the combination should have its rules and pass
mark written down first, then be forward-tested.
