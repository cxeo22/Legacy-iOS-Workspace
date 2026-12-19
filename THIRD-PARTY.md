# Third-party components

- Legacy iOS Kit: LukeZGD and contributors; GPL-3.0. Original files and LICENSE under engine/. https://github.com/LukeZGD/Legacy-iOS-Kit
- Qt for Python / PySide6 Essentials and Shiboken: LGPL-3.0/GPL/commercial licensing as supplied by the Qt Project. Installed separately into the user-created venv from PyPI. https://doc.qt.io/qtforpython-6/licenses.html
- pyte: LGPL-3.0-or-later. Installed separately from PyPI. https://github.com/selectel/pyte
- wcwidth: installed as a dependency of pyte, retains its package license. https://github.com/jquast/wcwidth
- Ubuntu font family: Canonical and contributors; Ubuntu Font License 1.0, included in assets/fonts/UFL.txt. https://fonts.google.com/specimen/Ubuntu

The distributable does not include the development machine's Qt wheels or venv. Use setup-linux.sh to install platform-appropriate packages. Source for the GUI and PTY runner is included.

- Three.js 0.187.0: Three.js authors, MIT. Offline modules and license in assets/phone3d/vendor. https://github.com/mrdoob/three.js
- Apple icon: Simple Icons contributors, CC0; license included in assets/phone3d/vendor. Apple trademarks remain Apple's. https://simpleicons.org
- Qt WebEngine: installed from PyPI via PySide6-Addons[webengine]; retains Qt/Chromium third-party licensing.

- checkra1n: checkra1n team, proprietary upstream binary. Downloaded separately from the official website with pinned checksums; not bundled or reimplemented. https://checkra.in/

- ifuse and libimobiledevice: external distribution packages used for read-only AFC/House Arrest mounts and device-service utilities. Their upstream licenses remain with the installed packages. https://github.com/libimobiledevice/ifuse and https://libimobiledevice.org/

- IPSW.me public API: device/firmware catalog and metadata, credited in the download UI. No source code copied; IPSWs are fetched from Apple hosts. https://api.ipsw.me/
- 3uTools: proprietary separately installed official app; launcher access only. No binaries, assets or private SDK bundled. https://www.3u.com/
