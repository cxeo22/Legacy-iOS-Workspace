# Legacy iOS · Graphical Linux Device Workspace

A pure-black Qt device manager combining original Legacy iOS Kit access with independently implemented open device-service functions. The main interface is graphical: device cards, diagnostics tables, app management, backup forms, firmware metadata and recovery controls. Logs are secondary; the original terminal is confined to a separate advanced window for unconverted legacy workflows.

## Easy install — no commands

On Debian, Ubuntu 22.04+, Linux Mint and Kali desktop systems, download the `.deb` installer from the latest GitHub release. Open it with your Software/Package Installer and click Install. Then open Legacy iOS Workspace from the application menu. Its first-run window downloads UI dependencies and offers **Pin a launcher to my desktop / home screen**. Internet and at least 2 GB of free space are needed for first setup.

The `.deb` declares Python, Tk, Qt system-library and native device-tool dependencies for your package manager. It does not launch any device-modification workflow during setup. App setup runs as your normal user and keeps its Python environment separate from system Python.

For source archives, extract the folder and open **Install Legacy iOS.desktop**. Some file managers require a one-time **Allow Launching** or executable permission in Properties. Python 3.10+, Tk and venv must already be present for this portable path; the `.deb` is the simplest route on supported distributions.

After installation, use the app menu or desktop icon. **Settings → Pin app to desktop** creates the shortcut again. Desktop icon visibility depends on your desktop environment.

Managed installs live under your XDG data folder, retain original-engine data/downloaded tools, preserve older managed versions, and do not overwrite newer in-app updates with an older system package. Future dependency changes trigger graphical setup on launch.

## Optional command-line setup

Extract the entire package to a writable Linux folder and run as your normal desktop user:

```bash
bash setup-linux.sh
bash start-linux.sh
```

Python 3.10+ with venv support is required. Qt and pyte install into this folder's `.venv`. On Debian/Ubuntu, native device-service packages can be installed separately:

```bash
bash install-device-services.sh
```

That optional script asks before using sudo to install packages from your configured distro repositories. Other distributions should install equivalent libimobiledevice utilities, usbmuxd, ideviceinstaller, libirecovery utilities and optional ffmpeg. The GUI never silently installs drivers or system packages.

Optional application-menu launcher: `python3 install-desktop.py`.

## Main graphical pages

- Device: USB device selection, explicit pairing, structured information, reported battery charge and storage, local JSON report export.
- Diagnostics: battery fields and raw device diagnostics displayed as tables. Calculated capacity ratio is labelled and requires both source values. Missing fields remain unavailable.
- Apps: filter/list installed apps, install a compatible signed IPA and remove a selected app with confirmation. Supports legacy and modern ideviceinstaller command formats.
- Backups: choose a backup destination, create a full backup, inspect local metadata and restore an existing backup with an explicit warning. Encrypted/password flows are not handled.
- Firmware: inspect XML or binary IPSW manifests and compare the connected product type. This does not verify signing, SEP/baseband compatibility or restore eligibility.
- Recovery: device-targeted recovery entry, explicit-ECID recovery exit, recovery information, reboot and shutdown confirmations.
- Media tools: device screenshot, local AAC/M4R ringtone creation through ffmpeg and local image-to-JPEG conversion. No device ringtone/photo library sync is claimed.
- Capabilities: exact integrated, advanced-only, unavailable and not-integrated feature inventory.
- Activity: secondary operation state/error logs and report export, without command entry.
- Setup: native-service requirements and separately accessible advanced original engine.

Operations run asynchronously and require a selected UDID where applicable. A single operation runs at a time. Device-changing operations require explicit confirmation. Indeterminate progress is shown when the backend has no machine-readable percentage; a made-up progress percentage is never displayed. The original engine and device services are prevented from running concurrently through this GUI.

## 3uTools scope — important

This package does NOT contain 3uTools binaries, source, verification databases, marketplace or proprietary repair routines. It independently implements selected comparable functions through open device tools. It does NOT provide all 3uTools features. See CAPABILITIES.json and the Capabilities page.

Not implemented: genuine/refurbished/parts-authenticity scoring, automated touch/camera/Face ID testing, battery repair, Error 1110 repair, full media/contact/message synchronization, app marketplace, Apple-ID-free downloads, live mirroring/recording, AirPlayer, virtual location, batch activate/erase, IPA signing and other private or device-specific features. Screenshot support is not live mirroring. Battery reporting is not battery repair.

Official 3uTools feature reference: https://helper.3u.com/productsWin
Open device tools: https://libimobiledevice.org/docs/libimobiledevice/latest/

## Legacy workflows

Original restore/downgrade, powdersn0w, jailbreak, ramdisk, SHSH and other unconverted device-specific methods remain accessible in a separate advanced original-engine window. They are NOT yet rewritten as graphical forms/state machines. Existing upstream device/firmware limits and confirmations remain unchanged. Original files are bundled unchanged in engine/.

The original engine can download its own tools and firmware and request sudo. Use real Linux with suitable USB access; VM/WSL behavior is not guaranteed. Back up before device writes and do not interrupt restores casually.

## Testing

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Development-host results: 31 tests run, 30 passed and the real Linux PTY test skipped. Backend calls were mocked; no actual restore, backup restore, app removal or other device write was run. The Linux GUI was rendered and inspected. This Windows environment cannot verify Linux USB/hardware behavior. See TEST-RESULTS.txt for the precise limits.

## Attribution

Independent GPL-3.0 frontend. Original Legacy iOS Kit by LukeZGD and contributors: https://github.com/LukeZGD/Legacy-iOS-Kit (original license/readme included). Qt, pyte and bundled Ubuntu fonts retain their licenses; see THIRD-PARTY.md. The iPhone image is a generated photorealistic product illustration, not a sourced photograph. This project is not affiliated with Apple or 3uTools.

## 3D phone and updates

The Device page includes an offline Three.js iPhone with auto rotation, drag to rotate, and Pause/Play. Reduced-motion preferences start it paused. A static phone remains available if WebGL is unavailable. Run setup-linux.sh again after upgrading to install Qt WebEngine dependencies.

Settings → Updates checks GitHub releases, downloads the ZIP and verifies SHA256SUMS.txt, then stages app/assets changes for the next launch through start-linux.sh. Updates preserve the original engine, saved data and .venv; backups are kept under .updates. Dependency changes may require running setup-linux.sh again. Update checks and downloads require internet; a checksum detects corruption and is not an independent publisher signature.

Three.js is credited under MIT; no proprietary 3uTools source or services are included. Hardware operations require Linux and a supported physical device.

## Home dashboard

The Device home screen shows reported hardware identifiers, iOS/build/activation, battery charge and charging status, cycles and capacity, data-volume usage, wireless addresses and baseband version. Battery charge and used-data meters appear only for valid readings. Capacity ratio is calculated from reported full-charge and design capacity; it is not a parts-authenticity verdict. Missing fields remain Not reported. Refresh reads the selected device; changing devices clears old readings. Shortcuts open Health, Apps, Backup and Tools.

## AI Assistant

The release uses one publisher-configured Gemini key. There is no provider picker, key-entry box, or automatic fallback to other keys. The key is held as the repository's encrypted GEMINI_API_KEY Actions secret and injected into the release at build time. Public releases contain the shared credential, which users can extract and use against the publisher's quota. It is not kept in Git source. Source checkouts without an injected key can still use built-in plans.

When you request a custom plan, the app reads the selected phone's reported model, iOS/build, hardware class, activation, battery charge/cycles/capacity ratio and data storage. That allowlisted summary and your request go to Google. Names, serial numbers, UDID, Wi-Fi/Bluetooth addresses, app lists and local paths are excluded from automatic context. Typed requests can still contain anything you choose to share.

Review the action table, then select Run approved plan and confirm. Supported operations include information, battery/storage/diagnostics, Trust validation/pairing, restart/shutdown/recovery entry, app listing, new full backups, screenshots, signed IPA installation and verified app updates. Backup/image/IPA paths are chosen through native dialogs and shown in the plan; the AI cannot invent a path or command. Missing file choices prevent the whole plan from running. Errors stop remaining actions; Stop waits for the current action to finish. Changing the request/device invalidates approval.

The assistant cannot perform every 3uTools or Legacy iOS operation. Firmware restores, app removal, backup restore and advanced original workflows remain in their dedicated pages with their existing confirmations. Gemini cannot execute arbitrary scripts or shell commands.

The key was accepted by Google's model-list endpoint. Automated provider/executor tests use fixtures; physical Linux USB operations have not been validated on the Windows development host. Gemini protocol informed by the owner's ReTweaks integration, independently implemented here. https://ai.google.dev/api/generate-content

## checkra1n

A dedicated checkra1n page checks the selected model/iOS, downloads official Linux 0.12.4 beta with architecture-specific SHA256 verification, and opens the upstream interactive TUI in a separate window. The main GUI remains available for preparation and reports. The binary is downloaded from assets.checkra.in only; it is not redistributed in this package. No jailbreak runs during download or compatibility checks.

The Start flow requires the backup/one-device checklist, explicit confirmation, exactly one selected normal-mode device, a freshly read eligibility check, verified binary and sudo. The official TUI handles its own Start/DFU steps and privilege prompt. Other device operations are blocked while that session runs. It cannot automatically target a UDID once a phone changes USB modes; unplug other iOS devices, including recovery/DFU devices, before launching.

This integration conservatively allows known A8–A11 iPhone/iPad/iPod models on iOS 12–14.5, with A11/iOS 14 blocked for upstream passcode/BPR restrictions. A7/Linux, newer models and newer untested iOS versions are blocked. It does not toggle passcode, BPR or untested-version bypasses. A range check is not a promise of jailbreak success; the upstream tool applies its own checks. Read https://checkra.in/releases/0.12.4-beta and https://checkra.in/linux .

The AI and built-in Prepare checkra1n plan can check compatibility, download the tool and open the preparation page. They cannot automatically start a jailbreak. Physical Linux USB/DFU/jailbreak execution has not been validated on the Windows development host. The official x86_64 binary checksum was independently verified without executing it.

## Expanded device management

Files & Photos mounts the selected phone's AFC media read-only through ifuse. Open DCIM, browse folders, and export selected files/folders to a new local destination. Existing files are preserved; parent traversal and external links are rejected. App Documents mode uses ifuse's documented --documents support and works only where the app/device permits it. Apps has a shortcut to fill the selected bundle ID. This is not full photo/music library synchronization or arbitrary app-private access. Disconnect before closing the app or launching checkra1n. The installer helper now includes ifuse; fusermount3 or fusermount must be available.

Health includes battery/storage/iTunes service reports and crash-log export. Crash exports use --keep and a new dated folder, retaining device originals. Logs may contain personal information, remain local and are not sent to the AI. Backup can scan a selected library parent up to two directory levels and 1,000 folders for Info/Manifest/Status metadata. Catalog entries are not a guarantee that the backup is complete or restorable.

The checkra1n workflow now includes host/CPU/binary checks, observed Apple USB mode, backup shortcut, official interactive session status, and post-run normal connection/pairing/package-manager checks. No package-manager app or exit code is treated as proof of active jailbreak privileges. The AI can prepare these checks, copy crash reports to a selected folder, read device services and open Files & Photos without silently mounting/exporting.

These are independently implemented Linux device-management functions, not imported proprietary 3uTools source or a complete 3uTools clone. The official checkra1n binary still owns its exploit and DFU interaction; its full private implementation is not rewritten here. Physical Linux USB/FUSE/DFU workflows remain unvalidated on this Windows development host.

Gemini planning now selects an available lightweight text model using the shared key’s model list, with a short in-memory cache. A live planning request succeeded and returned a check_updates action list without executing anything. It uses the same shared key, with no fallback to another credential.

## Multi-version IPSW downloads and device preview

Firmware now has a multi-select iOS download table. Browse iPhone/iPad/iPod models, use your connected product ID, or enter one. Tick versions, choose Downloads or another directory, then confirm the total queue size. Metadata is from IPSW.me's public API. Firmware bytes are restricted to configured Apple HTTPS download hosts; each file's expected size and SHA256 (or SHA1 for older catalog entries) are verified before publication. Existing valid files are reused; other existing files are never overwritten. A failed file does not silently replace an existing IPSW. Stop removes this app's incomplete temporary file and keeps completed downloads. Downloads do not resume and do not perform a restore. Catalog signing status can change and is not a restore eligibility guarantee.

The offline Three.js scene switches between illustrative iPhone/iPad/iPod families based on ProductType, including home-button/full-screen layout distinctions. These are original approximate meshes, not exact device scans or proprietary 3uTools assets. A static fallback is used where WebGL fails. A global header badge observes Linux Apple USB modes and explicitly shows DFU or Recovery; multiple attached devices cannot always be uniquely associated with the selected normal-mode UDID. Last-read model information may remain visible after disconnection.

Tools provides access to the genuine separately installed 3uTools Linux app and its official download page. It opens as its own app; private 3uTools code, libraries and services are not embedded or imitated. No activation-bypass integration is included. No new cryptographic boot/activation bypass implementation or automation is added.

Sources: https://api.ipsw.me/ and https://www.3u.com/ . Full-size IPSW transfer and physical USB mode transitions have not been tested here; streaming/download behavior was tested using small fixtures, and the live catalog was checked. The updated iPad scene rendered and rotated successfully in browser WebGL.

AI reviewed actions can open the Firmware download queue and report observed USB modes. Version selection and download confirmation remain in the queue UI.
