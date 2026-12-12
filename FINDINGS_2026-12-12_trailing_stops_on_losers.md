# Can a trailing stop rescue a losing strategy? (12 Dec 2026)

Script: `research_2026-12-10_scalping/trail_on_losers.py`. Output: `trail_on_losers_output.txt`, `trail_on_losers_results.csv`, `trail_on_losers_extra.csv`.

## Verdict

**No. Not one losing strategy became profitable with a trailing stop.**
- **Scalps:** the losing scalps from 10 Dec were re-run with exactly the same entries and five trailing-stop exits.
  That's 76 settings × 5 exits = 380 combinations, and none made money in both halves (to 2021 and 2022–26).
  Trailing often made the losses smaller, but never turned them into profits.
- **Random-entry check:** trailing stops on random entries made results worse, not better. When the entry has no
  edge, the exit can't create one.

This fits everything found before: the good strategies make money from **when and which way they enter**
(IBS's oversold days, the BTC trend filter, ORB E's trend days). The exit only decides how much of that edge
you keep.

## How it was tested

- Each losing script ran unchanged, except that its stop/target routine was swapped for a trailing version. Entries,
  time limits, costs and the control levels stayed exactly the same.
- **R** = the trade's own starting risk (entry to stop). The original stop stays in place; the trail only
  tightens it, from the next minute.
- **Exits tested:**
  - the script's own exit;
  - a trail 1R behind the best price, target kept;
  - no target, trail 0.5R / 1R / 2R behind the best price;
  - no target, no trail until +1R, then trail 1R.
- **Costs:** NQ 1.62 pts a round trip, BTC 0.10%.

## Results (average per trade after costs; A = to 2021, B = 2022–26)

| Strategy (settings) | Exit | Best setting A | Best setting B | Settings profitable in both | Settings improved in both |
|---|---|---:|---:|---:|---:|
| **NQ round numbers** (18) | own exit | −1.2 pts | −2.0 pts | 0 | – |
| | best trail | −1.1 pts | −1.2 pts | **0** | 2–10 |
| **BTC round numbers** (18) | own exit | −0.10% | −0.10% | 0 | – |
| | best trail | −0.10% | −0.10% | **0** | 3–11 |
| **NQ night-session fade** (4) | own exit | −1.6 pts | −1.8 pts | 0 | – |
| | best trail | −1.5 pts | −1.5 pts | **0** | 2–4 |
| **BTC weekend "CME gap" fade** (36) | own exit | +0.34% | −0.36% | 0 | – |
| | best trail | +1.06% | −0.11% | **0** | 15–29 |

- **The trails often reduce the losses.** Cutting losers faster or letting a winner run a bit helps a little, but
  never by enough to cover costs.
- **The weekend-gap fade comes closest.** Trails make 2017–21 clearly positive, but every setting still loses in
  2022–26. That's the same pattern as the original test: the gap fade worked in the early crypto years and stopped.

**Random entries on NQ** (50 runs, one random long or short a day between 10:00 and 14:00 NY, stop 0.25 × ADR,
exit 15:55):

| Exit | Points/trade, to 2021 | 2022–26 |
|---|---:|---:|
| Stop only | −0.76 | +0.33 |
| Trail 0.5R / 1R / 2R | −1.33 / −1.33 / −1.03 | −1.35 / −0.77 / −0.11 |
| Start at +1R, trail 1R | −1.24 | −0.37 |

Every trail is worse than the plain stop. With no edge in the entry, a trailing stop adds trades that are cut
short in noise, and each one pays costs.

**ORB E rules on the S&P 500** were included as a possible loser, but they aren't one: +$2.39 a trade (1 MES) to
2021 and +$17.00 in 2022–26, as the earlier ORB work found ("profitable but redundant": 0.67 correlation with
NQ). Trails didn't improve it: 0.5R cut it to +$0.24 / +$6.00; 2R and start at +1R left it about the same.

## Not covered

- S5 (options-expiry pinning) and some S2 news variants have no stop, so an R-based trail can't be defined. S6 (the
  NQ–ES spread) exits on the spread, not on price.
- The older large studies (liquidity sweeps, ICT, The Strat, Market Profile, Bollinger scalps) weren't re-run
  here. Those already lost against random entries. Given the random-entry result above, a trailing stop won't
  change that.
