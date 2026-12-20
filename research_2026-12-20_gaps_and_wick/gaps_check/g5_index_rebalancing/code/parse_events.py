"""Parse Wikipedia change tables into data/events.csv (one row per added/removed ticker)."""
import io, sys, pathlib
import pandas as pd

root = pathlib.Path(sys.argv[1])
raw = root / "data" / "raw"
rows = []

def norm(t):
    if not isinstance(t, str) or not t.strip() or t.strip().lower() == "nan":
        return None
    return t.strip().replace(".", "-").split()[0]

sp = pd.read_html(io.StringIO((raw / "sp500_hist.html").read_text(encoding="utf-8")))[0]
sp = sp.iloc[:, :6]; sp.columns = ["date", "add_t", "add_n", "rem_t", "rem_n", "reason"]
for r in sp.itertuples():
    d = pd.to_datetime(r.date, errors="coerce")
    if pd.isna(d) or d.year < 2007:
        continue
    reason = str(r.reason)
    if norm(r.add_t):
        rows.append(dict(index="SP", side="add", ticker=norm(r.add_t), listed=d.date(), reason=reason))
    if norm(r.rem_t):
        rows.append(dict(index="SP", side="drop", ticker=norm(r.rem_t), listed=d.date(), reason=reason))

nd = pd.read_html(io.StringIO((raw / "ndx_hist.html").read_text(encoding="utf-8")))[0]
nd = nd.iloc[:, :6]; nd.columns = ["date", "add_t", "add_n", "rem_t", "rem_n", "reason"]
for r in nd.itertuples():
    d = pd.to_datetime(r.date, errors="coerce")
    if pd.isna(d):
        continue
    reason = str(r.reason)
    for side, t in (("add", r.add_t), ("drop", r.rem_t)):
        if norm(t):
            rows.append(dict(index="NDX", side=side, ticker=norm(t), listed=d.date(), reason=reason))

ev = pd.DataFrame(rows)
ev["mcap"] = ev.reason.str.lower().str.contains("market capitalization")
ev["recon"] = ev.reason.str.lower().str.contains("annual index reconstitution")
ev.to_csv(root / "data" / "events.csv", index=False)
print(ev.groupby(["index", "side"]).size(), ev.mcap.sum(), ev.recon.sum(), ev.ticker.nunique())
