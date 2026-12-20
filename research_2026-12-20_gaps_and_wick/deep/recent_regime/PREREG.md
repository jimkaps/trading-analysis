# Pre-registration: deep search on "recent-only" methods (2019+ and 2012+), 2026-12-09

Written before any result of this study was computed. Hash in `PREREG_sha256.txt`. Any change after results is
listed under "Amendments" at the end, with the reason.

Question: do the methods that earlier work rejected only because they failed on 2012-2019 data **work now**?
Excluded by the user: IBS, NQ opening-range / London breakout / preset E, BTC 4h SFP+VOL.

## Data (free only; nothing bought, no sign-ups)
| Market | Source | Span used here |
|---|---|---|
| NQ (USATECHIDXUSD CFD) | Dukascopy 1m, local copy (nq-es-edge-search/data/idx) | 2013-01 to **2024-03-31** (locked after) |
| ES (USA500IDXUSD CFD) | same | 2013-01 to 2026-11 |
| RTY (USSC2000IDXUSD CFD) | Dukascopy 1m, fetched | data start to 2026-11 |
| Gold XAUUSD, silver XAGUSD, copper COPPERCMDUSD | Dukascopy 1m, fetched only to 2024-03-31 | 2012 to **2024-03-31** (locked after) |
| WTI LIGHTCMDUSD | Dukascopy 1m, fetched | 2012 to 2026-11 |
| EURUSD, GBPUSD, AUDUSD, USDJPY | Dukascopy 1m, local copy | 2012 to **2024-03-31** (locked after) |
| BTC, ETH, SOL, BNB, XRP, ADA, DOGE, LINK, LTC, AVAX | Binance public spot 1h (2017-08+) and USD-M perp 1m (BTC/ETH 2020+, SOL 2020-10+, local) | full; crypto window already spent |
| ES/NQ/RTY daily, VIX, intl indices | local Yahoo daily copies | 2012 to latest |
| SqueezeMetrics GEX | local copy (gaps_check/g1_4) | 2012 to 2026-12 |
| 55 futures (pysystemtrade adjusted prices, updated set) | local copy | 2012 to 2025-09 |

Locked windows (NQ intraday, FX intraday, metals intraday, Apr 2024+): **not loaded**. Code asserts the cutoff.
`code/locked_check.py` is prepared with the frozen picks and is **not run**.

## Costs (round trip; baseline and 2x reported)
- MNQ 2x0.25 pt slippage + $1.24 commission = 1.12 pt; MES 0.75 pt; M2K 0.45 pt; MGC $0.32/oz; SIL $0.0112/oz;
  MHG $0.0015/lb; MCL $0.032/bbl; FX micro futures 3 pips (EUR, AUD), 4 pips (GBP), 3 pips-equivalent JPY (0.03).
- Crypto perps: 6 bp per side taker = 12 bp round trip (2x = 24 bp). Wick catcher: 1 bp maker in + 6 bp taker out = 7 bp
  (2x = 14 bp).
- Daily ES/NQ/RTY trades: the same futures cost per round trip, converted to % of price.

## Families and grids (all grids fixed here)
**F1 Event-bar fade** (NQ, ES, RTY; 5m bars, New York time). Event bar = the 08:30 or 14:00 5m bar whose range
>= k x its mean range on the same slot over the previous L trading days. Fade the first later 5m close beyond the
event bar's high (short) / low (long) within W minutes; entry at that close; stop and target = m x event range from
entry; exit 11:00 (08:30 events) / 15:55 (14:00 events). One trade per event.
k {1.5, 2, 2.5, 3} x L {10, 20, 40} x m {0.5, 0.75, 1, 1.5} x W {30, 90, 150} = 144 variants per market.

**F2 Asia-range breakout** (gold, silver, copper, WTI, EURUSD, GBPUSD, AUDUSD, USDJPY; 5m bars, NY time). Range
from S to E; first 5m close beyond it between E and X; stop at the other side of the range, trailed at T x daily
ATR14 behind the best close; flat 16:00. Trend filter: none, or close above/below SMA20 (daily) for longs/shorts.
S {18:00, 20:00} x E {00:00, 02:00, 03:00} x X {06:00, 08:00, 10:00} x filter {none, SMA20} x T {0.25, 0.5, 1.0}
= 108 variants per market. The original gold rule is S 20:00, E 02:00, X 08:00, SMA20, T 0.5.

**F3 Bollinger breakout** (10 coins on Binance spot 1h; NQ, ES, RTY, gold from Dukascopy 1m resampled; filler bars
dropped). Close outside BB(n, w) -> enter next bar open in the breakout direction; stop s x ATR14, trailed to the
middle band once the band is beyond the stop; time stop 50 bars (60m) / 100 bars (240m); optional EMA200 trend filter.
TF {60, 240} x n {20, 30, 40} x w {2, 2.5, 3} x s {1, 1.5, 2.5} x EMA200 {off, on} = 108 variants per market.

**F4 Wick catcher** (BTC, ETH, SOL perp 1m). Every minute rest a buy at prev close x (1 - d); filled if the low trades
1 bp through; sell at the close h minutes later; no stop; one position at a time.
d {0.75, 1, 1.25, 1.5, 2, 2.5, 3}% plus d = q x 24h st.dev. of 1m returns, q {8, 12, 16, 24}; h {5, 15, 30, 60}
= 44 variants per coin. Buy side only (the sell side lost in the source study).

**F5 Daily calendar/regime** (ES, NQ, RTY; plus DAX, FTSE, N225 for TOM cross-market):
- F5a turn-of-month: buy at the close n trading days before month end, sell at the close of trading day m of the new
  month. n {1..5} x m {1..5} = 25.
- F5b VIX-spike reversion: VIX close / SMA(p) - 1 > z -> buy the index at that close, hold H days (no overlap).
  p {10, 20} x z {0.1, 0.2, 0.3, 0.4} x H {1, 3, 5, 10} = 32.
- F5c gamma regime: on days after GEX is in the bottom g% of its trailing 252 days, trade ES (USA500 1m) in the
  direction of the day's move (prior 16:00 close to time t) from t to 16:00. g {10, 20, 30} x t {15:00, 15:30} = 6.
- F5d futures time-series momentum (pysystemtrade adjusted prices, all markets with data): sign of the L-day return,
  inverse 60-day vol sizing, monthly rebalance, costs from the data's spread file. L {21, 63, 126, 252} = 4.

## Walk-forward schemes (each family x market)
1. **S19 (primary "works now" test):** choose on 2019-01-01..2022-12-31, test **once** on 2023-01-01..end
   (end = 2024-03-31 for NQ/FX/metals; latest data otherwise; crypto 1m/perp start 2020).
2. **R19:** rolling yearly re-selection inside 2019+: each year Y >= 2021 traded with the pick from 2019..Y-1.
3. **R12 (2012+ separately):** rolling yearly re-selection with an expanding window from data start (2012/2013;
   crypto 2018); first traded year = start + 3. Reported as stitched out-of-sample, overall and for 2019+.

**Selection score:** t-statistic of per-trade net returns (bp of notional; daily strategies: per-trade %), at baseline
cost, needing >= 30 trades in the design window (F3 240m, F4, F5b: >= 15). **Plateau score** = median score of the
variant and its one-step neighbours along each numeric parameter (categorical ones fixed: filter, TF, slot set). The
pick is the highest plateau score. Two picks per family: (a) **per market**, (b) **family-wide** = the variant with the
highest median plateau score across the family's markets (one rule for all; primary).

## Controls and multiple testing
- **Random control:** each picked variant's test-window trades are replaced 1,000 times by trades with the same side
  and holding time, entered at a random bar of the same time-of-day window (intraday) or a random day (daily/F3/F4)
  in the same year, exited on time, same cost. p = share of draws whose mean >= the actual mean.
- **Deflated Sharpe** (Bailey/Lopez de Prado) of each pick on its design window, using the number of variants tried
  and the variance of their per-trade Sharpe ratios.
- **Holm** correction across all S19 family-wide test p-values (one-sided t-test of the test-window mean).
- Variants tried are counted and reported.

## Verdicts (per family x market, from S19 family-wide pick; per-market pick reported alongside)
- **WORKS NOW:** test mean > 0 at 1x and 2x cost, one-sided p <= 0.05, random-control p <= 0.05, and R19
  stitched out-of-sample > 0.
- **PROMISING / INCONCLUSIVE:** test mean > 0 at 1x cost but one of the other conditions missing.
- **DECAYED:** design plateau positive but test mean <= 0.
- **FAIL:** design plateau score <= 0 (nothing positive to pick even on 2019-22) or the pick loses to random entries in design.
- Locked markets: verdict is "pending locked check" on top of the 2023-Mar 2024 result (only 15 months, low power).

## Power note (written before results)
A 15-month test with ~40-100 trades can only confirm effects of roughly t >= 1.65 at ~0.25-0.4 R per trade. A
negative or insignificant result on the locked markets' short test window is "insufficient evidence", not proof of
no edge. The open markets (ES, RTY, WTI, crypto, daily) give ~3-4 test years.

## Amendments (added after the runs; original text above is unchanged, SHA-256 in PREREG_sha256.txt)
Data-access changes, made before the affected families were run (no results seen for those markets):
1. Dukascopy started throttling and then returned HTTP 503 for every request (2026-12-09, ~00:00). RTY (USSC2000IDXUSD)
   and copper could not be fetched: **RTY dropped from F1 and F3, copper dropped from F2.** No free substitute.
2. Gold and silver taken from **HistData free M1** (the source of the original commodity matrix) instead of Dukascopy,
   2012-01 to 2024-03-31. HistData offers 2024 only as a whole-year file: it was downloaded, cut to Jan-Mar 2024 in
   memory before saving, and the zip deleted. Apr 2024+ metals data was not inspected or stored.
3. Crude: HistData has no WTI for Jan 2024-Jun 2026, so **Brent (BCOUSD) replaces WTI** in F2, and Brent was added to the
   F3 futures group (open market, full coverage to Nov 2026). Cost as for MCL.
4. FX: the Dukascopy 2024 yearly file is read and cut at 2024-03-31 in memory (assert in lib.load_m1). NQ/ES Dukascopy
   data starts 2013, so "2012+" means 2013+ for NQ/ES (2012+ for metals/FX/Brent/daily; crypto from 2017-18).
5. F5d used the 40-market *updated* pysystemtrade set (to Sep 2025), not 55 markets (the label FUT55 in outputs is stale).
6. Intl indices (DAX/FTSE/N225) in F5a: cost 2 bp round trip (not specified above).
7. The private venv lives in the session scratchpad (`rv`), because Windows' 260-character path limit broke pip
   installs under this folder; numba cache likewise. Nothing was installed into the shared user site.
8. Random control and the 1h Binance spot bars for F3 crypto were used as written; perps were used only for F4.
