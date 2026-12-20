"""Download Wikipedia pages (raw HTML) with index change tables."""
import requests, pathlib, sys
out = pathlib.Path(sys.argv[1])
H = {"User-Agent": "research-script/0.1 (personal backtest)"}
for name, title in [("sp500_hist", "Historical_components_of_the_S%26P_500"),
                    ("ndx_hist", "Historical_components_of_the_Nasdaq-100"),
                    ("ndx_list", "List_of_NASDAQ-100_companies")]:
    r = requests.get("https://en.wikipedia.org/wiki/" + title, headers=H, timeout=30); r.raise_for_status()
    (out / f"{name}.html").write_text(r.text, encoding="utf-8")
    print(name, len(r.text))
