"""Reads serial, firmware build and battery from a controller in normal mode.

Uses class control requests on the controller's vendor interface (class 0xFF),
the same requests Google's tool made over WebUSB.
"""

import time
from dataclasses import dataclass

import usb.core
import usb.util

from .errors import StepError
from .i18n import _

WIFI_MAX_BUILD = 320480  # this build or lower = Wi-Fi ("gotham") firmware
MIN_BATTERY = 10  # percent, Google's floor for flashing

REQ_BUILD = 0x81
REQ_BATTERY_START = 0x83
REQ_BATTERY = 0x84
CLASS_IN = 0xA1  # device-to-host, class, interface
CLASS_OUT = 0x21  # host-to-device, class, interface
VENDOR_CLASS = 0xFF


@dataclass(frozen=True)
class ControllerInfo:
    serial: str
    build: int
    battery: int

    @property
    def bluetooth(self) -> bool:
        return self.build > WIFI_MAX_BUILD


def _vendor_interface(dev) -> int:
    for intf in dev.get_active_configuration():
        if intf.bInterfaceClass == VENDOR_CLASS:
            return intf.bInterfaceNumber
    raise StepError(_("The controller has no vendor interface. Is this a Stadia controller?"))


def _permission_error(exc: Exception) -> StepError:
    return StepError(_("No permission to open the controller. Install the udev rules on the Setup page."))


def read_serial(dev) -> str:
    try:
        return usb.util.get_string(dev, dev.iSerialNumber) or ""
    except ValueError as exc:  # pyusb's "no langid" = could not open the device
        raise _permission_error(exc) from exc
    except usb.core.USBError as exc:
        if exc.errno == 13:
            raise _permission_error(exc) from exc
        raise StepError(_("Could not read the controller: {error}").format(error=exc)) from exc


def _with_interface(dev, action):
    try:
        intf = _vendor_interface(dev)
        reattach = dev.is_kernel_driver_active(intf)
        if reattach:
            dev.detach_kernel_driver(intf)
        usb.util.claim_interface(dev, intf)
        try:
            return action(intf)
        finally:
            usb.util.release_interface(dev, intf)
            if reattach:
                dev.attach_kernel_driver(intf)
    except usb.core.USBError as exc:
        if exc.errno == 13:
            raise _permission_error(exc) from exc
        raise StepError(_("Could not read the controller: {error}").format(error=exc)) from exc
    finally:
        usb.util.dispose_resources(dev)


def read_build(dev) -> int:
    def action(intf):
        data = bytes(dev.ctrl_transfer(CLASS_IN, REQ_BUILD, 0, intf, 64))
        return int.from_bytes(data[:4], "little")

    return _with_interface(dev, action)


def read_battery(dev) -> int:
    def action(intf):
        dev.ctrl_transfer(CLASS_OUT, REQ_BATTERY_START, 0, intf)
        time.sleep(0.5)
        data = bytes(dev.ctrl_transfer(CLASS_IN, REQ_BATTERY, 0, intf, 64))
        return int.from_bytes(data[:2], "little")

    return _with_interface(dev, action)


def read_info(dev) -> ControllerInfo:
    serial = read_serial(dev)
    return ControllerInfo(serial=serial, build=read_build(dev), battery=read_battery(dev))
