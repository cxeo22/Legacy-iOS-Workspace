# Legacy iOS · Graphical Linux Device Workspace

A pure-black Qt device manager combining original Legacy iOS Kit access with independently implemented open device-service functions. The main interface is graphical: device cards, diagnostics tables, app management, backup forms, firmware metadata and recovery controls. Logs are secondary; the original terminal is confined to a separate advanced window for unconverted legacy workflows.

## Install and run on Linux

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

Choose a built-in troubleshooting plan or a custom AI request. Gemini and OpenAI are supported. Custom planning needs your own provider key, entered for the session or configured as GEMINI_API_KEY / GOOGLE_API_KEY / OPENAI_API_KEY. No provider keys are included. ReTweaks' source stores no literal Gemini keys; its existing GitHub build secret cannot be retrieved by this app. The license keys are unrelated.

Review the action table, then select Run approved plan and confirm. The executor accepts only ten predefined actions: device discovery, information, battery, storage, diagnostics, Trust validation/pairing, restart, checking app releases, and downloading verified updates. It cannot run generated shell commands, arbitrary scripts, install unrelated packages or perform firmware restores. Stop waits for the current action to finish; errors stop remaining actions. Changing the request/device invalidates approval.

Only your typed custom request and the supported action descriptions are sent to the selected provider. Device identifiers and reports are not automatically uploaded. Typed requests can contain anything you choose to share; API billing and model availability are controlled by your provider. Built-in plans work offline except GitHub update actions. Both provider integrations are tested with fixtures; a live paid API call has not been made.

Gemini request format informed by the owner's ReTweaks integration (cxeo22/Perf, core/ai_assistant.py and ai/GeminiChat.cs); this Linux planner/executor is independently implemented. Official API documentation: https://ai.google.dev/api/generate-content and https://developers.openai.com/api/docs/quickstart
