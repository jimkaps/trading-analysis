#!/bin/bash
# Raspberry Pi setup for the ORB click bot. Run once, as your normal user (not root):   bash pi_setup.sh
# Makes two background services that start with the Pi:
#   orb-screen: a private screen (nobody else's mouse touches it) with Tradovate in Chromium and a small terminal
#   orb-bot:    the bot itself, on that screen. Starts in practice mode.
set -e
[ "$(id -u)" != 0 ] || { echo "Run this without sudo."; exit 1; }
cd "$(dirname "$(readlink -f "$0")")"; HERE=$PWD
[ "$(getconf LONG_BIT)" = 64 ] || echo "Warning: this is a 32-bit system. Chromium may be too slow or too old; the 64-bit Raspberry Pi OS is better."
[ "$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)" -ge 3500 ] || echo "Warning: less than 4 GB of memory. Tradovate may be slow here."
echo "== Installing what is needed (asks for your password)"
sudo apt-get update -q
sudo apt-get install -y -q python3-pynput python3-pil python3-pyperclip xclip tigervnc-standalone-server tigervnc-tools openbox xterm xauth
command -v chromium >/dev/null || command -v chromium-browser >/dev/null || sudo apt-get install -y -q chromium
python3 -c "from PIL import features; assert features.check('xcb'), 'This Pillow cannot read the screen'"
mkdir -p data; chmod 700 data
[ -s data/vncpasswd ] || { echo "== Choose a password for looking at the private screen (6 to 8 characters)"; tigervncpasswd data/vncpasswd; }
U=~/.config/systemd/user; mkdir -p $U
cat > $U/orb-screen.service <<X
[Unit]
Description=Private screen with Tradovate for the ORB bot
[Service]
ExecStart=/bin/bash "$HERE/pi_screen.sh"
Restart=always
RestartSec=5
[Install]
WantedBy=default.target
X
cat > $U/orb-bot.service <<X
[Unit]
Description=ORB click bot
After=orb-screen.service
Wants=orb-screen.service
[Service]
Environment=DISPLAY=:5 "XAUTHORITY=$HERE/data/Xauthority"
WorkingDirectory=$HERE
ExecStartPre=/bin/sleep 5
ExecStart=/usr/bin/python3 -u server.py
Restart=always
RestartSec=10
[Install]
WantedBy=default.target
X
systemctl --user daemon-reload; systemctl --user enable orb-screen orb-bot; systemctl --user restart orb-screen orb-bot; sudo loginctl enable-linger "$USER"
echo; echo "Done. Next: README step 3. On your PC run:  ssh -L 5905:localhost:5905 $USER@$(hostname)   then open localhost:5905 in a VNC viewer."
