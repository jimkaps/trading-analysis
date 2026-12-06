# The remaining suggestions: stocks, FX, other commodities, selling volatility (6 Dec 2026)

**Verdict: nothing new to trade.** FX and commodity rules lose. Sector and stock rules only roughly match
holding the market, with the same big drawdowns. Selling volatility works until it crashes, and
neither it nor put writing can be traded on Trading 212. Nothing comes close to IBS for profit per £ of
drawdown (IBS on QQQ scored 525 in 2001–14 and 899 in 2015–26 on the same measure).

Script: `research_2026-12_cfd_capital/remaining_ideas.py`, output `research_2026-12_cfd_capital/results/remaining_ideas.txt`.
Yahoo daily data. Trading 212 CFD costs: 0.02% a round trip on index and sector ETFs, 0.10% single stocks,
0.01% FX, 0.05% commodities and SVXY; financing T-bill + 2.5% on longs, 2.5% on shorts (FX 2.5% either
way, interest-rate carry not included); 0.5% FX on monthly P&L. Per £10k, 1x exposure. Rules fixed before
running. Score = £ a year per £1,000 of worst drawdown.

| Strategy | Score, period 1 / period 2 | Benchmark score | Verdict |
|---|---|---|---|
| S1 Sector momentum: 3 best of 9 SPDR sectors by 12-1 month return, monthly | 61 / 310 (2000–12 / 2013–26) | All 9 equal weight: 27 / 213 | Slightly better than the market, same kind of drawdown (−£5.6k per £10k) |
| S2 Sector reversal: 2 worst sectors over 5 days, held a week | 89 / 116 | 27 / 213 | Mixed |
| S3 Stock momentum: top 5 of 48 large US stocks, monthly | 283 / 304 (2006–15 / 2016–26) | Equal weight: 170 / 375 | Mixed, and flattered by survivorship bias |
| S4 Stock reversal: 5 worst over 5 days, held a week | 200 / 403 | 170 / 375 | Slightly better, survivorship-biased, worst year −£1.7k per £10k |
| F1 FX trend: 7 majors vs USD, by sign of 12-month return | −76 / −68 (2005–14 / 2015–26) | – | Loses (−£381 / −£306 a year) |
| F2 FX reversal, weekly | −65 / −77 | – | Loses |
| C1 Commodity trend: USO, UNG, DBA, DBB, SLV, GLD long/short | −31 / −14 (2008–16 / 2017–26) | All six long: −71 / 30 | Loses |
| V1 Short volatility: hold SVXY | 311 / 148 (2012–18 / 2019–26) | – | Lost 50% of the position in one day (6 Feb 2018) |
| V2 SVXY only while VIX < VIX3M × 0.95 | 774 / 37 | – | Great until 2018, almost nothing since |
| V3 Put writing (CBOE PUT index, no costs) | 163 / 297 (1999–2012 / 2013–26) | SPY: 69 / 383 | Smoother than SPY, but not better since 2013 |

## Notes

- **Survivorship bias:** S3 and S4 use today's large companies, which are known winners. That flatters every
  stock rule, so they are judged only against the equal-weight list. Neither beat it clearly in both periods.
- **Trading 212 limits:** UK retail can't buy US-listed ETFs like SVXY, and Trading 212 has no options. Single
  stock CFDs are available but cost more. Volatility and put selling would need another broker (IG offers
  VIX and options), with crash risk.
- **FX carry** (holding high-interest currencies) was not tested: there is no interest-rate data here.
- The long-only equity rules (S1–S4) make most of their money from the market going up, so their
  drawdowns are 3–7 times IBS's per £ of profit.
