# Findings 2026-12-09: NQ event-bar fade and NQ volatility breakout on TradingView, grids, funded accounts

Full log, code and results: `research_2026-12-09_event_fade_vol_breakout/` (README.md there). Python backtests on Dukascopy NQ 1-minute data, 1 MNQ, 1 pt + $1.24 costs per round trip, unless stated.

## NQ volatility breakout (from FINDINGS_2026-12-09_prop.md)
- Rebuilt in Python (`vb_bt.py`): matches this branch's trades (97% same side, P&L corr 0.91).
- **2013-17 (never tested before) loses**: branch pick -$306/yr. 2018-22 +$2,687/yr (t 2.8), 2023-26 +$2,277/yr (t 1.4).
- Grid of 18,144 variants (band, stop, target, ADR length, band basis, narrow filter, last entry): 97% positive 2018-22, 93% 2023-26, only 20% in 2013-17. The edge is a post-2018 regime.
- Nothing clearly beats the branch pick. One change kept: **no new entries after 10:30** (2019 - Nov 2026: +$2.9k/yr, max DD $2.5k; 2013-18 +$464 instead of a loss).
- TradingView: `nq_vol_breakout.pine` v6 (saved as "NQ Vol Breakout TEST", layout "Vol breakout test", MNQ1! 1m). Defaults = band 0.3, stop 0.15 ADR, target 1 ADR, ADR 14, narrow filter off, last entry 10:30. Deep backtest Jan 2024 - 25 Nov 2026: TV 562 trades +$11,732 vs Python 556 trades +$11,758; TV max DD $2,139. v2 fixed US half-days (pending stops stayed live after the 13:00 close). v6 (2026-12-13): a live 1m chart loads only ~13 sessions, so the average range uses up to 14 sessions with a minimum of 8 (the Python rule); v3 needed 14 and could not run live. The backtest figures above are from v3; the latest 8 trades in the v6 deep backtest are identical. Live notify-only alert since 2026-12-13.

## Prop (Lucid Flex 50K) vs own money, breakout with 10:30 cutoff, 2019 - Nov 2026
- Own money 1 MNQ +$23.2k (DD $2.5k); 3 MNQ +$69.5k (DD $7.4k).
- Lucid eval 2 / funded 1 MNQ +$15.7k net; eval 3 / funded 3 +$28.8k (11 funded busts). Random 12-month start: a third lose money.
- Equity-curve filter (sit out below the N-day average of its own equity): worse on every measure.
- **Smoother cash = one Lucid account per strategy**: breakout 3/1, event fade 6/2, Method E 2/2, ORB15 3/3 (eval/funded MNQ). 4 accounts: +$119.6k, since 2022 longest flat 73 days, cash in 80% of months, no losing 6-month window. 2019-21 is flat for every strategy (longest flat since 2019: 594 days).
- Caveats: ORB15 and Method E also lost in 2013-18; ORB15 vs breakout daily corr 0.37; Method E needs ~10 evals a year. Lucid: max 5 accounts per household and live after 5 payouts (noted for LucidDirect; check for Flex).

## NQ event-bar fade (frozen pick, TradingView-checked)
- See README sections 1-8. TradingView deep backtest 195 trades +$9.3k; live alert runs v2 (frozen pick + 60-min window + skip marginal first closes).
- Uncorrelated with ORB15 / Method E / IBS (daily corr about 0). Own money 1 MNQ +$1,027/yr, DD $1,054; Lucid eval 6 / funded 2: +$8.9k over 7.9 years.
- Only works at the 08:30 and 14:00 scheduled releases; other volatile moments and volume filters fail (`volatile_moments.py`).
