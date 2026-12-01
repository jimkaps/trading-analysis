"""Offline checks for the TradersPost messages built by nq_orb_prop.pine (no TradingView needed).

1. Reads the lines between "// JSON-BEGIN" and "// JSON-END" in nq_orb_prop.pine, translates that Pine code
   to Python, builds the entry and exit messages for sample trades and checks them against TradersPost's
   webhook spec (github.com/TradersPost/docs, webhook-spec.json): valid JSON, only known fields, allowed
   values, numbers as numbers, stop and target on the right side of the entry.
2. Checks the contract-expiry rule used for the roll pause (third Friday of the month) and the next-contract
   rule against the calendar, using the same formulas as the Pine functions expiryOf() and nextOf().

Run: python test_nq_orb_prop_json.py   (or pytest)
"""
import calendar
import datetime as dt
import json
import pathlib
import re

PINE = pathlib.Path(__file__).with_name("nq_orb_prop.pine")
MINTICK = 0.25

# From TradersPost webhook-spec.json (request body properties and enums)
TOP_KEYS = {"action", "cancel", "expiration", "extendedHours", "extras", "ignoreTradingWindows", "intrinsicValue",
            "limitPrice", "optionType", "orderType", "price", "quantity", "quantityType", "sentiment", "signalPrice",
            "stopLoss", "stopPrice", "strikeCount", "strikePrice", "strikesAway", "takeProfit", "ticker", "time",
            "timeInForce", "trailAmount", "trailPercent"}
ACTIONS = {"buy", "sell", "exit", "cancel", "add"}
ORDER_TYPES = {"market", "limit", "stop", "stop_limit", "trailing_stop"}
QTY_TYPES = {"fixed_quantity", "dollar_amount", "risk_dollar_amount", "percent_of_equity", "percent_of_position"}
SL_KEYS = {"type", "percent", "amount", "stopPrice", "limitPrice", "trailAmount", "trailPercent"}
SL_TYPES = {"stop", "stop_limit", "trailing_stop"}
TP_KEYS = {"limitPrice", "percent", "amount"}


# ---------------------------------------------------------------- Pine -> Python
def _split_top(expr: str, ch: str) -> int:
    """Index of the first `ch` outside string literals and parentheses, or -1."""
    q, depth = None, 0
    for i, c in enumerate(expr):
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == ch and depth == 0:
            return i
    return -1


def _expr(e: str) -> str:
    e = e.strip()
    qi = _split_top(e, "?")
    if qi >= 0:                                   # cond ? a : b  ->  (a) if (cond) else (b)
        rest = e[qi + 1:]
        ci = _split_top(rest, ":")
        return f"(({_expr(rest[:ci])}) if ({_expr(e[:qi])}) else ({_expr(rest[ci + 1:])}))"
    out, q, buf = [], None, ""
    for c in e:                                   # rename Pine built-ins outside string literals only
        if q:
            buf += c
            if c == q:
                out.append(buf); buf = ""; q = None
        elif c in "'\"":
            out.append(_code(buf)); buf = c; q = c
        else:
            buf += c
    out.append(_code(buf) if not q else buf)
    return "".join(out)


def _code(s: str) -> str:
    return s.replace("str.tostring(", "pine_tostring(")


def pine_json_block() -> dict:
    lines = PINE.read_text().splitlines()
    a = next(i for i, l in enumerate(lines) if "// JSON-BEGIN" in l)
    b = next(i for i, l in enumerate(lines) if "// JSON-END" in l)
    py, body = [], []

    def flush():
        if body:
            *init, last = body
            py.extend(init)
            py.append(re.sub(r"^(\s*)", r"\1return ", last, count=1))
            body.clear()

    for line in lines[a + 1:b]:
        if not line.strip() or line.strip().startswith("//"):
            continue
        m = re.match(r"^(\w+)\(([^)]*)\)\s*=>\s*(.*)$", line)
        if m:                                     # function header
            flush()
            name, args, rest = m.groups()
            if name == "num":                     # provided below with the same rounding as format.mintick
                continue
            py.append(f"def {name}({args}):")
            if rest.strip():
                body.append("    " + _expr(rest))
            continue
        if line.startswith("    "):               # function body line
            m2 = re.match(r"^(\s+)(\w+)\s*=\s*(.*)$", line)
            body.append(f"{m2.group(1)}{m2.group(2)} = {_expr(m2.group(3))}" if m2 else "    " + _expr(line))
            continue
        flush()
        m3 = re.match(r"^(\w+)\s*=\s*(.*)$", line)  # global assignment
        py.append(f"{m3.group(1)} = {_expr(m3.group(2))}")
    flush()
    return {"src": "\n".join(py)}


def build(contract="MNQH2027", qty=2, phase="Evaluation"):
    ns = {
        "contract": contract, "qty": qty, "phase": phase,
        "na": lambda v: v is None,
        "num": lambda v: f"{round(v / MINTICK) * MINTICK:.2f}",
        "pine_tostring": lambda v, *fmt: str(v),
    }
    exec(pine_json_block()["src"], ns)
    return ns


# ---------------------------------------------------------------- checks
def check_order(msg: str, side: str, entry: float, sl: float, tp):
    assert "NaN" not in msg and "none" not in msg.split('"note"')[0], msg
    d = json.loads(msg)
    assert set(d) <= TOP_KEYS, set(d) - TOP_KEYS
    assert d["ticker"] == "MNQH2027" and d["action"] == side
    assert d["orderType"] in ORDER_TYPES and d["orderType"] == "market"
    assert d["quantityType"] in QTY_TYPES and d["quantity"] == 2 and isinstance(d["quantity"], int)
    assert isinstance(d["signalPrice"], (int, float)) and d["signalPrice"] == entry
    assert d["cancel"] is True and "sentiment" not in d
    s = d["stopLoss"]
    assert set(s) <= SL_KEYS and s["type"] in SL_TYPES and s["type"] == "stop"
    assert isinstance(s["stopPrice"], (int, float)) and s["stopPrice"] == sl
    if tp is None:
        assert "takeProfit" not in d
    else:
        t = d["takeProfit"]
        assert set(t) <= TP_KEYS and len(t) == 1 and t["limitPrice"] == tp
    k = 1 if side == "buy" else -1
    assert k * (entry - s["stopPrice"]) > 0, "stop on the wrong side"
    if tp is not None:
        assert k * (d["takeProfit"]["limitPrice"] - entry) > 0, "target on the wrong side"
    assert isinstance(d["extras"], dict)
    return d


def test_evaluation_long_and_short():
    ns = build()
    check_order(ns["orderJson"]("buy", 21543.25, 21250.0, 21843.5, "LONG 2 MNQ, SL 21250.00, TP 21843.50"),
                "buy", 21543.25, 21250.0, 21843.5)
    check_order(ns["orderJson"]("sell", 21410.0, 21703.25, 21109.75, "SHORT 2 MNQ, SL 21703.25, TP 21109.75"),
                "sell", 21410.0, 21703.25, 21109.75)


def test_funded_has_no_take_profit():
    ns = build(phase="Funded")
    d = check_order(ns["orderJson"]("buy", 21543.25, 21250.0, None, "LONG 2 MNQ, SL 21250.00, TP none"),
                    "buy", 21543.25, 21250.0, None)
    assert d["extras"]["phase"] == "Funded"


def test_prices_rounded_to_tick():
    ns = build()
    d = json.loads(ns["orderJson"]("buy", 21543.26, 21250.13, 21843.49, "x"))
    for v in (d["signalPrice"], d["stopLoss"]["stopPrice"], d["takeProfit"]["limitPrice"]):
        assert abs(v / MINTICK - round(v / MINTICK)) < 1e-9, v


def test_exit_message():
    d = json.loads(build()["exitJson"])
    assert set(d) <= TOP_KEYS and d["action"] == "exit" and d["ticker"] == "MNQH2027"
    assert d["cancel"] is True and d["ignoreTradingWindows"] is True
    assert "sentiment" not in d and "quantity" not in d          # no quantity = exit the whole position


# same formulas as expiryOf() / nextOf() in the Pine script
CODES = "FGHJKMNQUVXZ"


def pine_expiry(c):
    m_idx, y = CODES.index(c[-5]), int(c[-4:])
    dow1 = (dt.date(y, m_idx + 1, 1).isoweekday() % 7) + 1          # Pine dayofweek: Sunday=1 .. Saturday=7
    first_fri = 1 + (6 - dow1 + 7) % 7
    return dt.date(y, m_idx + 1, first_fri + 14)


def pine_next(c):
    m_idx, y = CODES.index(c[-5]), int(c[-4:])
    q = m_idx // 3 + 1
    return c[:-5] + ("H" if q >= 4 else "HMUZ"[q]) + str(y + 1 if q >= 4 else y)


def test_expiry_is_third_friday():
    for y in range(2026, 2036):
        for code, mo in (("H", 3), ("M", 6), ("U", 9), ("Z", 12)):
            fridays = [d for d in calendar.Calendar().itermonthdates(y, mo) if d.month == mo and d.weekday() == 4]
            assert pine_expiry(f"MNQ{code}{y}") == fridays[2], (code, y)
    assert pine_expiry("MNQZ2026") == dt.date(2026, 12, 18)
    assert pine_expiry("MNQH2027") == dt.date(2027, 3, 19)


def test_next_contract():
    assert pine_next("MNQZ2026") == "MNQH2027"
    assert pine_next("MNQH2027") == "MNQM2027"
    assert pine_next("MNQM2027") == "MNQU2027"
    assert pine_next("MNQU2027") == "MNQZ2027"


if __name__ == "__main__":
    n = 0
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); n += 1; print("ok", name)
    print(f"{n} tests passed")
    ns = build()
    print("\nSample evaluation entry message:\n" +
          ns["orderJson"]("buy", 21543.25, 21250.0, 21843.5, "LONG 2 MNQ, SL 21250.00, TP 21843.50"))
    print("\nSample 15:55 exit message:\n" + ns["exitJson"])
