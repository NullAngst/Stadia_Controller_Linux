"""Pairs the controller through BlueZ's bluetoothctl, one command per call.

Pair uses the NoInputNoOutput agent, since the controller has no screen or
keypad. Trust makes it reconnect by itself later.
"""

import re
from dataclasses import dataclass

from . import host_command
from .errors import StepError
from .i18n import _

NAME_PREFIX = "Stadia"
MAC_RE = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")
DEVICE_LINE = re.compile(r"^Device ([0-9A-F:]{17}) (.+)$")
SCAN_SECONDS = 10


@dataclass(frozen=True)
class BtDevice:
    mac: str
    name: str
    paired: bool
    connected: bool


def _ctl(*args: str, timeout_s: int = 15) -> host_command.Result:
    return host_command.run(["bluetoothctl", "--timeout", str(timeout_s), *args], timeout=timeout_s + 10)


def _checked_mac(mac: str) -> str:
    mac = mac.upper()
    if not MAC_RE.match(mac):
        raise StepError(_("Not a Bluetooth address: {mac}").format(mac=mac))
    return mac


def _info(mac: str) -> tuple[bool, bool]:
    out = _ctl("info", mac, timeout_s=5).output
    return "Paired: yes" in out, "Connected: yes" in out


def known() -> list[BtDevice]:
    """Stadia controllers BlueZ has seen, paired or not."""
    result = _ctl("devices", timeout_s=5)
    if result.code == 127:
        raise StepError(_("BlueZ (bluetoothctl) is not installed. Pairing needs it."))
    devices = []
    for line in result.output.splitlines():
        match = DEVICE_LINE.match(line.strip())
        if match and match.group(2).startswith(NAME_PREFIX):
            paired, connected = _info(match.group(1))
            devices.append(BtDevice(match.group(1), match.group(2), paired, connected))
    return devices


def scan(seconds: int = SCAN_SECONDS) -> list[BtDevice]:
    _ctl("power", "on", timeout_s=5)
    _ctl("scan", "on", timeout_s=seconds)
    return known()


def pair(mac: str) -> None:
    """Pair, trust, connect. Raises StepError naming the step that failed."""
    mac = _checked_mac(mac)
    result = host_command.run(["bluetoothctl", "--agent", "NoInputNoOutput", "--timeout", "30", "pair", mac], timeout=45)
    if "Pairing successful" not in result.output and "AlreadyExists" not in result.output:
        raise StepError(_("Pairing failed: {reason}").format(reason=_last_line(result.output)))
    trusted = _ctl("trust", mac)
    if "succeeded" not in trusted.output:
        raise StepError(_("Trusting the controller failed: {reason}").format(reason=_last_line(trusted.output)))
    connected = _ctl("connect", mac, timeout_s=30)
    if "Connection successful" not in connected.output:
        raise StepError(_("Paired, but connecting failed: {reason}").format(reason=_last_line(connected.output)))


def remove(mac: str) -> None:
    mac = _checked_mac(mac)
    result = _ctl("remove", mac)
    if "removed" not in result.output.lower():
        raise StepError(_("Forgetting the controller failed: {reason}").format(reason=_last_line(result.output)))


def _last_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[-1] if lines else "-"
