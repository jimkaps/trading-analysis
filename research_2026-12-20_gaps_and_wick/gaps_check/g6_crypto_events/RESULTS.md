# G6 crypto event-driven effects: RESULTS (2026-12-08)

Pre-registration: `PREREG.md` (sha256 in `PREREG_hash.txt`, written before any outcome was computed).
Code: `code/` (fetch.py, common.py, etf.py, xflow.py, liq.py, unlocks.py). Outputs: `out/*.json`, event CSVs.
Run from this folder: `python -P -E code/<script>.py`. Nothing was installed (pandas/numpy/scipy/requests already present).

**Bottom line: 0 of 4 primaries pass. All four event types had free data, so none needed paid data.
None of the strategies correlates with the live BTC 4h SFP+VOL (|corr| <= 0.07).**

## Data feasibility
| Event | Free source (no account) | History | Status |
|---|---|---|---|
| Token unlocks | DefiLlama public dataset bucket `defillama-datasets.llama.fi/emissions/<protocol>` (377 protocols). The `api.llama.fi/emission*` API returns HTTP 402 (paid), but the bucket its own pages read is open. Symbols from `coins.llama.fi`; prices from Binance USD-M perps (198 matched, delisted ones from the archive) | 2020-2026, mostly 2023+ | feasible |
| BTC ETF flows | Farside `bitcoin-etf-flow-all-data` HTML table | 746 days, 2024-01-11..2026-12-08 | feasible, short |
| Liquidations | Binance USD-M has **no** liquidation archive (the `liquidationSnapshot` folder is empty). COIN-M BTCUSD_PERP snapshots exist only 2023-06-25..2024-10-14. I used a proxy: hourly open-interest drop from the `metrics` archive (5m OI, 2020-09..2026-12). Direct USD-M liquidation history is CoinGlass API, Hobbyist $29/mo (personal use; I did not check how far back that tier's history goes) | 2020-09..2026-12 (proxy) | feasible via proxy |
| Exchange flows | Coin Metrics community API `FlowInExNtv`/`FlowOutExNtv` (BTC, daily) | 2015..2026-12-07 | feasible |

**Proxy check (liquidations):** of 43 OI-drop events inside the COIN-M snapshot span, 84% fell in the top 5% of
hours by liquidated USD. Median percentile rank was 0.987. The proxy does find liquidation clusters.

## Results (net of 6 bp/side taker; "ctrl pct" = percentile of the actual mean among 2,000 random-entry sets)
| Test | Period | N | Gross bp | Net bp | t (net) | Net @8bp | Ctrl pct / abnormal | MDE (2 SE) |
|---|---|---|---|---|---|---|---|---|
| **E1** ETF flow follow, 24h | design 2024-01..2025-03 | 82 | +1 | -11 | -0.38 | -15 | 0.41 | 58 bp |
| | validation 2025-04..2026-12 | 135 | +29 | +17 | 0.83 (p 0.20) | +13 | 0.93 | 42 bp |
| **X1** exch. net-flow fade, 24h | design 2017-09..2021-12 | 97 | +73 | +61 | 1.41 | +57 | 0.96 | 87 bp |
| | validation 2022-01..2026-11 | 112 | -3 | -15 | -0.57 | -19 | 0.45 | 51 bp |
| X2 (secondary) 72h | design | 97 | +57 | +45 | 0.49 | | 0.82 | |
| | validation | 112 | +86 | +74 | 1.47 | | 0.97 | (overlapping holds, t overstated) |
| **L1** liq-cascade reversion, 24h | design 2020-09..2023-12 | 104 | -18 | -30 | -0.70 | -34 | 0.28 | 86 bp |
| | validation 2024-01..2026-11 | 76 | +33 | +21 | 0.67 | +17 | 0.87 | 63 bp |
| L2 (secondary) 4h | design / validation | 104 / 76 | +8 / -3 | -4 / -15 | -0.18 / -0.92 | | 0.71 / 0.36 | |
| **U1** short pre-unlock [T-8,T-1], alt-minus-BTC, 24 bp RT | design 2020-23 | 134 (19 tokens) | +128 | +104 | 1.07 | +96 | abnormal +386 bp, t 2.55 | 193 bp |
| | validation 2024-26 | 628 (70 tokens) | +211 | +187 | 3.00 | +179 | **abnormal -3 bp, t -0.03** | 124 bp |
| U2 (secondary) post [T-1,T+6] | design / validation | 134 / 628 | +32 / +123 | +8 / +99 | 0.06 / 1.30 | | abnormal +193 / -109 bp | |

Extra regressions (E): the slope of the 24h return on flow z was -0.5 bp per z (t -0.03) in design and +21 bp (t 1.86) in validation.
Adding the prior 24h BTC return as a control barely changes it (+20 bp, t 1.82). Flows chase price: corr(z, prior 24h return) is 0.27-0.38.
X: the slope of the next-day return on z was negative in both periods but not significant (t -0.78, -0.51).

## Verdicts
| Event | Verdict | Why |
|---|---|---|
| **U token unlocks** | **FAIL** | Design t 1.07 < 2. In validation the raw +187 bp is real money, but it is not an unlock effect. The same tokens' random 7-day windows earned +219 bp from the same short-alt/long-BTC trade, so the abnormal return is -3 bp (t -0.03). The P&L is alts bleeding against BTC in 2024-26, which is a property of the altcoin family the user already closed. Clustering by month also cuts the raw t from 3.0 to 2.0. Descriptive only: large unlocks (>= 5% of supply) show abnormal +211 bp (t 1.01, n 112) in validation, which is not significant. |
| **E ETF flows** | **FAIL / underpowered** | Design net was negative. Validation +17 bp (t 0.83) is below the gate. Only effects of about 45-60 bp per trade could be detected with about 100 signals per period, so a realistic 10-20 bp effect cannot be confirmed or rejected before roughly 2029. The validation slope (t 1.86) is the only hint. Under the rules it cannot be rescued, but it could be re-checked on data after 2026-12. |
| **L liquidation cascades** | **FAIL** | Design net -30 bp. Validation +21 bp (t 0.67) is not significant. Observation, not a finding: the two directions behave differently. Long after a down-cascade gave +9 / +59 bp gross; short after a squeeze gave -52 / -39 bp, meaning squeezes kept going. That is post-hoc and is mostly BTC's long drift. 4h holds gave nothing. |
| **X exchange net flows** | **FAIL** | Design t 1.41 < 2, and validation net was -15 bp (control pct 0.45). Effects of about 50 bp or more can be ruled out in validation. The 72h secondary (+74 bp, t 1.47, overlapping trades) is descriptive only. |

## Correlation with the live BTC 4h SFP+VOL (daily P&L, 2021-01..2026-11-10)
E1 0.033, X1 -0.015, L1 -0.067, U1 -0.021 on all days. On trade days only: 0.08, -0.05, -0.18, -0.04. They would
diversify, but nothing passed, so this does not matter.

## Deviations, bug fixes, caveats (disclosed)
- Live series: the `btc_sleeves.pkl` pickle would not load with this pandas version. I used the identical
  `btc_pair` column of `~/work/pi-research/smooth/final_daily.csv` (SFP+VOL at 0.5%/sleeve, from 2021-01).
- Unlocks: before any results, I added a mapping sanity filter that drops a protocol when the DefiLlama current
  price and the Binance last close differ by more than 30%. It dropped 17 protocols (renames and symbol collisions, e.g. fantom, raydium).
  It was not in PREREG. Delisted perps could not be checked this way, so some mismatched symbols may remain (noise).
- Crash fixes made before any output existed: a pandas `.T` attribute bug, a datetime dtype error, the missing
  statsmodels package (replaced with a numpy OLS with HC1 errors), and Windows long-path file names.
  No rule was changed after results were seen.
- Look-ahead risks: Coin Metrics exchange-address labels are revised backward over time, and the history is the
  "reviewed" series, not point-in-time. DefiLlama treasury cliffs are observed after the fact, so they were excluded.
  Investor and team schedules are mostly known in advance, but the dataset is survivorship-biased: only protocols covered today are included.
- Funding was ignored. Shorts usually earn funding, which would add a little to U1/X short legs, but not enough to change any verdict.
- Overlap: U events cluster in calendar time (many tokens unlock mid-month), so per-event t-stats are optimistic
  (see the month-clustered t above). X2 72h trades overlap.
- The crypto locked test window (2024-04..2026-10) was already spent on H57. The validation periods here are "untouched for
  this signal", not pristine.
- Multiple testing: 4 primaries, validation Bonferroni p <= 0.0125. No primary got near it on a signal-specific basis.
