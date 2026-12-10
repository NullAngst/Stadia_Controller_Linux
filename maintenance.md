# Maintenance

A check-up to run every couple of months. Most of it is pressing Run on a workflow and reading the result.

## 1. Mirrors

The firmware is downloaded from three public mirrors. If one disappears, users fall back to the others, but you want to know first.

1. Actions, **checks**, Run workflow. The `mirrors` job also runs by itself every Monday.
2. If it reports `MISSING` or `BAD HASH` for a mirror, find another copy of the same files (search GitHub for `bruce_pvt_a_prod_signed.bin`).
3. Check the new copy's hashes match the ones in `src/stadia_controller_linux/firmware/firmware.sha256`. NEVER CHANGE A HASH TO MATCH A NEW FILE. The hashes are what proves a file is Google's original; a mirror with different bytes is a mirror to drop, not a hash to update.
4. Add a `# mirror <name> <url with {name}>` line for the new copy, and remove the dead one.

## 2. Dependencies

Nothing is pinned, so every build pulls the newest release of each one. That keeps things current, and it means a dependency can break a build without any change here.

- **SPSDK** does the two bootloader protocols. Its API moves between major versions. Read its changelog for anything touching `spsdk.sdp` or `spsdk.mboot`, especially `SDP.write_file`, `SDP.jump_and_run`, `McuBoot.write_memory`, `fill_memory`, `flash_erase_region`, `configure_memory` and the `scan()` methods. `core/sdp_stage.py` and `core/flashloader_session.py` are the only files that call it.
- **PyQt6** sets the glibc floor. If its Linux wheels move to a newer `manylinux_2_XX` tag, update the Prerequisites line in the README.
- **python-appimage** builds the AppImage. If a build fails inside it, check its releases for a changed command line.
- **pyusb, libusb-package, evdev**: rarely change. evdev builds from source inside the AppImage, which is why the build workflow installs `build-essential`.

To check them locally:

1. `pip install -U -r requirements.txt pytest ruff`
2. `bash packaging/compile_translations.sh`
3. `python -m pytest -q`
4. `ruff check .`

## 3. Workflows

- `actions/checkout` and `actions/setup-python` are referenced by major version (`@v6`, `@v7`). When a new major comes out, bump it in both workflow files.
- The aarch64 runner is `ubuntu-24.04-arm`. GitHub has no "latest" label for arm runners, so when a newer arm image exists, bump it in `build.yml`.
- The Python inside the AppImage is set by `PYTHON_VERSION` in `packaging/build_appimage.sh`. Move it up when a new CPython is out and the dependencies have wheels for it.

## 4. A real controller

Once a release is built, run it against a controller end to end: Check, Unlock, Flash, Pair, Test. Save the Log page output. If anything differs from what the app expected (a different USB ID, a different flash chip ID), the log has the exact values to add to `core/device_ids.py` or `core/flash_detect.py`.

## 5. Translations

When English strings change:

1. Regenerate the template: `xgettext --language=Python --keyword=_ --from-code=UTF-8 --no-wrap --sort-by-file -o locale/stadia_controller_linux.pot $(find src -name '*.py' | sort)`
2. Merge it into every language: `for po in locale/*/LC_MESSAGES/*.po; do msgmerge --update --no-wrap --backup=none "$po" locale/stadia_controller_linux.pot; done`
3. Translate the new or `fuzzy` entries. `tests/test_translations.py` fails until every language has every string with its `{placeholders}` intact.

## 6. udev

Read the current systemd `uaccess` documentation once a year. If the rule format changes, `core/udev_rules.py` holds the rule text, and Setup offers to reinstall when the installed file differs from it.
