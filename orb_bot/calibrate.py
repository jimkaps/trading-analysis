"""Show the bot where things are in Tradovate. Nothing is bought or sold: it only looks.
python calibrate.py              everything, in order
python calibrate.py account      one item again (names: park account flat contract qty stop target bracket_Evaluation bracket_Funded buy sell exit)"""
import sys
import server
from core import expiry
from clicker import Clicker, ITEMS

def point(text):
    input(f"   Put the mouse on {text}, don't click, and press Enter here. "); return tuple(round(v) for v in c.mouse.position)

if __name__ == "__main__":
    c = Clicker(server.DATA, server.config()); names = sys.argv[1:]
    if any(n not in ITEMS for n in names): sys.exit(__doc__)
    print("Before you start: Tradovate is open on the main screen with NO open position, this window doesn't cover it, and the zoom and window size are how you will leave them.\n")
    if not names:
        phase = input("Is this account an Evaluation or Funded? Type E or F: ").strip().upper()
        if phase not in ("E", "F"): sys.exit("Please start again and type E or F.")
        names = [n for n in ITEMS if n != ("bracket_Funded" if phase == "E" else "bracket_Evaluation") and (n != "target" or phase == "E")]
    for n in names:
        kind, text = ITEMS[n]; name = None
        while n == "contract" and expiry(name) is None: name = input("\nWhich contract does the ticket show? Type it in full, like MNQH2027: ").strip().upper()
        while True:
            print(f"\n{n}: {text}")
            why = c.learn(n, [point("its top left corner"), point("its bottom right corner")] if kind == "box" else [point("it")], name)
            if not why: print("   saved"); break
            print("   Not saved:", why)
    print("\nDone. Start the bot (or restart it) and press 'Practice run' in the control panel: watch the mouse fill in the ticket and stop on the button without clicking.")
