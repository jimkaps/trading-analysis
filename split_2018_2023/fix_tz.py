"""HistData stamps turned out to be New York local time (with daylight saving), not fixed EST: the 09:30 cash-open
volume spike sits at the same stamp in January and July. Re-stamp a parquet saved by fetch_histdata.py.
Usage: python fix_tz.py file.parquet"""
import sys, pandas as pd
f = sys.argv[1]
d = pd.read_parquet(f)
naive = (d.index - pd.Timedelta(hours=5)).tz_localize(None)
d.index = naive.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
d = d[d.index.notna()]
d.index = d.index.tz_convert("UTC")
d = d[~d.index.duplicated()].sort_index()
d.to_parquet(f); print(f, len(d), d.index[0], d.index[-1])
