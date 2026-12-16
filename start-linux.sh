#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ $(uname -s) != Linux ]]; then echo "This is the Linux GUI package." >&2; exit 1; fi
if [[ ! -x .venv/bin/python ]]; then
  message="Run bash setup-linux.sh in this folder first."
  command -v zenity >/dev/null && zenity --info --text="$message" || echo "$message" >&2
  exit 1
fi
.venv/bin/python app/updater.py
exec .venv/bin/python app/main.py "$@"
