# PREREG — deep carry search (futures curve carry across asset classes)

Written 2026-12-09 before any return of a new variant was computed. Known beforehand: the gap study T3 result
(31 commodities, 63-day carry, top/bottom third, monthly, inverse vol: design 0.75, validation 0.51, 252-day
version -0.12, sign version ~0), the published carry literature (Koijen-Moskowitz-Pedersen-Vrugt 2018, data to 2012),
and the instrument list / date coverage of the pysystemtrade CSVs. So 2007-2024 is unseen by this code but not by the
literature, and the T3 cell itself is in this grid (it is a known cell; it is not given special status).

## Data and costs
- `~/work/nq-es-edge-search/pst_data/repo` (pysystemtrade commit bbf5cf8, to 2024-03-28): multiple prices (PRICE and
  CARRY contract) and back-adjusted prices. `pst_data/updated` (to 2025-09) only for the final one-shot check.
- Daily carry: (P_carry - P_price) / P_price / (T_price - T_carry), T = year + month/12 (as T3). Positive = the
  nearer contract is dearer, a long earns roll yield. Clipped to [-3, +3] (300%/yr) against bad prints.
- Returns: adj.diff() / PRICE.shift(); SUGAR_WHITE cleaned as in the trend study.
- Costs: the trend-study formula per instrument, using that instrument's own `spreadcosts.csv` and
  `instrumentconfig.csv` row: cost/side = max(spread / median price 2023-01..2024-03, 1bp) + commission fraction.
  Roll cost: 2 x |position| on roll days (as T3). Every result net of costs; 2x costs also reported.
- Timing (as T3): weights decided at the rebalance-day close, held from the next close, earning from the day after.
- Vol: 60-day std of daily returns, annualised, floored at 1%. Market is live after 250 days of history.

## Universes (fixed now)
| Universe | Markets |
|---|---|
| ALLCOM (T3's 31) | union of the five sectors below |
| ENERGY | BRENT_W CRUDE_W GASOIL GASOILINE GAS_US HEATOIL |
| METALS | COPPER GOLD PALLAD PLAT SILVER |
| GRAINS (ags) | CORN WHEAT REDWHEAT WHEAT_ICE OATIES RICE SOYBEAN SOYMEAL SOYOIL CANOLA |
| SOFTS | COCOA COCOA_LDN COTTON2 OJ SUGAR11 SUGAR_WHITE |
| LIVESTOCK (+dairy) | FEEDCOW LEANHOG LIVECOW MILK |
| BONDS (govt) | US2 US5 US10 US20 US30 GILT BUND BOBL SHATZ BUXL OAT BTP BTP3 BONO JGB CAD5 CAD10 CH10 KR3 KR10 |
| EQUITY (index) | SP500 NASDAQ RUSSELL DOW SP400 FTSE100 FTSE250 DAX CAC AEX IBEX SMI OMX EUROSTX HANG NIKKEI TOPIX KOSPI MSCISING FTSECHINAA |
| FX (vs USD) | AUD CAD CHF EUR GBP JPY MXP NZD BRE ZAR NOK SEK PLN CZK |

A rebalance needs at least 4 live markets with a signal (3 for METALS and LIVESTOCK); otherwise flat.

## Grid (per universe)
| Parameter | Values |
|---|---|
| mode | LS = long top q / short bottom q (cross-sectional); LO = long top q only |
| carry lookback L (days) | 1, 5, 21, 63, 126, 252 |
| smoothing | SMA or EMA (span L) of daily carry |
| normalisation | raw carry, or carry / 60-day vol |
| rank fraction q | 0.20, 0.33, 0.50 (k = max(1, floor(q n)) per leg) |
| rebalance | weekly (last business day of week) or monthly (last business day of month) |
| weighting | inverse vol, or equal notional (each leg sums to 0.5 of gross) |
| portfolio vol target | static, or dynamic: scale = clip(10% / 126-day realised vol of the unscaled strategy, 0.25, 4), set at each rebalance |
| sector-neutral (ALLCOM only) | no, or yes (rank within each sector, sectors with >= 3 live markets equal risk) |

576 cells per mode per universe, 1,152 for ALLCOM; x2 modes; 9 universes -> **11,520 variants**.
LS is the primary family for every verdict. LO is reported against an equal-risk long-all benchmark of the same
universe (LO minus benchmark = what carry adds).
Reference cells (reported, not selected): T3 base cell; time-series sign of 63-day carry.

## Scoring (plateau, not best cell)
Score of a cell on a window = Sharpe (daily, annualised, net of base costs). Plateau score = median Sharpe of the
cell and its neighbours one step away in L and in q (up to 3 x 3 = 9 cells, same categorical settings).
The selected variant = highest plateau score. Also reported: the single best cell, the share of all cells with
Sharpe > 0, and the neighbourhood of the selected cell out of sample.

## Windows
1. **Full history**: select on design 1988-01..2006-12, evaluate once on validation 2007-01..2024-03.
   (Bonds/equity/FX have few live markets early; design uses whatever is live, flat otherwise.)
2. **Walk-forward 2012+ and 2019+**: at each 1 January Y = 2012..2024, select by plateau on the trailing 10 calendar
   years (primary; 5 years as sensitivity) and trade year Y (2024 = Jan-Mar). Out-of-sample results = the
   concatenated traded years from 2012 and from 2019. Switching cost at year starts is ignored (disclosed).
   Also reported: the fixed design pick on 2012+ and 2019+ (out of sample since design ends 2006).
3. **Final one-shot check** Apr 2024..Sep 2025 on `pst_data/updated`, only for markets there that are not metals or FX
   (CORN CRUDE_W GAS_US HEATOIL LEANHOG LIVECOW SOYBEAN WHEAT; bonds; equity), with the design pick and the last
   walk-forward pick. Reported separately, not gated.
4. **LOCKED, not run**: metals and FX from Apr 2024 (user's lock). Also FX from Jan 2022: `HANDOFF.md` item 6 says
   FX 2022-Nov 2026 is a locked window and the earlier gap study stopped FX at 2021, so FX here ends 2021-12-31.
   `code/locked_check.py` is prepared and left unrun.

## Multiple testing
- Deflated Sharpe ratio (Bailey-Lopez de Prado 2014) of the selected design cell, with N = cells in that universe
  and mode and with N = 11,520, using the variance of Sharpe across the cells.
- Out-of-sample tests across 9 universes (LS): Bonferroni one-sided 5% -> t >= 2.54 (9 tests).

## Verdict per universe (LS)
- **robust**: validation Sharpe >= 0.40 and t >= 2.0; 2x-cost validation Sharpe >= 0.30; walk-forward 2012+
  Sharpe >= 0.30 and 2019+ Sharpe > 0; at least 6 of 9 neighbourhood cells positive on validation.
- **recent-only**: not robust, but walk-forward 2012+ Sharpe >= 0.30 and 2019+ >= 0.30, and 2x-cost 2012+ >= 0.20.
- **fail**: otherwise.

## Micro / mini version
CME USD contracts with micro or mini size: GOLD_micro, COPPER-micro, CRUDE_W_micro, GAS_US_mini, GASOILINE_micro,
CORN_mini, WHEAT_mini, SOYBEAN_mini (commodities); SP500_micro, NASDAQ_micro, RUSSELL (M2K), DOW (MYM) (equity);
AUD_micro, CAD_micro, CHF_micro, EUR_micro, GBP_micro, JPY_mini (FX); no bond micros (US2/US5/US10 full-size shown).
Each class's selected variants are run on its micro subset with that subset's own costs (continuous weights), then
with whole contracts at $25k, $50k and $100k (10% vol target, contracts = round(weight x capital / contract
notional), commissions and spreads per contract). Not searched; no parameter is chosen on the micro results.

## Rules
One run of the grid; no grid change after seeing results; any code fix after a run is disclosed in RESULTS.md.
Private venv; free data only; no trading.
