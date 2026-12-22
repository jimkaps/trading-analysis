# Data, repositories and open items

## Repositories and branches

| Repo / branch | What's there |
|---|---|
| `jimkaps/trading-analysis` main | ORB (`FINDINGS_orb_prop.md`), Bollinger (`FINDINGS_bollinger.md`), 24 Nov and 30 Nov findings, pattern/IBS summary, `STRATEGIES.md`, TradingView scripts (`nq_orb_strategy.pine`, `nq_orb_prop.pine`, `btc_bb_breakout.pine`, `ibs_long_strategy.pine`, `nq_bb_ema_strategy.pine`, `btc_bbb_vol.pine`, `mp80_rule_strategy.pine`, `tv_fixed/`), `LUCID_AUTOMATION.md`, all research scripts and folders (`adaptive/`, `altcoins/`, `market_profile/`, `research_2026-12_*`, `research_2026-12-09_gaps/`, `research_2026-12-09_new_ideas/`). `README.md` is the one-page index |
| `jimkaps/trading-analysis` main, `execution/` | `ACTION_PLAN_2026-12-01.md`, `execution/` (maker vs taker, deep search, wick catcher, `bot/maker_entry.py`, `bot/sfp_vol_bot.py`, tests); merged from branch `ccr-503af036-gy6phq` on 1 Dec 2026 |
| `jimkaps/android_kernel_samsung_crespo` branch `ccr-8e1b69d6-fr2870` | Latest IBS project: `HANDOFF_FOR_AI_AGENT.md` (full IBS brief), `HOW_TO_USE.md`, `ibs_assistant/` (desktop app, Raspberry Pi service), `android_app/` (Kotlin app, GitHub Actions build `build-ibs-app.yml`, releases `ibs-app-build-N`), `qqq_ibs_bot/`, `research/` (IBS, trend, Chart Champions, pattern tests) |
| `jimkaps/android_kernel_samsung_crespo` branch `claude/sharp-franklin-o9bmsa` | Same IBS project up to 23 Nov, plus BTC versions of the intraday pattern tests (`research/intraday/btc/`) |
| `jimkaps/trading-analysis` main, `ibs-trader/` | Trading 212 IBS bot (app rule, verified against the app's test fixture; manual/CFD, paper and Invest/ISA API modes) and the 15:50 decision-time backtester (`backtest --minute-data`) |
| `jimkaps/trading-research` | **Does not exist on GitHub.** A bundle with code and data (`trading-research-with-data.bundle`) was sent to the user to push themselves |

The kernel repo is the user's default session repo. The trading work there lives only on
branches, never on the default branch.

## Datasets

| Dataset | Source | Range | How to get it |
|---|---|---|---|
| Nasdaq-100 index, 1-min | Dukascopy | Jun 2013 – Nov 2026 | `fetch_data.py` (trading-analysis); install `pandas numpy numba pyarrow` |
| ES, BTC, gold, 1-min | Dukascopy | Jan 2020 – Nov 2026 | `fetch_data.py` |
| BTC 1-min, out-of-sample | Dukascopy | May 2017 – Dec 2019 | Joined into `btc_1m_2017_2026.parquet` |
| NQ futures-style continuous | Dukascopy / `fetch_futures.py` | 2013–26 | `futures_test.py` uses it |
| Nasdaq-100 index (NSXUSD), 5-min, New York time, volume always 0 | HistData | Jan 2020 – 12 Nov 2026 | `NQ_5m_2020.csv` (31 MB), `trading_research_data.zip` (182 MB), `fetch_histdata.py` |
| BTCUSDT perp, every trade → 1-s bars | Binance public data | Dec 2022 – Oct 2026 | `execution/fetch_perp_1s.py` |
| BTCUSDT perp 1-min, funding | Binance | Jun 2022 – Oct 2026 | `execution/fetch_perp_1m.py` |
| BTCUSDT perp 1-min | Phemex public API | Jan 2023 – Oct 2026 | `execution/fetch_phemex_1m.py` |
| BTCUSDT spot 1-h / 5-min | Binance | 2018 / 2020 – 2026 | `execution/fetch_spot_1h.py`, research scripts |
| BTCUSDT 4h for 10 other coins | Binance public data (data.binance.vision) | 2017–26 | Was in a lost scratchpad; re-download monthly 4h kline zips |
| QQQ, SPY, IWM, DIA, NQ=F, ES=F, TLT, GLD, ^NDX daily; QQQ 1-h (2 y) and 5-min (60 d) | Yahoo (yfinance) | 1999–2026 | `yf.download(ticker, period='max', auto_adjust=False)`, saved as `QQQ.csv`, `NQ_F.csv` etc. |
| BTCUSDT perp 4h (Phemex public API; Binance perp 2020–26 and spot Aug 2017–26 from data.binance.vision) | Phemex / Binance | Nov 2022 – Dec 2026; 2017–26 | Committed as CSV in `research_2026-12-09_gaps/` (≈ 3 MB); `fetch_phemex_4h.py`, `fetch_binance_4h.py` |
| Every Binance spot USDT coin ever listed (delisted included), 1d; 15 coin/BTC pairs 4h; BTCUSDT spot 1h Aug 2017 – Nov 2026 | data.binance.vision (bucket listing gives delisted coins) | 2017–26 | `research_2026-12-09_new_ideas/fetch_crypto.py universe / pairs / btc1h OUT_DIR` (≈ 90 MB, not committed) |
| ^NDX, ^GSPC, VFINX, VUSTX, ^IRX daily | Yahoo | 1980s–2026 | `research_2026-12-09_new_ideas/fetch_yahoo.py OUT_DIR` |
| Nasdaq-100 and S&P 500 1-min Nov 2016 – Nov 2026 (`data/nq_1m_2016.parquet`, `data/es_1m_2016.parquet`); Binance BTCUSDT spot 1-min Aug 2017 – Nov 2026 (`data/btc_1m_binance.parquet`) | Dukascopy / Binance public data | 2016–26 | `research_2026-12-10_scalping/fetch_duka_monthly.py` (resumable, ~35 min each), `fetch_btc_binance_1m.py` |
| Polymarket 15-min BTC markets (16,492) | gamma-api / clob / data-api.polymarket.com | Jun – Nov 2026 | Was in a lost scratchpad; those hosts were added to the user's Default cloud environment |

Large data and result tables (`*.parquet`, `*.pkl`) are git-ignored in trading-analysis.

## Work lost when sessions were archived (1 Dec 2026)

These existed only in session scratchpads. Their conclusions are in this skill and the
consolidated doc, but the files are gone:

- the strategy check of 1 Dec (`FINDINGS_2026-12-01_strategy_check.md`, `sfp_vol.py`,
  `sfp_checks.py`, `ibs_timing.py`, `multicoin.py`, `combo_size.py`);
- the LucidFlex rules spec and simulator (rebuilt here as `scripts/lucidflex_sim.py`);
- the Polymarket scripts, raw data and recorder.

Status 9 Dec 2026: superseded rather than re-created. `sfp_vol.py` / `sfp_checks.py` →
`research_2026-12-09_gaps/sfp_vol_live.py` and `sfp_oos.py`; `ibs_timing.py` → `ibs-trader/` (15:50
backtester); `multicoin.py` → `altcoins/`; `combo_size.py` → the sizing table in
`FINDINGS_2026-12-06_cfd_idle_capital.md`. The Polymarket work was rejected and is not worth re-creating.

## Open items (updated 9 Dec 2026)

The single up-to-date list is the "Open items" table in the repo's `README.md`; keep the two in step.

Research gaps (`FINDINGS_2026-12-09_gaps.md`):
- Done 9 Dec (on main): SFP leg checked against the TradingView trades (keep it); exact SFP rules tested on 2017–22;
  BB-B + VOL Pine script written with a Python twin; minimum order size for half-size shorts; Lucid
  automation branch merged into the work branch; README and skill brought up to date.
- Still open: compile and run `btc_bbb_vol.pine` in TradingView (prompt in `research_2026-12-09_gaps/`);
  the BB-B forward test (pass mark written); confirm the live Phemex bot's trailing rule: its two known trades
  fit the correct one (22 Dec, `FINDINGS_2026-12-22_gaps_closed.md`), check the December trades too (live
  rule: ratchet to close − k × ATR at each 4h close). All 9 Dec work is on main.
- Closed 9 Dec: the 80% rule check's "Not done" list (`market_profile/mp80_tv_match.py`, `tv_trade_check.py`).
- Closed 9 Dec: five new ideas as grid searches (crypto momentum, month-end rebalancing incl. the IBS overlap
  check, opex week, CME gap, ETH/BTC ratio): `FINDINGS_2026-12-09_new_ideas.md`. Nothing open from it.

Account and execution items, as listed on 1 Dec (ask the user which are done):

Do now:
- Phemex bot: maker-first entries via `maker_entry.py`, testnet first; stops from the fill
  price, triggered on last price.
- Phemex bot: leverage to 3× or lower.
- Lucid: rebuild the cushion above $50,100 before the next payout; ask whether the floor
  locks at request or at approval.
- Both Lucid accounts on the same strategy.
- IBS app: move the signing key out of the public repo into a GitHub secret.
- Trading 212: confirm whether the £ order box is position value or margin.
- Log every fill for ORB E and IBS; check the Phemex fee tier.

Decide:
- Sizes for IBS and BTC trend (needs account sizes and the biggest acceptable drop).
- Whether to start the T3 trend sleeve (half size or paper).
- Whether to remove the Polymarket hosts from the Default environment.

Optional:
- Wick catcher forward test.
- QQQ opening-range fade paper trade.
- Check whether the bot ran on 8–9 Nov.
- Deploy the desktop IBS assistant on the Raspberry Pi.
- Add the Trend card to the desktop assistant.
