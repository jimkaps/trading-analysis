# Wick catcher: wider search, results (2026-12-13)

Plan: PREREG.md (written first; the position cap and s5 were added after seeing results). 864 settings x 20 coins, chosen on 2020-22, tested on 2023 to Nov 2026.

## Verdict
1. **The edge is real on coins never tested before.** Frozen rule (2%, 60 min), 17 new coins, 2023+: +50 bp, t 2.9, 17/17 positive (Binance). On Phemex's
   own prices it weakens to +34 bp, t 1.75: not enough on its own.
2. **Best setting found ("deep" version, pick A): buy 4% below the last 1m close, resting sell at that last close (full bounce), else sell at 120 min.**
   New coins 2023+: Binance +184 bp, t 4.5, 80% wins, 152/yr; Phemex +176 bp, t 4.2, 80% wins, 137/yr; every year and 17/17 coins positive; passes 2x cost
   and 10 bp trade-through. Neighbouring settings (3-4%, 60-240 min) work too.
3. **More trades by loosening the rule does not work.** Pick B (2.5% below the price 15 min ago, 1,881/yr): +20 bp, t 2.1, fails 2x cost. Rejected.
   1-1.5% drops: many more trades, +16-29 bp at 60 min, too thin to trust. More trades must come from more coins.
4. On ETH + SOL alone the deep version trades only ~12 times a year, so it needs the wider coin list.

## Risk: coins crash together
- Open loss on 2025-10-10 (Phemex, pick A): single trades down up to -73%; 18 fills that day, -$1,218 at $1,000 a fill.
- Pick A, Phemex, max 5 open, no leverage: 85 trades/yr, +29%/yr on capital, closed drawdown -12%, OPEN drawdown -56%.
- By the plan's test ("better" = higher yearly profit AND no worse profit/drawdown ratio) adding coins does NOT beat ETH + SOL: ratio 0.4-0.8 vs 1.2
  (frozen rule, 20 coins, max 3 open: 1.26 on Binance, but the Phemex average is weak).
- Any leverage above about 1.3x would have been liquidated on the worst trades.

## Caveats
- Phemex prices were only fetched for days with a Binance signal, so Phemex-only wicks are missing.
- Fills assume the resting order is hit; the cap assumes other orders are cancelled at once. Coin list = large coins of 2022 (some hindsight).
- 2023+ is now seen for these settings; only new data can confirm them. The frozen paper test is unchanged.
Files: grid_both.csv (all settings, both periods), s1_s2.log, s3.log, cap.log, s4_phemex.log, s5.log.
