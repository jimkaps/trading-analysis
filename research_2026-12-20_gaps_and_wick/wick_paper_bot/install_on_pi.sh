#!/bin/sh
# Run from this folder on the PC: sh install_on_pi.sh   Creates ~/wick_paper_bot on the Pi and starts the user service wick-paper.
# Touches nothing else there; it never goes near ~/btcsv.
set -e
ssh pi 'mkdir -p ~/wick_paper_bot ~/.config/systemd/user'
scp -q engine.py bot.py README.md pi:wick_paper_bot/
scp -q wick-paper.service pi:.config/systemd/user/wick-paper.service
ssh pi 'cd ~/wick_paper_bot && { [ -x venv/bin/python ] || python3 -m venv venv; } && venv/bin/pip -q install "websockets>=13,<16" && systemctl --user daemon-reload && systemctl --user enable wick-paper && systemctl --user restart wick-paper && sleep 20 && systemctl --user --no-pager status wick-paper | head -12 && venv/bin/python bot.py --status'
