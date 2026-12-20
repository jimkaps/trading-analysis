"""Fill page_template.html with the numbers from curve.py and save wick_catcher_pnl.html in the session's root folder."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(H, 'curve.json')))
trades = list(csv.DictReader(open(os.path.join(H, 'trades.csv'))))
usd = [float(t['usd']) for t in trades]
money = lambda v: ('-' if v < 0 else '+') + '$' + format(abs(round(v)), ',')
win = lambda r: f'{sum(x > 0 for x in r) / len(r):.0%}'
rows = ''
for y in ('2023', '2024', '2025', '2026'):
    r = [float(t['usd']) for t in trades if t['exit'][:4] == y]
    rows += f"<tr><td>{y + (' (to Nov)' if y == '2026' else '')}</td><td>{len(r)}</td><td>{win(r)}</td><td>{money(sum(r))}</td></tr>"
tiles = ''.join(f'<div><span>{a}</span><b>{b}</b></div>' for a, b in (
    ('Total profit', money(sum(usd))), ('Trades', len(usd)), ('Win rate', win(usd)),
    ('Average per trade', f'{sum(usd) / len(usd) / 10:+.2f}%')))
page = open(os.path.join(H, 'page_template.html'), encoding='utf-8').read()
page = page.replace('__TILES__', tiles).replace('__ROWS__', rows).replace('__DATA__', json.dumps(data, separators=(',', ':')))
out = os.path.normpath(os.path.join(H, '..', '..', '..', 'wick_catcher_pnl.html'))
open(out, 'w', encoding='utf-8').write(page)
print('saved', os.path.basename(out), len(page))
