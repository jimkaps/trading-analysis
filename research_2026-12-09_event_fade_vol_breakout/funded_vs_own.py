"""Event fade: cash P&L in a Lucid Flex 50K funded account vs trading your own money.
Daily $ P&L per 1 MNQ from streams.csv (Python backtest, costs included), scaled linearly by contracts.

Lucid Flex 50K (from saved notes, checked 2026-11-08/15):
  eval: $115 one-time (coupon $80.50), $3,000 target, $2,000 EOD trailing drawdown, 40% consistency
        (best day <= 40% of total profit when you pass).
  funded: $2,000 EOD trailing drawdown that locks at +$100 once end-of-day profit reaches +$2,100; no consistency;
        payout once 5 days of >= $150 profit since the last payout: withdraw 50% of profit, max $2,000; 90% split.
A busted funded account means buying a new eval. Busted eval = buy a new one ($115, conservative vs $80 reset).
"""
import numpy as np
import pandas as pd

S = pd.read_csv('streams.csv', index_col=0, parse_dates=True)
d1 = S['EventFade']
out = []
P = lambda s='': (print(s), out.append(str(s)))

FEE, TGT, DD, LOCK_AT, LOCK = 115.0, 3000.0, 2000.0, 2100.0, 100.0


def flex_timeline(v, q_eval, q_fund, split=0.9):
    """v: daily $ per 1 MNQ (numpy). Returns cash flow per day (fees negative, payouts positive) and event counts."""
    cash = np.zeros(len(v)); n_eval = n_pass = n_pay = n_bust_f = 0
    state = 'buy'
    for i, x in enumerate(v):
        if state == 'buy':
            cash[i] -= FEE; n_eval += 1; state = 'eval'; eq = 0.0; peak = 0.0; best = 0.0
        if state == 'eval':
            pl = x * q_eval; eq += pl; best = max(best, pl)
            if eq <= peak - DD:
                state = 'buy'; continue
            peak = max(peak, eq)
            if eq >= TGT and best <= 0.4 * eq:
                state = 'fund'; n_pass += 1; eq = 0.0; peak = 0.0; good = 0; continue
        elif state == 'fund':
            pl = x * q_fund; eq += pl
            if pl >= 150:
                good += 1
            floor = LOCK if peak >= LOCK_AT else peak - DD
            if eq <= floor:
                state = 'buy'; n_bust_f += 1; continue
            peak = max(peak, eq)
            if good >= 5 and eq > 0:
                w = min(0.5 * eq, 2000.0); eq -= w; cash[i] += split * w; good = 0; n_pay += 1
    return cash, dict(evals=n_eval, passes=n_pass, payouts=n_pay, funded_busts=n_bust_f)


P('=== Lucid Flex 50K with the event fade only, one account at a time ===')
P('Continuous run from 2 Jan 2019 to 13 Nov 2026 (7.9 years)')
v19 = d1.loc['2019':].to_numpy(); idx19 = d1.loc['2019':].index
for qe, qf in ((4, 1), (4, 2), (6, 1), (6, 2), (6, 3)):
    c, k = flex_timeline(v19, qe, qf)
    cs = pd.Series(c, idx19)
    yr = cs.groupby(cs.index.year).sum()
    P(f"  eval {qe} MNQ, funded {qf} MNQ: net ${c.sum():+,.0f}  (fees ${-c[c < 0].sum():,.0f}, payouts ${c[c > 0].sum():,.0f}) "
      f"evals {k['evals']}, passes {k['passes']}, payouts {k['payouts']}, funded busts {k['funded_busts']}")
    P('      by year: ' + '  '.join(f"{y}: {v:+,.0f}" for y, v in yr.items()))

P('\nStarting on a random day: net cash after 12 and 24 months (starts every 5 trading days, 2019 - late 2025)')
for qe, qf in ((4, 1), (6, 1), (6, 2)):
    for L in (252, 504):
        res = []
        for s in range(0, len(v19) - L, 5):
            c, k = flex_timeline(v19[s:s + L], qe, qf)
            res.append((c.sum(), k['payouts'], k['evals']))
        r = pd.DataFrame(res, columns=['net', 'pays', 'evals'])
        P(f"  eval {qe}/funded {qf} MNQ, {L // 252} yr: median ${r.net.median():+,.0f}  P25 ${r.net.quantile(.25):+,.0f}  "
          f"P75 ${r.net.quantile(.75):+,.0f}  lost money {(r.net < 0).mean():.0%}  median payouts {r.pays.median():.0f}  "
          f"median evals bought {r.evals.median():.0f}")

P('\nIf the eval is already passed (another way): funded only, 1 account, payouts after 12 months')
for qf in (1, 2, 3):
    res = []
    for s in range(0, len(v19) - 252, 5):
        v = v19[s:s + 252]; eq = peak = 0.0; good = 0; paid = 0.0; bust = False
        for x in v:
            pl = x * qf; eq += pl; good += pl >= 150
            floor = LOCK if peak >= LOCK_AT else peak - DD
            if eq <= floor:
                bust = True; break
            peak = max(peak, eq)
            if good >= 5 and eq > 0:
                w = min(0.5 * eq, 2000.0); eq -= w; paid += 0.9 * w; good = 0
        res.append((paid, bust))
    r = pd.DataFrame(res, columns=['paid', 'bust'])
    P(f"  funded {qf} MNQ: median paid ${r.paid.median():,.0f}  P25 ${r.paid.quantile(.25):,.0f}  P75 ${r.paid.quantile(.75):,.0f}  "
      f"bust within the year {r.bust.mean():.0%}")

P('\n=== Own money (no prop rules, no split, keep 100%) ===')
for era, a in (('2019 - 13 Nov 2026', '2019'), ('2021 - 13 Nov 2026', '2021'), ('2013 - 2018', '2013')):
    x = d1.loc[a:] if a != '2013' else d1.loc['2013':'2018']
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    for q in (1, 2, 3):
        e = (x * q).cumsum(); dd = (e.cummax() - e).max()
        yr = (x * q).groupby(x.index.year).sum()
        P(f"  {era:20s} {q} MNQ: total ${e.iloc[-1]:+,.0f}  per year ${e.iloc[-1] / yrs:+,.0f}  max drawdown ${dd:,.0f}  "
          f"worst year ${yr.min():+,.0f}  best year ${yr.max():+,.0f}")
x = d1.loc['2019':]
P('\n  Return on capital, 2019 - Nov 2026, account = $5,000 per MNQ (about 4x the worst drawdown):')
for q in (1, 2, 3):
    yr = (x * q).groupby(x.index.year).sum() / (5000 * q)
    P(f"    {q} MNQ on ${5000 * q:,}: " + '  '.join(f"{y}: {v:+.0%}" for y, v in yr.items()))

open('funded_vs_own.txt', 'w', encoding='utf-8').write('\n'.join(out))
