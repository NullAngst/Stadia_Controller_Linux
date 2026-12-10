2026.12.10 - Build fix

* AppImage build: python-appimage now only builds the AppDir, which is then packaged from a space-free path with python-appimage's own packaging function

Reasons for changes: python-appimage names its output after the desktop entry's Name ("Stadia Controller Linux") and packages it through an unquoted shell command, so the spaces made the first release build fail at the last step on both architectures.

2026.12.10 - First release

* Flashes Google's Bluetooth firmware (build 337784) onto a Stadia controller through NXP's SPSDK: SDP stage, flashloader, flash chip detection, erase, write, boot slot, restart, confirm
* Downloads the six firmware files from three public mirrors and checks each against a known SHA-256; nothing of Google's is in the repo or the AppImage
* Installs and removes the udev rule with pkexec, with copy-and-paste sudo commands when no polkit agent answers, and a MODE fallback on systems without logind
* Pairs, trusts and connects over Bluetooth through bluetoothctl
* Test page with live input on a drawn controller, raw events and rumble
* Log page, one log file per run
* Light, Dark, Verdigris, Kawaii Light and Kawaii Dark themes
* English plus 20 machine-made translations
* x86_64 and aarch64 AppImages built by GitHub Actions on workflow_dispatch
* Tests for the flash sequence against a simulated controller, image parsing, serial rules, the firmware catalog and download, the udev rule and every translation

Reasons for changes: Google's web tool for Bluetooth mode was scheduled to shut down at the end of 2025, and the mirrored copies need a Chrome-based browser with WebUSB and WebHID. This gives Linux users one local app that does the flash and the setup after it.
