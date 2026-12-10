"""Finds which Stadia or NXP device is plugged in right now.

Listing devices needs no permissions; only opening them does.
"""

from dataclasses import dataclass

import usb.core

from .device_ids import GOOGLE_VID, STADIA_PID, Mode, mode_for
from .errors import StepError
from .i18n import _


@dataclass(frozen=True)
class Found:
    mode: Mode
    vid: int
    pid: int
    bus: int
    address: int

    @property
    def dev_path(self) -> str:
        return f"/dev/bus/usb/{self.bus:03d}/{self.address:03d}"


def backend():
    """libusb from the libusb-package wheel when present, else the system's."""
    try:
        import libusb_package
    except ImportError:
        return None
    return libusb_package.get_libusb1_backend()


def _all_devices():
    try:
        return list(usb.core.find(find_all=True, backend=backend()))
    except usb.core.NoBackendError as exc:
        raise StepError(_("libusb is missing, so USB devices cannot be listed.")) from exc


def scan() -> list[Found]:
    found = []
    for dev in _all_devices():
        mode = mode_for(dev.idVendor, dev.idProduct)
        if mode:
            found.append(Found(mode, dev.idVendor, dev.idProduct, dev.bus, dev.address))
    return found


def current() -> Found | None:
    """The one plugged-in device, None if there is none. Two or more is an error."""
    found = scan()
    if len(found) > 1:
        raise StepError(_("More than one controller is plugged in. Unplug all but one."))
    return found[0] if found else None


def find_normal(serial: str | None = None):
    """The pyusb device for a normal-mode controller, optionally by serial."""
    import usb.util

    for dev in usb.core.find(find_all=True, backend=backend(), idVendor=GOOGLE_VID, idProduct=STADIA_PID):
        if serial is None:
            return dev
        try:
            if usb.util.get_string(dev, dev.iSerialNumber) == serial:
                return dev
        except (usb.core.USBError, ValueError):
            continue
    return None
