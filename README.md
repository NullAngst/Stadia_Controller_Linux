# Stadia Controller Linux

Stadia Controller Linux switches a Stadia controller to Bluetooth mode and sets it up on Linux, for anyone with a Stadia controller now that Google's own web tool was scheduled to shut down at the end of 2025.

It's one AppImage. It flashes Google's own signed Bluetooth firmware (build 337784), installs the udev rule Linux needs to reach the controller, pairs it over Bluetooth, and shows live input so you can see it working before you open a game.

> **Status:** the flash sequence follows Google's tool step for step and is covered by tests against a simulated controller, but this release has not been run against a real controller yet. If something goes wrong, the Log page has the full record; please attach it to an issue.

## Prerequisites

- An x86_64 Linux system with glibc 2.34 or newer (Ubuntu 22.04, Debian 12, Fedora 35 and anything newer), or an aarch64 one with glibc 2.39 or newer (Ubuntu 24.04 and newer).
- A USB **data** cable. Charge-only cables are common and won't work.
- An internet connection once, for the firmware download.
- polkit (any desktop has it) or sudo, for the one-time udev rule install.
- BlueZ, for pairing. Most desktops ship it. I use zypper, so in my case it's `sudo zypper install bluez`; it depends on your system (`sudo apt install bluez`, `sudo dnf install bluez`, or whichever package manager you use).

## Flashing a controller

1. Download `Stadia_Controller_Linux-<version>-x86_64.AppImage` (or `-aarch64`) from the [Releases](https://github.com/NullAngst/Stadia_Controller_Linux/releases) page.
2. Make it executable: `chmod +x Stadia_Controller_Linux-*.AppImage`
3. Run it: `./Stadia_Controller_Linux-*.AppImage`
4. On **Setup**, press **Download firmware**. The app fetches Google's files from public mirrors and checks each one against a known SHA-256, since none of them ship inside the AppImage.
5. On **Setup**, press **Install rules** and enter your password, since a normal user can't open USB devices without a udev rule.
6. Plug the controller in normally and press **Check controller** on the **Check** page. It reads the serial, battery and current firmware.
    - Battery under 10%? Charge it first. Google's tool refused below 10% too.
7. On **Unlock**, follow the three cards: unplug, hold Menu while plugging in, then press Menu + Assistant + A + Y together. The status line turns green once the controller is unlocked.
8. On **Flash**, press **Start**, then wait until it moves to **Done** on its own.

**DO NOT UNPLUG THE CONTROLLER WHILE THE FLASH PAGE IS WRITING.** If the cable does get pulled, redo the Unlock steps and flash again. That should always work, since only the app partition is written and Google's bootloader is never touched, but it hasn't been tried on hardware yet.

## Pairing and testing

1. On **Pair**, hold Y + Stadia for 2 seconds until the light flashes orange.
2. Press **Scan**, select the controller, press **Pair**. The app pairs, trusts and connects it, so it reconnects by itself next time.
3. On **Test**, press **Start** and move the sticks. Every button press shows on the drawing and in the raw event list.
    - Rumble needs the kernel's `hid-google-stadiaff` driver. Most distro kernels have it; Setup tells you if yours doesn't.

Steam and SDL games already know the Stadia controller, so the app writes no game config. If Steam can't see it over USB, the hidraw line in the udev rule covers that.

## Where things live

- Firmware downloads: `~/.local/share/stadia_controller_linux/firmware/`. Settings can point at a folder of your own copies instead; the same hashes apply.
- Logs, one file per run: `~/.local/state/stadia_controller_linux/`
- The udev rule: `/etc/udev/rules.d/70-stadia-controller-linux.rules`. **Remove rules** on Setup deletes it.

The firmware is Google's, unmodified. Google never published a licence that allows redistributing it, so this repo and the AppImage don't contain it; the app downloads it for you from the mirrors listed in [firmware.sha256](src/stadia_controller_linux/firmware/firmware.sha256) and refuses any file whose hash doesn't match.

## What it can't do

- Switch back to Wi-Fi mode. Stadia's servers are gone, so there's nothing for Wi-Fi mode to talk to.
- Remap the Assistant and Capture buttons. In Bluetooth mode they do nothing until a game or Steam Input maps them.
- Promise anything about DVT or Google dev units. The app picks the DVT image by serial exactly like Google's tool did, but only retail controllers have any test coverage at all.

## Languages

English plus Catalan, Czech, Danish, Dutch, English (UK), Finnish, French (France and Canada), German, Hungarian, Italian, Norwegian Bokmål, Polish, Portuguese (Portugal), Romanian, Slovak, Spanish (Spain and Latin America), Swedish and Turkish. The app follows your system language; Settings can override it.

The translations were machine-made for this app and haven't been reviewed by native speakers. If a line reads wrong in your language, open an issue with the fix.

## Building from source

```
pip install -r requirements.txt
bash packaging/compile_translations.sh
PYTHONPATH=src python -m stadia_controller_linux
```

`bash packaging/build_appimage.sh` builds the AppImage into `dist/`. It needs GNU gettext and internet access to GitHub, since python-appimage downloads its base image from there.

## Making a release

1. On GitHub, go to **Releases**, **Draft a new release**, create a new tag (like v1.1.0) and publish it.
2. Go to **Actions**, click the **build** workflow, then **Run workflow**.
3. Under **Use workflow from**, pick that tag and run it.

The workflow builds the x86_64 and aarch64 AppImages from that tag and attaches them, with their `.sha256` files, to the release. Run on a branch, or on a tag with no release, it stops with an error saying which.

Now the controller is in Bluetooth mode, paired, reconnecting on its own, and showing up in games like any other gamepad.
