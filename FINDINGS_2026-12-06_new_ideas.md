# Five new strategy ideas, not tied to IBS (6 Dec 2026)

**Verdict: none works.** Five ideas with published academic support were tested, none of them tried in
this repo before. Two looked promising at first (a Wednesday pattern and gold's Asian session), but
both disappeared on a second check.

Script: `research_2026-12_cfd_capital/new_ideas.py`, output `research_2026-12_cfd_capital/results/new_ideas.txt`.
Data: Dukascopy 1-minute Nasdaq-100 and gold (XAUUSD) Dec 2012 – Dec 2026, Yahoo daily (QQQ, SPY, IWM,
GLD, SLV, VIX, VIX3M). Trading 212 CFD costs: 0.02% a round trip on indices, 0.03% gold, 0.05% silver;
overnight financing T-bill + 2.5% on longs, 2.5% on shorts; 0.5% FX on P&L. Per £10k account, 1x position.
Rules fixed before running.

| Idea | Rule | Result | Verdict |
|---|---|---|---|
| N1 FOMC pre-announcement drift (Lucca & Moench 2015) | Long Nasdaq-100 14:00 the day before a scheduled FOMC statement → 13:55 on the day | 2019–26: +0.074% a trade, t = 0.4, 8 trades a year; 2020 −£556, 2021 −£159 | No edge left (published work also says it faded after 2015) |
| N2 VIX term structure | Hold QQQ while VIX / VIX3M < 0.95 | Score 279 / 154 (2007–14 / 2015–26) vs buy & hold 151 / 328 and 200-day filter 226 / 419 | Worse than a plain trend filter after 2015 |
| N3 Pairs mean reversion | 20-day z-score of QQQ/SPY, SPY/IWM, GLD/SLV; enter at ±2, exit at 0.5 or 10 days | QQQ/SPY −0.03% / −0.22%; SPY/IWM +0.12% / −0.34%; GLD/SLV −0.71% / −0.82% a trade | Loses |
| N4 Halloween (Bouman & Jacobsen 2002) | QQQ November–April only | Score 48 / 183 vs all year 38 / 328; May–Oct beat Nov–Apr in 2015–26 | No |
| N5 Gold by session | a) long 18:00 → 03:00 New York (Asia); b) long 03:00 → 16:55 (London + NY) | a) +0.005% (t 0.5) / +0.030% (t 2.0); b) −0.061% / −0.034%. Short (b) after costs: −0.004% / −0.032% | Asia only worked in gold's 2020–26 bull run; the daytime "drop" is costs, not a real fall |

## Notes

- **FOMC days** were found from the data, because federalreserve.gov is blocked from this environment:
  Wednesdays with the largest 14:00–15:00 move (statement plus the 14:30 press conference, held at every
  meeting since 2019), top 8 a year, at least 5 weeks apart. It matched 7 of 8 known 2022 meetings.
- **A Wednesday pattern** showed up along the way: holding the Nasdaq-100 from Tuesday 14:00 to Wednesday
  13:55 made +0.10% a trade after costs in 2013–19 (t 2.1) and 2020–26 (t 1.5). It was one of 5 weekdays
  tested, so it could be luck. On QQQ daily closes it made +0.009% in 1999–2006 and +0.003% in 2007–12:
  nothing. Rejected. Monday was strong only in 2020–26 (+0.20%), Friday weak only in 2020–26.
- The gold short was checked at 0.05% cost too: −0.024% / −0.052% a trade.
