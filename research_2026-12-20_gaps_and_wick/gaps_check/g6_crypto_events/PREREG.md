# PREREG: G6 crypto event-driven effects (written 2026-12-08, before any outcome was computed)

Data feasibility was checked first (only schemas and date ranges looked at, no returns). No event-conditioned
return has been computed for any of the tests below when this file was written.

## Data (all free, no account, no key)
| Family | Source | Range |
|---|---|---|
| Token unlocks | DefiLlama public dataset bucket `defillama-datasets.llama.fi/emissions/<protocol>` (the JSON its own unlock pages use; the `api.llama.fi/emission*` API is paywalled, the bucket is not) + `coins.llama.fi` for symbols | schedules 2020+ |
| Alt prices | Binance USD-M perp daily klines (`fapi.binance.com`, fallback `data.binance.vision` monthly 1d archive for delisted) | 2019-09+ |
| ETF flows | Farside `bitcoin-etf-flow-all-data` table (US$m, total column) | 2024-01-11+ |
| Liquidation proxy | Binance `data.binance.vision` USD-M `metrics` BTCUSDT 5m open interest; Binance COIN-M `liquidationSnapshot` BTCUSD_PERP (2023-06..2024-10) only to sanity-check the proxy (descriptive) | 2020-09+ |
| Exchange flows | Coin Metrics community API `FlowInExNtv`, `FlowOutExNtv` (BTC, daily) | 2015+ |
| BTC price | Binance USD-M BTCUSDT perp 1h klines (fapi); spot daily `nq-es-edge-search/data/crypto/BTCUSDT.csv` only for pre-2019-09 exchange-flow design years | |
| Live strategy | `~/work/pi-research/smooth/btc_sleeves.pkl` daily P&L of SFP + VOL sleeves (2020-09..2026-11-10) | |

Costs: 6 bp per side taker (perps) as base, 8 bp as stress. Funding ignored (stated as caveat). All timestamps UTC.

## Pre-registered tests (4 primaries, 3 secondaries)

### U: Token unlocks (supply overhang)
- Event: date T where the sum of scheduled **cliff** unlocks in DefiLlama categories `insiders` + `privateSale`
  is >= 1.0% of the token's documented unlocked supply at T-1 (sum of all categories' cumulative `unlocked`).
  `noncirculating`/treasury cliffs are excluded (they are observed after the fact, not scheduled).
- Token must map (symbol) to a Binance USD-M perp `<SYM>USDT` (or `1000<SYM>USDT`) with >= 30 daily bars before T-8.
  Same token: drop an event within 10 days after a kept one.
- Return measure: market-adjusted r = r_alt - r_BTC (close-to-close daily, Binance perps), trade = short alt + long BTC
  (4 legs -> 24 bp round trip base, 32 bp stress).
- **U1 (primary)**: pre-unlock window: entry at close of T-8, exit close of T-1 (7 days). Short.
- U2 (secondary): post window: entry close of T-1, exit close of T+6. Short.
- Random control: for each event, 20 random 7-day windows of the same token in the same calendar year, excluding
  windows that overlap +-14 d of any of that token's events. Abnormal return = event r minus mean control r.
- Design: T in 2020-01-01..2023-12-31. Validation: T in 2024-01-01..2026-11-30.

### E: US spot BTC ETF net flows
- Flow F_D = Farside total for US trading day D (US$m). z_D = F_D / std(F over previous 60 trading days, excl. D).
- Entry 12:00 UTC of calendar day D+1 (all issuers published by then), exit 12:00 UTC D+2 (24 h), BTCUSDT perp 1h.
- **E1 (primary)**: follow the flow: long if z_D >= +1.0, short if z_D <= -1.0, else flat. Cost 12 bp round trip.
  Also reported: OLS slope of the 24 h return on z_D, with and without the prior 24 h BTC return as control
  (flows chase price, so the incremental part matters).
- Design: D in 2024-01-11..2025-03-31. Validation: D in 2025-04-01..latest.
- Power stated in advance: 24 h BTC sd ~2.5-3%, ~100-150 signal days per period -> SE of the mean ~0.25%.
  Only effects >= ~0.5%/trade are detectable. Expect "underpowered" unless the effect is large.

### L: Liquidation cascades (open-interest proxy)
- Hourly BTCUSDT: dOI = log change of 5m `sum_open_interest` over the hour (last snapshot of hour vs last of prior
  hour; 0.0 snapshots dropped), r = log return of the 1h perp bar. z-scores vs the trailing 720 h (excl. current).
- Event: z(dOI) <= -3 and |z(r)| >= 3. Down move = long liquidation cascade; up move = short squeeze.
  One event per 24 h (later events in that window ignored).
- **L1 (primary)**: reversion: after a down cascade go long, after an up squeeze go short; entry open of the hour
  after the event hour (+0 bars beyond the close), hold 24 h. Cost 12 bp.
- L2 (secondary): same, hold 4 h (the shortest hold not already closed by the sub-4h-scalping verdict).
- Random control: 2,000 random sets of the same number of entry hours in the same period, same long/short counts.
- Design: 2020-09..2023-12. Validation: 2024-01..2026-11.

### X: On-chain exchange net flows (BTC)
- N_D = FlowInExNtv - FlowOutExNtv for UTC day D. z_D = (N_D - mean_90) / sd_90 over previous 90 days (excl. D).
- Entry 00:00 UTC D+2 (24 h publication lag), hold 24 h.
- **X1 (primary)**: short if z_D >= +2 (coins onto exchanges -> selling), long if z_D <= -2. Cost 12 bp.
- X2 (secondary): same signal, 72 h hold.
- Also reported: OLS slope of next 24 h return on z_D.
- Design: D in 2017-09..2021-12 (returns: spot daily BTCUSDT.csv before 2019-09-10, perp after). Validation: 2022-01..2026-11.

## Gates
- A primary PASSES only if: design net mean > 0 with t >= 2.0; validation net mean > 0 with one-sided
  p <= 0.0125 (Bonferroni over 4 primaries) and >= 50% of the design mean; validation beats the random control at
  the 95th percentile (U: abnormal return t >= 2). Checked at 6 bp base AND still net > 0 at 8 bp stress.
- Secondaries are descriptive; they cannot produce a PASS on their own.
- If a family is short of events (validation N < 30) or the SE is too large to detect the design effect, verdict
  is "underpowered", not "fail".
- No rule changes after results. Any bug fix after seeing results is disclosed in RESULTS.md.
- Correlation with the live BTC 4h SFP+VOL: Pearson corr of daily P&L series (and event-day overlap) over the common span.
- Caveat noted in advance: the crypto locked test window (2024-04..2026-10) was already spent on H57 (momentum).
  These signals are different, but 2024-26 BTC price history has been seen by the researcher; validation here is
  "untouched for this signal", not a pristine holdout.
