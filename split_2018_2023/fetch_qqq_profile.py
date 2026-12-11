"""QQQ average 5-min volume by time of day (Yahoo, last 60 days) -> data/qqq_5m_volume_profile.csv.
Used by vwap_mp.py to weight the volume-less index minutes. Run: python fetch_qqq_profile.py"""
import yfinance as yf
d = yf.download("QQQ", period="60d", interval="5m", progress=False, prepost=False)
d.columns = [c[0] for c in d.columns]
d.index = d.index.tz_convert("America/New_York")
m = d.index.hour * 60 + d.index.minute
p = d.Volume.groupby(m).mean(); (p / p.sum()).to_csv("data/qqq_5m_volume_profile.csv"); print(len(p), "buckets")
