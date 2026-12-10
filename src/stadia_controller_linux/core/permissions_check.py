"""Says, for whatever Stadia or NXP device is plugged in, whether this user can open it.

Checks access on the device nodes directly, so nothing is opened or claimed.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from . import usb_scan
from .device_ids import id_text
from .errors import StepError
from .i18n import _

HIDRAW_CLASS = Path("/sys/class/hidraw")


@dataclass(frozen=True)
class Line:
    ok: bool | None  # None = nothing to check
    text: str


def hidraw_nodes(vid: int, pid: int) -> list[str]:
    """/dev/hidrawN nodes whose HID_ID matches vid:pid, on any bus."""
    wanted = f":{vid:08X}:{pid:08X}"
    nodes = []
    for entry in sorted(HIDRAW_CLASS.glob("hidraw*")):
        try:
            uevent = (entry / "device" / "uevent").read_text(encoding="utf-8")
        except OSError:
            continue
        for line in uevent.splitlines():
            if line.startswith("HID_ID=") and line.upper().endswith(wanted):
                nodes.append(f"/dev/{entry.name}")
    return nodes


def _access(path: str) -> bool:
    return os.access(path, os.R_OK | os.W_OK)


def check() -> list[Line]:
    try:
        found = usb_scan.scan()
    except StepError as exc:
        return [Line(False, str(exc))]
    if not found:
        return [Line(None, _("No controller plugged in. Plug it in to test access."))]
    lines = []
    for dev in found:
        name = id_text(dev.vid, dev.pid)
        for path in [dev.dev_path, *hidraw_nodes(dev.vid, dev.pid)]:
            if _access(path):
                lines.append(Line(True, _("Can open {device} at {path}").format(device=name, path=path)))
            else:
                lines.append(
                    Line(False, _("No permission on {path} ({device}). Install the udev rules.").format(path=path, device=name))
                )
    return lines
