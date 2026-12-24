#!/bin/bash
# The private screen (display :5). Started by the orb-screen service. Reachable only from the Pi itself, so through an SSH tunnel (README step 3).
# Tradovate is on the left; a terminal for calibrate.py is on the right, where it covers nothing.
cd "$(dirname "$(readlink -f "$0")")"; export DISPLAY=:5 XAUTHORITY="$PWD/data/Xauthority"
rm -f "$XAUTHORITY"; touch "$XAUTHORITY"; chmod 600 "$XAUTHORITY"; xauth -q add :5 . "$(mcookie)"
Xtigervnc :5 -geometry 1840x1000 -depth 24 -localhost=1 -rfbport 5905 -SecurityTypes VncAuth -PasswordFile data/vncpasswd -auth "$XAUTHORITY" -SendCutText=0 -AcceptSetDesktopSize=0 -s 0 &
X=$!; trap 'kill $(jobs -p) 2>/dev/null' EXIT
for i in $(seq 50); do xauth -q list >/dev/null; [ -S /tmp/.X11-unix/X5 ] && break; sleep 0.2; done
sleep 1; openbox &
sleep 1
(while kill -0 $X 2>/dev/null; do xterm -geometry 68x58+1312+20 -fa Monospace -fs 9 -T "ORB bot" -e bash -c 'echo "Type:  python3 calibrate.py"; exec bash'; sleep 2; done) &
B=${CHROMIUM:-$(command -v chromium || command -v chromium-browser)}
while kill -0 $X 2>/dev/null; do                             # Chromium is restarted if it closes; the screen ends if the X server ends
    "$B" --app="${ORB_URL:-https://trader.tradovate.com}" --user-data-dir="$PWD/data/browser" --window-position=0,0 --window-size=1300,980 --no-first-run --password-store=basic --hide-crash-restore-bubble $ORB_CHROMIUM_FLAGS >/dev/null 2>&1
    sleep 3
done
