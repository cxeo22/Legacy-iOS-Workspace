#!/usr/bin/env bash
set -euo pipefail
if [[ $(uname -s) != Linux ]]; then echo "Use this helper on Linux only." >&2; exit 1; fi
if ! command -v apt-get >/dev/null; then
 echo "This helper supports apt-based distributions. Install your distro's libimobiledevice tools, usbmuxd, ideviceinstaller, libirecovery tools and optional ffmpeg through its package manager."
 exit 1
fi
printf 'Install open device-service tools from your configured Linux repositories? [y/N] '
read -r answer
[[ $answer == y || $answer == Y ]] || exit 0
sudo apt-get update
sudo apt-get install libimobiledevice-utils usbmuxd ideviceinstaller libirecovery-utils ifuse ffmpeg
printf '\nDevice services installed. Reconnect and unlock your device, then use Find devices in the GUI.\n'
