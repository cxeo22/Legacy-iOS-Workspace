#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ $(uname -s) != Linux ]]; then echo "Run this package on Linux." >&2; exit 1; fi
if [[ $EUID == 0 ]]; then echo "Run setup as your normal desktop user, not root." >&2; exit 1; fi
command -v python3 >/dev/null || { echo "Install Python 3 first."; exit 1; }
python3 -m venv .venv || { echo "Install your distribution's Python venv package (on Ubuntu/Debian: sudo apt install python3-venv)."; exit 1; }
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
chmod +x start-linux.sh engine/restore.sh
printf '\nGUI setup complete. Run: bash start-linux.sh\n'
printf 'For missing device services on Debian/Ubuntu, optionally run: bash install-device-services.sh\n'
