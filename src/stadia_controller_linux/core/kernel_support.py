"""Checks the system pieces this app cannot ship: the rumble driver and BlueZ."""

from dataclasses import dataclass

from . import host_command
from .i18n import _


@dataclass(frozen=True)
class Check:
    ok: bool
    blocking: bool  # False = a warning only
    text: str


def rumble_driver() -> Check:
    result = host_command.run(["modinfo", "-n", "hid_google_stadiaff"], timeout=10)
    if result.ok:
        return Check(True, False, _("Rumble driver hid-google-stadiaff is available."))
    return Check(False, False, _("Rumble driver hid-google-stadiaff not found. Buttons and sticks still work."))


def _service_active() -> bool:
    if host_command.available("systemctl"):
        return host_command.run(["systemctl", "is-active", "bluetooth"], timeout=10).ok
    if host_command.available("rc-service"):
        return host_command.run(["rc-service", "bluetooth", "status"], timeout=10).ok
    return True  # unknown init system: let bluetoothctl show answer


def bluez() -> Check:
    version = host_command.run(["bluetoothctl", "--version"], timeout=10)
    if not version.ok:
        return Check(False, True, _("BlueZ (bluetoothctl) is not installed. Pairing needs it."))
    if not _service_active():
        return Check(False, True, _("The bluetooth service is not running. Start it to pair."))
    shown = host_command.run(["bluetoothctl", "show"], timeout=10)
    if not shown.ok or "Controller" not in shown.output:
        return Check(False, True, _("No Bluetooth adapter found."))
    if "Powered: yes" not in shown.output:
        return Check(True, False, _("Bluetooth adapter is off. Pairing turns it on."))
    return Check(True, False, _("Bluetooth is ready ({version}).").format(version=version.output.strip()))


def all_checks() -> list[Check]:
    return [rumble_driver(), bluez()]
