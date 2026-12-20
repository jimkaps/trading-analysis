# Recent-regime deep search: results (2026-12-09)

Rules: `PREREG.md` (written before any result; SHA-256 of the original text in `PREREG_sha256.txt`; data-access
amendments listed at its end). Code in `code/`, raw outputs in `out/` (`res_*.csv` = every pick with by-year
figures, `picks_*.json` = chosen variants, `summary.txt` = pooled tests, Holm, variant counts). Nothing was traded,
bought or signed up for. The Pi was not touched.

**Main scheme (S19):** parameters chosen by plateau score (median t of a cell and its numeric neighbours) on
2019-2022, tested once on 2023 to the end of the data. **Family-wide pick** = one rule for all markets of a family
(primary). **R19** = yearly re-selection inside 2019+; **R12** = yearly re-selection on an expanding window from 2012/13.
Net figures are bp of notional per trade after baseline cost (futures 2 ticks + $1.24 per micro; perps 12 bp round
trip; wick 7 bp); "2x" doubles the cost. Random control = same side and holding time at random times (same time of
day for intraday rules), 1,000 draws; p = share of draws at least as good.

**Locked window:** NQ, FX and metals were used only to **2024-03-31**, so their test window is 2023-01 to 2024-03
(15 months, low power). `code/locked_check.py` holds the frozen picks and a fixed gate and is **NOT RUN**; it refuses
to start without `--user-approved`.

## Verdicts

| Candidate | Market | Family pick (2019-22) | Design 2019-22 | **Test 2023+** (1x / 2x cost) | Random p | R19 | R12 (2019+ part) | Verdict |
|---|---|---|---|---|---|---|---|---|
| **Wick catcher** | SOL | buy 2% below prev 1m close, exit 60 min | +74 bp, t 2.5 | **+80 / +73 bp, t 3.85**, 41 fills/yr | 0.000 | +31 bp, t 3.0 | +81, t 3.6 | **WORKS NOW** (Holm 0.003) |
| | ETH | same | +121, t 4.0 | **+68 / +61, t 3.0**, 26/yr | 0.000 | +24, t 2.3 | +64, t 2.6 | **WORKS NOW** (Holm 0.06) |
| | BTC | same | +37, t 1.3 | +69 / +62, t 1.8, 8/yr (3-4/yr in 2025-26) | 0.000 | -0.4 | +65, t 1.5 | Promising, but too rare now |
| **BB breakout crypto** | 10 coins | 4h, BB(40, 2.0), stop 2.5 ATR trailed to mid band, EMA200 filter | +253 bp pooled, t 3.4 | **+84 / +72 bp pooled, monthly t 1.99 (p 0.026)**; 9/10 coins positive | BTC .04, ETH .02, SOL .03, ADA .01 | positive on 9/10 | positive on 10/10 | **Works now, weakly and fading**: last 12 months +22 bp (t 0.6); longs carry it (BTC long 0.73R, short 0.05R); LTC lost. None survives Holm alone |
| **Event-bar fade** | NQ (locked) | k 3x slot avg, L 10 days, stop=target 1.0x bar, entry window 90 min | +11 bp (0.15R), t 1.35 | +17 / +16 bp (0.23R), t 2.0, n 38 (2023-Mar 2024) | 0.004 | +7, t 1.5 | +8, t 1.5 | Meets the "works now" marks on 15 months; **pending locked check**; Holm 0.90 |
| | ES | same | +7 bp (0.08R), t 1.4 | +5.3 / +3.9 bp (0.16R), t 1.45, n 109 | 0.007 | +1, t 0.4 | +3, t 0.9 | Inconclusive; flat in 2025-26 (-2 / +3 bp) |
| BB breakout futures | NQ (locked) | 60m, BB(20, 3.0), stop 1 ATR, EMA200 | +13 bp, t 1.9 | +8.5 / +7.8 bp, t 1.2 | 0.29 | +11, t 1.1 | +7, t 0.3 | Inconclusive; pending locked check |
| | ES / gold (locked) / Brent | same | +8 / +1 / -8 bp | +0.7 / +1.6 / -7.1 bp (2x: -0.7 / 0.0 / -11) | 0.45 / 0.38 / 0.63 | <=0 | ~0 | No edge now (ES, gold); Brent fail |
| Asia-range breakout | gold (locked) | range 20:00-00:00, breakout to 10:00, SMA20, 0.5 ATR trail | +0.6 bp, t 0.26 | -1.2 bp, t -0.3 | 0.42 | -0.8 | +1.3 | **FAIL** (no 2019-22 edge to pick) |
| | silver / Brent / EUR / GBP / AUD / JPY | same | -0.9 / +1.9 / -3.3 / -3.7 / -2.9 / 0.0 bp | -14.6 (t -2.1) / +2.4 / -0.3 / -1.6 / -5.0 / -0.3 | | | | **FAIL** everywhere; the original gold rule: 2023-Mar 2024 -6.2 bp (t -1.5) |
| Turn-of-month | ES, NQ, RTY, DAX, FTSE, N225 | buy close 2 days before month end, sell close of day 5 | +97 / +110 / +90 / +71 / +41 / +8 bp | +22 / +27 / +3 / +35 / -12 / -3 bp, all t < 0.8 | 0.62-0.90 | ~0 | small + | **No edge**: same-length random long holds do as well (drift) |
| VIX-spike reversion | ES, NQ, RTY | VIX > 1.1x SMA20, hold 3 days | -14 / -11 / -14 bp | +29 / +51 / +30 bp, t 1.2-1.8 | 0.28-0.44 | + | + | **FAIL** (2019-22 negative); 2023+ gain = drift, doesn't beat random |
| Gamma regime (late-day momentum on low-GEX days) | ES | GEX bottom 10%, trade 15:00-16:00 | +5 bp, t 0.5 | -1.5 bp, t -0.3 | 0.57 | -8, t -1.7 | +2 | **DECAYED / fail** |
| Futures TS momentum | 40 futures | 252-day sign, inverse-vol | +29 bp/month, t 1.7 | -4.6 bp/month (2023-Sep 2025) | 0.72 (random signs) | +19 | +15 | **DECAYED** (matches N67) |

Per-market picks (in `res_*.csv`, rows `pick=market`) tell the same story; they were usually worse out of sample
than the family-wide rule (e.g. BNB, DOGE, LTC per-market BB picks lost in 2023+ while the family rule made money).

## Pooled tests (equal weight across markets, t of monthly means, so co-moving coins are not double-counted)
- Wick catcher (3 coins): test 2023+ +74.7 bp/trade (2x +67.7), **t 4.57**; design 2019-22 t 3.85; last 12 months +111 bp, t 2.7 (37 fills).
- BB crypto (10 coins): test **t 1.99** (2x 1.76), p 0.026; design t 3.36; **last 12 months t 0.61**.
- Event fade (NQ+ES): test +8.3 bp, t 1.26 (p 0.11); design t 2.30.
- BB futures (4): test 0.0 bp, t 0.36.

## Multiple testing
- 2,944 grid cells tried (F1 288, F2 756, F3 crypto 1,080, F3 futures 432, F4 132, F5 256), 38 family-pick tests.
- **Holm-adjusted** (38 tests): only **wick SOL survives (0.003)**; wick ETH 0.06; everything else >= 0.6.
- **Deflated Sharpe** of the picks on 2019-22 is below 0.95 for every pick (best: wick ETH 0.88, BB BNB 0.81). The
  plateau rule picks a robust cell, not the best one, so DSR is conservative here; but no pick is "significant after
  the search" on the design window alone.

## Wick-catcher details (the only robust survivor)
- Rule: every minute rest a post-only buy 2% below the previous 1m close (Binance USD-M perp), fill only if the low
  trades 1 bp through, sell at market 60 minutes after the fill minute, no stop, one position at a time.
- Without each coin's 3 best test trades: BTC +34, ETH +49, SOL +66 bp (still positive).
- Tail risk: worst test trade -3.4% (BTC), -7.6% (ETH), -8.4% (SOL); worst test drawdown -4.9 / -13.2 / -17.0
  trades' notional in % terms. Size by notional, not stops (stops hurt in the source study).
- Getting rarer on BTC (66, 40, 22, 8, 17, 4, 3 fills per year 2020-26); ETH 16 and SOL 17 fills in 2026 to Nov.
- Not checked here: fills on 1-second data for ETH/SOL (the source study confirmed BTC fills on 1-second data), queue
  position and Phemex's own wicks for ETH/SOL. The 1-minute model can overstate fills.

## What is waiting for the user (locked window, Apr 2024+, unrun)
`sh code/run.sh code/locked_check.py --user-approved` (refetches gold/silver 2024-26 from HistData, rebuilds trades
with frozen picks, gate = mean > 0 and one-sided p <= 0.05 at 1x cost and mean > 0 at 2x):
1. **Event fade on NQ** (family pick 115 and per-market pick 11) - the one locked check that matters.
2. BB breakout 60m on NQ and gold (picks 13, 7, 51).
3. Asia-range breakout on gold, silver and the 4 FX majors (already failed on 2019-24 data; the check is formal only).

## Caveats
- Crypto's test window was already used by earlier work (BB-B was found on 2018-21 and checked 2022-26), so the BB
  crypto result is a re-confirmation, not fresh evidence. The family pick (4h, BB 40/2.0, 2.5 ATR, EMA200) sits next to
  BB-B (4h, 30/2.5, 1.5 ATR, EMA200).
- Index and metals data are CFDs (Dukascopy, HistData); exact R differs from futures. RTY and copper are missing
  (Dukascopy blocked downloads with HTTP 503 during this run).
- 15-month locked-market test windows can confirm only large effects; "inconclusive" there means low power.

## Locked-window check, run 2026-12-09 with the user's approval (entries from 2024-04-01, frozen picks)
Gate: mean > 0 and one-sided p <= 0.05 at 1x cost, mean > 0 at 2x. Full output: out/locked_check_run.log.
18 tests; none passes a Holm correction across them (smallest p 0.004 vs 0.0028 needed).

| Test | n | Net bp/trade | t | p | Result |
|---|---|---|---|---|---|
| Event fade NQ, family pick (k3 L10 m1.0) | 64 | +13.6 | 2.44 | 0.009 | PASS |
| Event fade NQ, market pick | 270 | +1.0 | 0.35 | 0.36 | FAIL |
| BB 60m NQ, family / market | 188 / 370 | +2.7 / +4.6 | 0.46 / 1.12 | | FAIL |
| BB 60m gold, family / market | 120 / 123 | +17.7 / +2.1 | 1.66 / 0.21 | 0.050 / 0.42 | PASS (borderline) / FAIL |
| Asia breakout gold, family / market | 401 / 330 | +11.1 / +8.8 | 2.65 / 1.76 | 0.004 / 0.040 | PASS / PASS |
| Asia breakout silver, family / market | 394 / 230 | +14.3 / +11.8 | 1.72 / 1.07 | 0.043 / 0.14 | PASS / FAIL |
| Asia breakout EURUSD, GBPUSD, AUDUSD, USDJPY | | -5.9 to +1.1 | | | all FAIL |

Note: the gold/silver Asia picks had no edge in 2019-22 or 2023-Mar 2024; passing in Apr 2024+ matches the
gold bull run (the earlier "regime bet" verdict), not a stable edge.
