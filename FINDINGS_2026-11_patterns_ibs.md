# Findings, Nov 2026: chart-pattern methods, ICT, fibs, and IBS improvements

This is a summary of research done in the IBS-app chat (17–30 Nov 2026). The full write-up, scripts and result tables are in
`jimkaps/android_kernel_samsung_crespo`, branch `claude/sharp-franklin-o9bmsa`, under `research/`:
`FINDINGS_2026-11.md`, `intraday/` (NQ), `intraday/btc/` (BTC) and `ibs_v2/`.

- **Data:** NQ 5-minute bars, 2020–26 (HistData Nasdaq-100); BTC 5-minute bars (Binance); daily Yahoo data for IBS.
- **Method:**
  - choose settings on an early period and check them on a later one;
  - for the big searches, lock the final period away and compare against the same search run on scrambled outcomes (a luck benchmark).

| Method | NQ | BTC |
|---|---|---|
| The Strat (2-1-2, 3-1-2, 2-2 and 3-2-2 reversals; 5m to monthly; FTFC; time windows) | No edge. Least bad: 4h 2-1-2 2R FTFC, not trusted | No edge |
| Trader Kane "Lab Model" (50% rebalance; sweep + iFVG) | No reliable edge | All lose |
| ICT setups (Silver Bullet, sweeps + iFVG, midnight open, PDH/PDL raid) × 14 filters | Silver Bullet + 20-day trend held in both periods, **but random entries on the same days and side did as well**, so the ICT entry adds nothing | Small edges before costs, gone after |
| Everything combined (70–80k strategies, final period locked) | Best result no better than luck; top picks about 0R in the final period | Worse than luck |
| Fibs as confluence (38.2–78.6%, OTE, premium/discount) | No improvement; fewer strong results than luck | Same |
| ORB on BTC, every hour | n/a | Every version loses (see `FINDINGS_2026-11-30_user_orb.md`) |

**IBS (the phone-app rule), QQQ, 2001–14 train / 2015–26 test.** None of these beat the current rule in both periods:
- size by volatility or by how oversold the market is;
- exit at the open;
- allowing Friday entries;
- short-selling;
- Bollinger, 3-down-day or turn-of-month entries.

On other markets, 2015–26:
- **US markets work:** SPY +£183/yr, IWM +£150/yr, DIA +£111/yr at £2k a trade (QQQ +£214).
- **Europe, UK and Hong Kong lose money:** DAX, FTSE, Euro Stoxx, Hang Seng.
- **Russell 2000 adds little:** its trades on days QQQ isn't trading made about +£2/yr. QQQ + IWM is a bigger bet on the same days, not diversification.

**Conclusion:** the only edge that held across every test is short-term mean reversion on US indices (the app's IBS rule). The ORB is a separate question (see `FINDINGS_orb_prop.md` and `FINDINGS_2026-11-30_user_orb.md`).
