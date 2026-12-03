# The 80% rule, searched thoroughly: 6,048 day versions + 108 weekly versions on NQ, ES and gold (3 Dec 2026)

**Verdict: no version of the 80% rule has an edge that holds up.** Out of 5,794 day-trading versions with
enough trades, none reached t = 2 on 2013–19, where the settings were chosen. That's fewer than pure luck
would produce from so many tries. The versions that look great on 2023–26 (the kind a recent backtest
or video would show) all **lost** in 2013–19. The "80%" isn't real either: after the trigger, price reaches the
far side of the value area 15–57% of the time, depending on the version, never near 80%.

Earlier work checked first: no 80% rule or value-area test existed in `trading-analysis` (all branches).
The kernel repo's Chart Champions research (`research/FINDINGS_2026-11_chart_champions.md`) tested naked
POCs as magnets on QQQ and BTC, and they failed. This is the first test of the 80% rule.

## The grid (declared before running; `market_profile/mp80_grid.py`)

Setup: today's session opens outside yesterday's value area, price comes back inside, trade toward the
other side. One trade a day, flat 5 min before the session end.

| Setting | Values |
|---|---|
| Profile | Yesterday's regular session (RTH) or full 24h (ETH); value area 70% or 80% |
| Trigger (timeframe) | Touch (stop order at the edge the moment price trades back in), or 1 or 2 consecutive **5 / 15 / 30 / 60-min** closes inside |
| Last entry | 2 h after the open, or 1 h before the close |
| Target | Far edge, POC, halfway to the far edge, 1R, 2R, none (session close) |
| Stop | Today's extreme outside value; 0.25 / 0.5 / 1.0 × value-area width beyond the edge; none |

- **Markets and sessions:** NQ and ES 09:30–16:00 New York; gold 08:20–13:30 (COMEX day session).
- **Data:** Dukascopy 1-minute, Jun 2013 – Nov 2026.
- **Costs:** micro futures, 2 ticks a side + commission.
- **Periods:** chosen on 2013–19 (A), checked on 2020–22 (B), then on 2023–26 (C), which was kept locked.
- **Luck control:** the identical grid on **fake value areas** (each day gets the value area of a random
  other day, scaled to yesterday's close), 3 draws per market.

## Results

| Market | Versions (≥100 trades) | Best t 2013–19, real VAs | Best t, fake VAs (3 draws) | t > 2 in 2013–19 | Still positive after |
|---|---|---|---|---|---|
| NQ | 1,950 | 1.42 | 0.81 / 1.15 / 1.56 | 0 | — |
| ES | 1,950 | 0.69 | 0.40 / 0.48 / 1.61 | 0 | — |
| Gold | 1,894 | −0.35 (all lose) | −0.12 / 0.32 / 0.57 | 0 | — |

The real value areas did no better than fake ones. On ES and gold, every one of the ~1,900 versions lost
money in 2013–19 except a handful.

**What a recent-only backtest would show you** (best versions by t on 2023–26, and how they did before):

| Market | Version | 2023–26 | 2013–19 |
|---|---|---|---|
| NQ | RTH 70%, 2 × 15-min closes, target POC, no stop | +12.2 pts/trade, t 2.3, +$569/yr per MNQ | −0.03 pts, t 0.0 |
| ES | RTH 80%, 1 × 60-min close, target far edge, stop 0.5 × width | +2.5 pts, t 2.1, +$695/yr per MES | −0.95 pts, **t −2.6** |
| Gold | ETH 70%, 1 × 30-min close, target halfway, stop 0.25 × width | +2.4 pts, t 2.4, +$849/yr per MGC | −0.71 pts, **t −4.3** |

This is how people can show convincing 80% rule results: pick the best of thousands of versions on the
last few years. The same versions lost money before that.

**How often the far side is actually reached** (all-day window, no stop or target):

| | Touch | 1 × 5m | 1 × 30m | 2 × 30m | 2 × 60m |
|---|---|---|---|---|---|
| NQ, RTH 70% | 56% | 57% | 56% | 49% | 43% |
| ES, RTH 70% | 55% | 56% | 57% | 53% | 47% |
| Gold, RTH 70% | 50% | 53% | 49% | 46% | 40% |
| 80% value area / 24h profiles | 15–51% | | | | |

Waiting for more confirmation makes the far side *less* likely, because the move has already used up part
of the distance by the time you enter.

**Weekly 80% rule** (last week's profile, the week opens outside, 1 or 2 daily closes back inside; 36
versions per market, `mp80_weekly.py`): 0 of 108 reached t = 2 on 2013–19.

## The one faint hint, and why it isn't tradeable

On NQ, real value areas were less bad than fake ones, and 269 versions were positive in all three periods
(fake: 3–90). Mostly: 24h profile with 70% value area, 15–30-min close trigger, wide stop, no target. But
their t in 2013–19 was only 0.45 (median), the best of them was t ≈ 2 over the whole period after
choosing it from 2,000, and the same settings lost on ES and gold. Per MNQ that's about $200–800 a year
with a drawdown of several thousand dollars. It isn't worth trading or paper-testing ahead of IBS or the
BTC trend bot.

## Why people still report making money with it

- Picking the best version on recent data (table above). Many versions make money in 2023–26 by chance.
- The far side is reached about half the time, so a lot of winning days get posted. Without the losing days,
  this can't be checked.
- Discretion (reading the tape, skipping days) can't be backtested. If someone really has an edge, it
  comes from that skill, not from the rule.
- Prop-firm and course income: payouts from a few lucky accounts out of many evaluations.

## Files

`market_profile/mp80_grid.py` (grid + fake-VA control), `mp80_summary.py` → `mp80_summary.txt`,
`mp80_grid_results.csv`, `mp80_grid_null.csv`, `mp80_far_hit.csv`, `mp80_weekly.py` → `mp80_weekly_output.txt`.
Gold data: `DUKA_INSTR=XAUUSD python fetch_data.py 2013-06-01 2026-11-30 data/mp/GC.parquet`.
Variants tried: 6,048 day + 108 weekly, plus 18,144 on fake value areas.
