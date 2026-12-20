"""Part C (PREREG.md): date S&P 500 addition announcements from cited S&P DJI press releases, test
buy open(A+1) -> sell close(E). Usage: python -I c_spadds.py <deep_folder> <g5_folder>"""
import sys, re, json, pickle
import numpy as np, pandas as pd
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf8')
ROOT, G5 = sys.argv[1], sys.argv[2]
OUT = f'{ROOT}/out'
COST = 24  # bp round trip


def parse_cites(soup):
    notes = {}
    for li in soup.find_all('li', id=re.compile(r'^cite_note')):
        cands = []
        for tag in li.find_all(attrs={'data-mw': True}):
            try:
                mw = json.loads(tag['data-mw'])
            except Exception:
                continue
            for part in mw.get('parts', []):
                if isinstance(part, dict) and 'template' in part:
                    p = part['template'].get('params', {})
                    cands.append({k: p[k]['wt'] for k in ('title', 'url', 'date') if k in p})
        if not cands:  # fall back to rendered text
            a = li.find('a', class_='external')
            if a:
                cands.append({'title': a.get_text(' ', strip=True), 'url': a.get('href', ''), 'date': ''})
        notes[li['id']] = cands
    return notes


def ann_date(c):
    m = re.search(r'/(20\d{6})-', c.get('url', '')) or re.search(r'(20\d{2}[01]\d[0-3]\d)', c.get('url', ''))
    if m:
        d = pd.to_datetime(m.group(1), format='%Y%m%d', errors='coerce')
        if pd.notna(d):
            return d, 'url'
    d = pd.to_datetime(c.get('date', ''), errors='coerce')
    return (d, 'date') if pd.notna(d) else (pd.NaT, '')


def main():
    soup = BeautifulSoup(open(f'{G5}/data/raw/sp500_hist.html', encoding='utf8').read(), 'html.parser')
    notes = parse_cites(soup)
    table = soup.find('table', class_='wikitable')
    rowinfo, cur_date, cur_refs = [], None, []
    for r in table.find_all('tr')[2:]:
        cells = [c.get_text(' ', strip=True) for c in r.find_all(['td', 'th'])]
        if not cells:
            continue
        d = pd.to_datetime(cells[0], errors='coerce')
        refs = [a['href'].split('#')[-1] for a in r.find_all('a', href=True) if 'cite_note' in a['href']]
        if pd.notna(d) and re.search(r'\d{4}', cells[0]):
            cur_date, cur_refs = d, refs
        elif refs:
            cur_refs = refs
        toks = set(re.sub(r'[|]', ' ', ' '.join(cells)).replace('.', '-').split())
        rowinfo.append((cur_date, toks, refs or cur_refs))
    ev = pd.read_csv(f'{G5}/data/events.csv', parse_dates=['listed'])
    ev = ev[(ev['index'] == 'SP') & (ev.side == 'add')].drop_duplicates(['ticker', 'listed'])
    out = []
    for e in ev.itertuples():
        refs = []
        for d, toks, rf in rowinfo:
            if d == e.listed and e.ticker in toks:
                refs = rf
                break
        best = None
        for rid in refs:
            for c in notes.get(rid, []):
                t = c.get('title', '')
                if 'S&P 500' not in t.replace('&amp;', '&'):
                    continue
                A, src = ann_date(c)
                if pd.isna(A) or not (e.listed - pd.Timedelta(days=60) <= A < e.listed):
                    continue
                score = ('join' in t.lower()) * 2 + 1
                if best is None or score > best[0] or (score == best[0] and A < best[1]):
                    best = (score, A, src, t)
        out.append(dict(ticker=e.ticker, listed=e.listed, mcap=e.mcap, nrefs=len(refs),
                        A=best[1] if best else pd.NaT, A_src=best[2] if best else '', title=best[3] if best else ''))
    D = pd.DataFrame(out)

    P = pickle.load(open(f'{G5}/data/prices.pkl', 'rb'))
    LAST = pd.Timestamp('2026-12-07')
    cal = P['SPY'].index[P['SPY'].index <= LAST]

    def align(t, listed):  # identical to g5 analyze.py
        if t not in P:
            return None, 'missing_ticker'
        px = P[t]
        prev = cal[cal < listed]
        if len(prev) == 0:
            return None, 'no_calendar'
        cands = [prev[-1]] + ([listed] if listed in cal else [])
        cands = [c for c in cands if c in px.index]
        if not cands:
            return None, 'no_price_at_event'
        E = max(cands, key=lambda c: px.at[c, 'Volume'])
        e = cal.get_loc(E)
        if e < 70:
            return None, 'short_history'
        hist = px.loc[cal[e - 60]:cal[e - 6], 'Volume']
        if len(hist) < 50:
            return None, 'short_history'
        med = hist.median()
        if not (med > 0 and px.at[E, 'Volume'] >= 1.5 * med):
            return None, 'no_volume_spike'
        return e, 'ok'

    def px(t, pos, col):
        d = cal[pos]
        return P[t].at[d, col] if d in P[t].index else np.nan

    recs = []
    for r in D.itertuples():
        st, row = 'no_dated_cite', dict(ticker=r.ticker, listed=r.listed, A=r.A, title=r.title, mcap=r.mcap)
        if pd.notna(r.A):
            e, st = align(r.ticker, r.listed)
            if e is not None:
                a0 = cal.searchsorted(r.A, side='right') - 1          # last trading day <= A (close A)
                a1 = cal.searchsorted(r.A, side='right')              # first trading day > A (entry open)
                if cal[a0] != r.A:
                    st = 'A_not_trading_day'
                elif a1 > e:
                    st = 'entry_after_E'
                else:
                    v = {k: px(r.ticker, p, c) for k, (p, c) in
                         dict(cA=(a0, 'Close'), oA1=(a1, 'Open'), cE=(e, 'Close'), cAm1=(a0 - 1, 'Close')).items()}
                    b = {k: px('SPY', p, c) for k, (p, c) in
                         dict(cA=(a0, 'Close'), oA1=(a1, 'Open'), cE=(e, 'Close'), cAm1=(a0 - 1, 'Close')).items()}
                    if np.isnan(list(v.values()) + list(b.values())).any():
                        st = 'price_gap'
                    else:
                        st = 'ok'
                        row.update(E=cal[e], days=e - a1 + 1,
                                   gap_bp=1e4 * ((v['oA1'] / v['cA'] - 1) - (b['oA1'] / b['cA'] - 1)),
                                   pre_bp=1e4 * ((v['cA'] / v['cAm1'] - 1) - (b['cA'] / b['cAm1'] - 1)),
                                   trade_gross_bp=1e4 * ((v['cE'] / v['oA1'] - 1) - (b['cE'] / b['oA1'] - 1)),
                                   closeA_to_E_bp=1e4 * ((v['cE'] / v['cA'] - 1) - (b['cE'] / b['cA'] - 1)))
        row['status'] = st
        recs.append(row)
    R = pd.DataFrame(recs)
    R.to_csv(f'{OUT}/c_events.csv', index=False)
    ok = R[R.status == 'ok'].copy()
    ok['net_bp'] = ok.trade_gross_bp - COST
    ok['net2_bp'] = ok.trade_gross_bp - 2 * COST
    ok['year'] = pd.to_datetime(ok.A).dt.year

    def clus(df, col):
        g = df.groupby('A')[col].mean()
        n = len(g)
        return n, len(df), g.mean(), (g.mean() / g.std() * np.sqrt(n)) if n > 2 else np.nan

    rows = []
    for era, lo, hi in (('design 2007-2016', 2007, 2016), ('validation 2017-2026', 2017, 2026), ('2012+', 2012, 2026), ('2019+', 2019, 2026)):
        s = ok[(ok.year >= lo) & (ok.year <= hi)]
        for col in ('gap_bp', 'pre_bp', 'trade_gross_bp', 'net_bp', 'net2_bp', 'closeA_to_E_bp'):
            nd, ne, m, t = clus(s, col)
            rows.append(dict(era=era, metric=col, n_dates=nd, n_events=ne, mean_bp=m, t=t))
    S = pd.DataFrame(rows)
    S.to_csv(f'{OUT}/c_summary.csv', index=False)
    pd.set_option('display.width', 200)
    print('Additions in events.csv:', len(D), ' with dated S&P 500 citation:', D.A.notna().sum())
    print('A source:', D.A_src.value_counts().to_dict())
    print('Status:', R.status.value_counts().to_dict())
    print('Coverage by year (usable / listed):')
    R['y'] = pd.to_datetime(R.listed).dt.year
    print(pd.concat([R.groupby('y').size(), R[R.status == 'ok'].groupby('y').size()], axis=1).fillna(0).astype(int).T.to_string())
    print('days held (A+1 .. E) distribution:', ok.days.describe().round(1).to_dict())
    print(S.round(2).to_string(index=False))
    v = S[(S.era == 'validation 2017-2026') & (S.metric == 'net_bp')].iloc[0]
    r19 = S[(S.era == '2019+') & (S.metric == 'net_bp')].iloc[0]
    v2 = S[(S.era == 'validation 2017-2026') & (S.metric == 'net2_bp')].iloc[0]
    passed = v.mean_bp > 0 and v.t >= 2 and r19.mean_bp > 0 and v2.mean_bp > 0
    print('GATE:', 'PASS' if passed else 'FAIL', f'(valid net {v.mean_bp:.1f} bp t {v.t:.2f}; 2019+ {r19.mean_bp:.1f}; 2x {v2.mean_bp:.1f})')
    # spot checks
    print(ok[ok.ticker.isin(['TSLA', 'SMCI', 'PLTR', 'DECK', 'UBER', 'COIN'])][['ticker', 'A', 'E', 'days', 'gap_bp', 'trade_gross_bp', 'title']].to_string(index=False))


if __name__ == '__main__':
    main()
