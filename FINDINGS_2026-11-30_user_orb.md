# Findings, 30 Nov 2026: the user's own London ORB vs preset E, and blends of the two

- **Data:** HistData Nasdaq-100 index, 5-minute bars, Jan 2020 – Nov 2026. This is index data, not futures, and has no pre-2020 history.
- **Assumptions:** 1 MNQ ($2/pt), 1.5 pts round-trip cost.
- **Fills:** if the stop and target fall inside one bar, the stop counts first.
- **Scripts:** `user_orb_vs_e.py` (the comparison) and `orb_blend.py` (the 432-combination blend; table in `orb_blend_results.csv`).

## The user's ORB (traded on two Lucid accounts)

- **Range:** 07:30–08:15 London.
- **Entry:** at the close of the first candle that closes outside the range. Assumed 5-minute candles; 15-minute was also tested.
- **Exits:** SL 411 pts, TP 205 pts, one trade a day.
- **Not specified by the user:** a time exit. Assumed flat at 15:55 New York; holding to the 16:40 NY Lucid cut-off was also tested.

## 1. User ORB vs preset E (`user_orb_vs_e.py`)

| 1 MNQ, 2020–26 | User ORB | Preset E |
|---|---|---|
| Net | +$30.1k ($4.4k/yr) | **+$52.6k ($7.7k/yr)** |
| Per trade | $17 | **$30** |
| Win % | 54% | 51% |
| Max drawdown | −$8.5k | **−$7.2k** |
| By year | 3.2k · 4.7k · 6.0k · 9.5k · 1.4k · **−0.6k** · 5.8k | 5.9k · 0.7k · 11.6k · 5.0k · 4.7k · 10.2k · 14.5k |

- **15-minute candles:** about the same total (+$29.1k) but a bigger drawdown (−$10.6k).
- **Holding to 16:40 NY:** +$30.3k.
- **Exits:** only 25% of trades reach the 205 TP and 4% hit the 411 SL. The other 71% close at the time exit, so the strategy is mostly "break out and hold".
- **The TP is the weak point.** Per year: SL 411 / TP 205 $4.4k; TP 411 $6.0k; no TP $6.3k (2024–26: $2.3k, $3.7k, $4.1k).
- **Overlap with E:** both trade on the same days (1,747 of 1,762). Daily P&L correlation is 0.59.
- **Opposite directions on 13% of days (221 days).** Running the user's ORB on one Lucid account and E on another would mean long on one and short on the other about one day in eight. Prop firms usually ban that as cross-account hedging, so check Lucid's rule.

## 2. Blending the two (`orb_blend.py`)

- **Grid (432 combinations):**
  - range end 08:15 / 08:30 / 08:45;
  - entry on touch (stop order) or on a 5-minute close;
  - stop 411 pts / 0.75×, 1× or 1.5× the 14-day average daily range / 1.5% / opposite side of the range;
  - TP none / 205 pts / 0.5× or 1× the daily range / 1R / 2R;
  - exit 15:55 or 16:40 NY.
- **Method:** picked on 2020–23, checked on 2024–26.

| Version | 2020–23 | 2024–26 | All | Max DD |
|---|---|---|---|---|
| User ORB | $5.8k/yr | $2.3k/yr | $4.4k/yr | −$8.5k |
| **Preset E** | $5.8k/yr | **$9.7k/yr** | **$7.4k/yr** | **−$7.2k** |
| Best on 2020–23 (08:15, close, 1.5×ADR stop, 1R) | $8.0k/yr | $5.1k/yr | $6.8k/yr | −$8.5k |
| Most stable blend (08:30, close, 1.5×ADR stop, 2R) | $7.4k/yr | $7.4k/yr | $7.4k/yr | −$8.5k |

**No blend beats E.** The best combination on 2020–23 fell away afterwards, and the most stable blend matched E's profit with a bigger drawdown.

Averaged over all other settings:
- **Stop:** an adaptive stop (1–1.5× the daily range, $5–6k/yr) beats the fixed 411 ($4–5k). A stop at the opposite side of the range loses money.
- **TP:** none or 2R is best. Small fixed TPs cut off the big trend days.
- **Range end:** 08:30 is slightly better than 08:15; 08:45 is worse.
- **Entry and exit time:** touch vs close and 15:55 vs 16:40 make little difference.

## Recommendation

- **Use preset E as it is** (strategy 4 on Lucid). The user's ORB turns into E once the 205 TP is dropped and the 411 stop is replaced by a daily-range stop.
- **If a candle-close entry is preferred,** use it with E's other settings; the results are about the same.
- **Put both Lucid accounts on the same strategy** to avoid opposite-direction days.

## Caveats

- **Pre-2020 data:** none here. E lost money in 2013–19 (`FINDINGS_orb_prop.md`), and the user's ORB is the same idea.
- **E's 2024–26 result is not fully out-of-sample.** E's settings were chosen on 2020–26 by earlier sessions.
- **Stop size:** E's stop has been 291 pts typically, 484 in 2026, and up to 1,000 (about $1.9k per MNQ). Check it against the Lucid drawdown room before each trade.

## 3. ORB on BTC at every hour of the day (`btc_orb_all_hours.py`)

- **Data:** Binance BTCUSDT spot, 5-minute bars, Jan 2020 – Oct 2026.
- **Cost:** 0.10% round trip.
- **Grid (1,746 versions):**
  - range start every hour (London) plus the user's 07:30;
  - 30 / 60-minute range (45 for 07:30);
  - entry on touch or on a 5-minute close;
  - stop 0.5× or 1× the 14-day average range, or the opposite side of the range;
  - TP none / 2R / 0.5× the stop (the user's 205/411 ratio);
  - exit 4 or 8 hours after the range.
- **Method:** picked on 2020–23, checked on 2024–26.

**Result: every version lost money in both periods.**

- **The user's ORB (07:30–08:15, close entry):** about −0.1% per trade, every variant. The best, with a 1× range stop, lost −0.03R.
- **By start hour, average over all settings:**
  - least bad: 14:00–15:00 London (US open) and 01:00–02:00, −0.05 to −0.07R in 2020–23 and −0.08 to −0.12R in 2024–26;
  - London morning: about −0.10R.
- **Against chance:** 0 of 1,746 had t above 2 in 2020–23, and none were profitable in 2024–26.
- **Before costs:** breakouts are about break-even (best hours about +0.05% a trade), less than the fee.

This matches `FINDINGS_orb_prop.md`, where presets D and E lost on BTC at every fee level. **Keep the London ORB on NQ only.**
