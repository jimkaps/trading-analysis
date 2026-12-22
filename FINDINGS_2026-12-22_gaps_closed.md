# Closing the gaps from the 22 Dec review

Pass marks were written and pushed before the tests ([`PREREG.md`](research_2026-12-22_gaps_closed/PREREG.md)). Scripts and outputs:
[`research_2026-12-22_gaps_closed/`](research_2026-12-22_gaps_closed/).

| Gap | Verdict |
|---|---|
| Wick catcher on dying coins | **Passed, only just.** Stop buying a coin for 7 days after a trade on it closes 10% or more down. It halves the damage; collapses still lose money |
| Live Phemex bot's trailing stop | **Both known trades fit the correct rule**, not the wrong one |
| Shared BTC risk limit | **No version met the pass mark.** BB-B adds almost nothing per unit of drawdown since Dec 2022 |
| T3 with other funds | QQQ/TLT/GLD is a good set, a bit lucky. Keep it |
| IBS with Friday trades | **Closed.** Not better in any of the four periods before 2023 |
| Lucid's rules | Still unconfirmed: Lucid's own pages can't be reached from cloud sessions |
| Early-close exit | Fixed in the scripts, not yet loaded in TradingView (yours to do) |
| Fill logs | Still missing (needs your exports) |
| Paid-data ideas | Left untested on purpose: not worth paying for |

## 1. Dead-coin rule (`dead_coin.py`)

Eight filters were compared on LUNA, FTT, SRM and 30 random coins. `P10-7` was chosen: crash-month loss −$6,159 → −$279, 97% of the normal
profit kept. It tied with the 30-day version; the file had no tie rule, so the one keeping more profit was taken. Then one look at new coins:

| Test ($1,000 a trade, Binance prices) | No filter | With the rule | Pass mark |
|---|---|---|---|
| 84 other coins that fell 70%+ within 7 days (Binance, 2020 – Nov 2026) | −$20,176 | **−$9,424** (53% less) | At least 50% less: pass |
| 99 other normal coins, 2023 – Nov 2026 | +$58,067 | +$57,332 (99%) | Keep 80%: pass |
| The study's 16 deep coins | +$10,631 | +$10,476 (99%) | Reported only |

- **It is a narrow pass.** Leaving out one coin (RAVE) puts the improvement at just about 50%.
- **It limits damage, it doesn't remove it.** With the rule, 54 of the 84 collapsing coins still lost, −64 bp a trade, worst closed trade −91%. The rule
  can only act after the first big loss.
- **With at most 2 open** it costs some profit: 99 normal coins +$5,431 → +$4,670, but closed drawdown −$2,237 → −$1,551.
- **79 of the 87 collapses were in 2025 and 2026**, probably mostly newer, smaller coins (not checked). So the coin list matters as much as the rule: keep to
  the fixed list of large coins and never add new listings.
- Phemex did list LUNA, FTT and SRM perpetuals (USD contracts, since delisted), so the risk is not only a Binance one.
- **The paper tests stay as they are** (their rules are frozen). Add this rule only in a new plan, before any real money.
- Limits: fills assume the price can be traded at in a crash; funding and delisting settlement are not modelled; trades in a coin's last
  2 hours of data are skipped.

## 2. The live bot's trailing stop (`bot_trail_check.py`)

The bot's two known trades, rebuilt on Phemex 4h bars from its own entry bars:

| Trade | Live exit | Correct rule (ratchet to the 4h close) | Wrong rule (from the highest or lowest price) |
|---|---|---|---|
| VOL short, 10 Nov | 20 Nov 20:00, 58,525, time exit | 20 Nov 16:00, 59,444, time exit | 13 Nov, 69,786, stopped |
| SFP short, 27 Nov | 29 Nov 18:28, 60,830 | 29 Nov, 60,795 | 29 Nov, 60,386 |

So the worry that SFP earns 0R live looks unfounded. Two trades is a small sample, and the bot's time exit seems to come one 4h bar later than
the rebuild. **To confirm:** the rebuild expects these since: VOL short 3 Dec 08:00 (about 56,161) out 7 Dec at 48,388; SFP short 9 Dec 12:00
(48,553) out 15 Dec at 45,995; SFP short 19 Dec 08:00 (47,237), still open at the end of the data. Compare them with the Phemex history.

## 3. Shared BTC risk limit (`btc_shared_risk.py`)

Binance perp, fees included, marked to market, % of a fixed starting balance. Pass mark: drawdown no more than 10% deeper than today's in both halves.

| Version | Sep 2020 – Nov 2022: a year / worst drop | Dec 2022 – Nov 2026: a year / worst drop | Pass |
|---|---|---|---|
| SFP + VOL at 0.5% (today) | 4.7% / −6.2% | 15.1% / −6.2% | |
| All three at 0.5% | 12.3% / −8.7% | 30.5% / −12.6% | No |
| All three at 0.5%, at most 1.0% open | 10.7% / −7.3% | 24.4% / −9.8% | No |
| All three at 0.33% | 8.2% / −5.8% | 20.4% / −8.4% | No |

- **Since Dec 2022 return per unit of drawdown is the same with or without BB-B** (2.43 against 2.42). It was better in 2020–22 (1.41 against 0.76).
- **If you add BB-B, use about 0.25% on each of the three.** That comes from scaling the table down after the tests, not from a passed test: about the same
  drawdown and return as today since 2022. Adding BB-B at 0.5% on top doubles the worst drop.
- BB-B's settings were found on part of this data, so its numbers are flattering.

## 4. T3 with other funds (`t3_funds.py`)

All 120 sets of three from ten funds, costs included. By Sharpe, QQQ/TLT/GLD ranks **3rd to 2015** and **12th in 2016–26** (0.83; the middle set 0.53,
all ten funds 0.66). Pass mark was top 10% in both halves: met, exactly at the edge. QQQ/IEF/GLD (shorter bonds) ranks 2nd and 3rd, but picking it now would
be hindsight. The rank order carries over only weakly between halves (0.26), and these funds were known winners when chosen.

## 5. IBS with Friday trades (`t3_funds.py`)

QQQ daily closes, £2,000 a trade, CFD costs. Filling at the close flatters both versions.

| Period | No Fridays (app), £ a year | Fridays allowed, £ a year |
|---|---|---|
| 1999–2005 | 255 | 250 |
| 2006–12 | 150 | 154 |
| 2013–17 | 141 | 101 |
| 2018–22 | 272 | 258 |
| 2023–26 | 179 | **314** |

The gain exists only in the period where it was spotted. Keep the app rule; no forward test needed.

## 6. Lucid's rules

Third-party guides mostly agree on: $500 minimum payout, 50% of profit up to $2,000, 90% split, five $150 days, floor locking at $50,100 on a payout request, no funded
consistency rule, flat by 16:45 New York (or before an early close), bots generally allowed. **Unclear:** whether an open loss that touches the floor closes the
account at once. Keep assuming it does, and ask Lucid support that one question in writing, plus whether TradersPost is allowed.

## Left for you

1. **Before 24 December:** paste both ORB scripts into TradingView, save, recreate the alerts. Or skip ORB E that day.
2. Compare the three December BTC trades in section 2 with your Phemex history, or send me the export.
3. Export Lucid and Trading 212 trade histories so fills can be checked.
4. Ask Lucid support the two questions in section 6.
