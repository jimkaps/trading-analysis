"""Offline checks of the early-close exit in nq_orb_prop.pine and nq_orb_strategy.pine (no TradingView needed).

The date rule and the exit conditions are read from the Pine files and run as Python:
1. the date rule against known CME early closes 2023-27, and against normal and fully closed days;
2. the 5-minute exit logic for preset E on a normal day, on early-close days with trading stopping at 13:00 or 13:15, and on
   a day that stops without being in the calendar (closed at the first bar after the reopening).
Run: python test_early_close.py   (or pytest)"""
import datetime as dt
import pathlib
import re
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).parent
FILES = ("nq_orb_prop.pine", "nq_orb_strategy.pine")
NY, LDN = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
# exchange_calendars "CMES" early closes, plus 3 July before a weekday 4 July (missing there; in mp80_rule_strategy.pine's
# checked list, and seen in NQ futures bars in 2025)
EARLY = """2023-01-16 2023-02-20 2023-05-29 2023-06-19 2023-07-03 2023-07-04 2023-09-04 2023-11-23 2023-11-24 2024-01-15 2024-02-19
2024-05-27 2024-06-19 2024-07-03 2024-07-04 2024-09-02 2024-11-28 2024-11-29 2024-12-24 2025-01-20 2025-02-17 2025-05-26 2025-06-19
2025-07-03 2025-07-04 2025-09-01 2025-11-27 2025-11-28 2025-12-24 2026-01-19 2026-02-16 2026-05-25 2026-06-19 2026-07-03 2026-09-07
2026-11-26 2026-11-27 2026-12-24 2027-01-18 2027-02-15 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-11-26""".split()


def block(f):
    s = (HERE / f).read_text()
    return s.split("// EARLY-BEGIN")[1].split("// EARLY-END")[0]


def date_rule(f):
    lines = [l for l in block(f).splitlines()[1:] if l.strip() and not l.startswith("//")]
    lines[0] = lines[0].replace(" =>", ":").replace("isEarlyClose", "def isEarlyClose")
    lines[-1] = "    return " + lines[-1].strip()
    ns = {}
    exec("\n".join(lines), ns)
    return lambda d: ns["isEarlyClose"](d.year, d.month, d.day, d.isoweekday() % 7 + 1)


def conditions(f):
    """{name: python code} for the exit conditions, as written in the Pine file"""
    s, out = (HERE / f).read_text(), {}
    for n in ("ex", "sameDayExit", "earlyExit", "pastExit", "inWindow"):
        m = re.search(rf"^{n}\s*= ([^\n]*)", s, re.M)
        if m:
            e = m.group(1).split("//")[0].strip()
            t = re.fullmatch(r"(.+?) \? (.+?) : (.+)", e)
            out[n] = compile(f"({t[2]}) if ({t[1]}) else ({t[3]})" if t else e, n, "eval")
    return out


def run(f, bars):
    """Preset E's exit state machine: position opened at the first bar in the window. Returns (entry, exit order) bar ends."""
    rule, cond = date_rule(f), conditions(f)
    ready = pos = False
    entry = exit_ = None
    for t in bars:
        e = t + dt.timedelta(minutes=5)
        mins = lambda x, z: x.astimezone(z).hour * 60 + x.astimezone(z).minute
        m, mX, mXEnd = mins(t, LDN), mins(t, NY), mins(e, NY)
        ns = dict(m=m, mX=mX, mXEndAdj=mXEnd + 1440 if mXEnd < mX else mXEnd, nyEnd=mXEnd, re=510, isDE=True, isNY=False,
                  exitHHMM=1555, endHHMM=830, earlyDay=rule(t.astimezone(NY).date()), toMin=lambda h: h // 100 * 60 + h % 100)
        for n, c in cond.items():
            ns[n] = eval(c, ns)
        if 450 <= m < 510:
            ready = m == 505
        if ready and entry is None and ns["inWindow"]:
            pos, entry = True, e.astimezone(NY)
        if ready and ns["pastExit"]:
            if pos:
                pos, exit_ = False, e.astimezone(NY)
            ready = False
    return entry, exit_, pos


def session(day, stop, reopen):
    """5-minute bar starts from 02:00 New York on `day` to `stop`, then two hours from `reopen`"""
    a = dt.datetime.combine(day, dt.time(2), NY).astimezone(dt.timezone.utc)
    z = dt.datetime.combine(day, stop, NY).astimezone(dt.timezone.utc)
    r = reopen.astimezone(dt.timezone.utc)
    step = dt.timedelta(minutes=5)
    return [a + i * step for i in range((z - a) // step)] + [r + i * step for i in range(24)]


def test_same_rule_in_both_files():
    assert block(FILES[0]) == block(FILES[1])


def test_dates():
    want = {dt.date.fromisoformat(x) for x in EARLY}
    for f in FILES:
        rule, d, got = date_rule(f), dt.date(2023, 1, 1), set()
        while d.year < 2028:
            if rule(d):
                got.add(d)
            d += dt.timedelta(1)
        assert got == want, (f, sorted(got ^ want))


def test_exit_times():
    D, T = dt.date, dt.time
    cases = [  # day, trading stops, reopens, expected exit order time
        (D(2026, 12, 22), T(17), dt.datetime(2026, 12, 22, 18, tzinfo=NY), "2026-12-22 15:55"),
        (D(2026, 10, 28), T(17), dt.datetime(2026, 10, 28, 18, tzinfo=NY), "2026-10-28 15:55"),   # UK and US clocks 4 h apart
        (D(2026, 11, 26), T(13), dt.datetime(2026, 11, 26, 18, tzinfo=NY), "2026-11-26 12:55"),
        (D(2026, 11, 27), T(13), dt.datetime(2026, 11, 29, 18, tzinfo=NY), "2026-11-27 12:55"),
        (D(2026, 12, 24), T(13, 15), dt.datetime(2026, 12, 27, 18, tzinfo=NY), "2026-12-24 12:55"),
        (D(2025, 1, 9), T(9, 30), dt.datetime(2025, 1, 9, 18, tzinfo=NY), "2025-01-09 18:05"),    # not in the calendar
    ]
    for f in FILES:
        for day, stop, reopen, want in cases:
            entry, exit_, pos = run(f, session(day, stop, reopen))
            assert entry and not pos and exit_ and exit_.strftime("%Y-%m-%d %H:%M") == want, (f, day, entry, exit_, pos)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
